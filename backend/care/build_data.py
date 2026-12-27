"""
Makes data/places.csv.gz and data/areas.csv.gz from Overture Maps (https://overturemaps.org), a free
map dataset. Only needed to update the list: Overture publishes a new release about every month.
Needs about 1 GB of downloads and: pip install pyarrow
    python -m care.build_data 2026-12-16.0
"""
import csv
import gzip
import os
import re
import sys
from collections import defaultdict
from typing import Any, Dict, Iterator, List, Optional

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
INDIA = (68.0, 6.5, 97.5, 37.2)  # west, south, east, north
# Overture's own score for whether a place exists, from 0 to 1. Below this, a sample was mostly
# unnamed, wrongly labelled or old listings.
MIN_CONFIDENCE = 0.5

# The dataset calls nearly everything a "hospital", so the name decides first. In this order.
BY_NAME = [
    (None, r"^(department|dept|not active)\b|\b(permanently closed|vet|vets|vet ?care|grooming|mortuary|veterinary|pets?|pet ?care|animal|pashu|temple|old age home|school|bus stop|hostel|canteen|parking|insurance)\b"),
    ("blood_bank", r"\bblood (bank|cent(re|er)|donation)"),
    ("dentist", r"\b(dent(al|ist|istry|ists)|orthodont\w*|tooth|teeth|smile)\b"),
    ("ayush", r"\b(ayur\w*|homo?eo\w*|unani|siddha|naturopath\w*|panch?a?karma|dawakhana|acupunct\w*|yoga)\b"),
    ("pharmacy", r"\b(pharmac\w*|pharma|chemists?|druggists?|medicals|medical (store|shop|hall)s?|medicines?|drug (store|house)|jan ?aushadhi)\b"),
    ("lab", r"\b(diagnost\w*|patholog\w*|labs?|laborator\w*|x-? ?ray|scan(s|ning)?|imaging|mri|ultrasound)\b"),
    ("clinic", r"\b(clinics?|poly ?clinic|physio\w*|dispensary|counsell?ing|rehab\w*|opticals?|optician|spa|salon)\b"),
    # "Dr A Rao - Pediatrician, City Hospital" is one doctor; "Dr Rao's Hospital" is a hospital
    ("clinic", r"^(dr|doctor)\b(.*( - |:|,|\()|(?!.*\b(hospitals?|nursing home)\b))"),
    ("hospital", r"\b(hospitals?|hosp|nursing home|medical college|multi ?-?special\w*|super ?-?special\w*|trauma|aiims|"
                 r"(primary|community|urban|rural) health cent(re|er)|p\.?h\.?c|c\.?h\.?c|maternity)\b"),
    ("clinic", r"\bdr\b|\bdoctor\b"),
]
BY_TYPE = {
    "hospital": "hospital", "emergency_department": "hospital", "childrens_hospital": "hospital",
    "pharmacy": "pharmacy", "laboratory_testing": "lab", "diagnostic_imaging": "lab", "radiology": "lab",
    "blood_and_plasma_donation_center": "blood_bank", "maternity_center": "hospital",
    "naturopathic_medicine": "ayush", "homeopathy": "ayush", "acupuncture": "ayush", "ayurveda": "ayush",
}
CLINIC_GROUPS = {"specialized_health_care", "surgery", "pediatric_clinic", "primary_care_or_general_clinic",
                 "reproductive_perinatal_and_womens_care", "specialized_medical_facility", "vision_or_eye_care_clinic"}
GOVERNMENT = re.compile(
    r"\b(government|govt|gov|aiims|esic?|p\.?h\.?c|c\.?h\.?c|u\.?p\.?h\.?c|(primary|community|urban|rural) health cent(re|er)|"
    r"district (head ?quarters? )?hospital|area hospital|civil hospital|rural hospital|railway hospital|"
    r"all india institute of medical|basti dawakhana)\b", re.I)


def read(release: str, folder: str, columns: List[str], keep: Any) -> Iterator[Dict[str, Any]]:
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    import pyarrow.fs as fs

    s3 = fs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=os.environ.get("HTTPS_PROXY"))
    dataset = ds.dataset(f"overturemaps-us-west-2/release/{release}/{folder}/", filesystem=s3, format="parquet")
    west, south, east, north = INDIA
    inside = ((pc.field("bbox", "xmin") < east) & (pc.field("bbox", "xmax") > west)
              & (pc.field("bbox", "ymin") < north) & (pc.field("bbox", "ymax") > south))
    for batch in dataset.to_batches(columns=[*columns, "bbox"], filter=inside & keep, batch_size=20_000):
        for row in batch.to_pylist():
            box = row.pop("bbox")
            yield {**row, "lat": round((box["ymin"] + box["ymax"]) / 2, 5), "lon": round((box["xmin"] + box["xmax"]) / 2, 5)}


def clean(text: Optional[str]) -> str:
    return re.sub(r"\s+", " ", text or "").strip(" ,.-|")


def kind_of(name: str, basic: str, primary: str) -> Optional[str]:
    if "animal" in primary or "veterinar" in primary:
        return None
    for kind, pattern in BY_NAME:
        if re.search(pattern, name, re.I):
            return kind
    if basic == "dental_clinic":
        return "dentist"
    return BY_TYPE.get(primary) or ("clinic" if basic in CLINIC_GROUPS or primary == "doctors_office" else None)


def phone_of(phones: Optional[List[str]]) -> str:
    """The first number that has the right length for India, written the way people dial it."""
    for phone in phones or []:
        digits = re.sub(r"\D", "", phone)
        digits = re.sub(r"^91(?=\d{10,})", "", digits)
        if re.fullmatch(r"18\d{8,9}", digits) and digits[2] in "06":
            return digits  # toll free
        if re.fullmatch(r"[1-9]\d{9}", digits) and not re.search(r"(\d)\1{6}", digits):  # 9000000000 is made up
            return "+91" + digits
    return ""


def places(release: str) -> List[Dict[str, Any]]:
    import pyarrow.compute as pc

    found = []
    columns = ["id", "names", "phones", "addresses", "confidence", "basic_category", "taxonomy", "operating_status"]
    for row in read(release, "theme=places/type=place", columns, pc.field("confidence") >= MIN_CONFIDENCE):
        address = (row["addresses"] or [{}])[0]
        taxonomy = row["taxonomy"] or {}
        if address.get("country") != "IN" or (row["operating_status"] or "open") != "open":
            continue
        if not {"health_care", "pharmacy_and_drug_store"} & set(taxonomy.get("hierarchy") or []):
            continue
        name = clean(((row["names"] or {}).get("primary") or "").split("|")[0])[:120]
        # A name that says only "Hospital" or "Clinic" can't be asked for
        if len(re.sub(r"(?i)\b(hospital|clinic|pharmacy|medical|doctor|the)\b|\W", "", name)) < 3:
            continue
        kind = kind_of(name, row["basic_category"] or "", taxonomy.get("primary") or "")
        if not kind:
            continue
        parts = [clean(address.get("freeform")), clean(address.get("locality"))]
        if parts[1].lower() in parts[0].lower():
            parts.pop()
        pin = re.sub(r"\D", "", address.get("postcode") or "")
        found.append({
            "name": name, "kind": kind, "government": int(kind == "hospital" and bool(GOVERNMENT.search(name))),
            "lat": row["lat"], "lon": row["lon"], "address": ", ".join(p for p in parts if p)[:200],
            "pin": pin if re.fullmatch(r"[1-9]\d{5}", pin) else "", "phone": phone_of(row["phones"]),
            "confidence": round(row["confidence"], 2),
        })
    return without_repeats(found)


def without_repeats(found: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    The same place is often listed several times. Within about 200 m, two of the same kind with the
    same phone or nearly the same name are one place, and the surest listing is kept.
    """
    def words(name: str) -> frozenset:
        plain = re.sub(r"[^\w ]", "", name.lower())
        return frozenset(re.sub(r"s$", "", w) for w in plain.split()) - {"the", "and", "hospital", "clinic", "pharmacy", "medical", "pvt", "ltd"}

    kept, squares = [], defaultdict(list)
    for place in sorted(found, key=lambda p: (-p["confidence"], not p["phone"], len(p["name"]), p["name"], p["lat"])):
        x, y, name = int(place["lon"] / 0.002), int(place["lat"] / 0.002), words(place["name"])
        repeat = any(
            other["kind"] == place["kind"] and (
                (place["phone"] and place["phone"] == other["phone"]) or (name and (name <= other_name or other_name <= name)))
            for i in (-1, 0, 1) for j in (-1, 0, 1) for other, other_name in squares.get((x + i, y + j), ())
        )
        if not repeat:
            kept.append(place)
            squares[x, y].append((place, name))
    return kept


def areas(release: str) -> Iterator[Dict[str, Any]]:
    import pyarrow.compute as pc

    size = {"city": 5, "town": 4, "macrohood": 3, "neighborhood": 3, "microhood": 2, "village": 2, "hamlet": 1}
    columns = ["names", "subtype", "class", "population", "hierarchies"]
    keep = (pc.field("country") == "IN") & pc.field("subtype").isin(["locality", "macrohood", "neighborhood", "microhood"])
    seen = set()
    for row in read(release, "theme=divisions/type=division", columns, keep):
        common = dict((row["names"] or {}).get("common") or [])
        name = clean(common.get("en") or row["names"]["primary"])
        above = [level["name"] for level in (row["hierarchies"] or [[]])[0]
                 if level["subtype"] in ("locality", "county", "region") and level["name"] != row["names"]["primary"]]
        place = ", ".join(reversed(above))
        key = (name.lower(), place, round(row["lat"], 1), round(row["lon"], 1))
        if not name or key in seen:
            continue
        seen.add(key)
        yield {"name": name, "inside": place, "lat": row["lat"], "lon": row["lon"],
               "size": size.get(row["class"] or row["subtype"], 2), "population": row["population"] or 0}


def write(name: str, rows: List[Dict[str, Any]]) -> None:
    path = os.path.join(DATA_DIR, name)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{name}: {len(rows):,} rows, {os.path.getsize(path) / 1e6:.1f} MB")


if __name__ == "__main__":
    release = sys.argv[1]
    os.makedirs(DATA_DIR, exist_ok=True)
    write("areas.csv.gz", list(areas(release)))
    listed = sorted(places(release), key=lambda p: (p["lat"], p["lon"]))
    write("places.csv.gz", [{key: value for key, value in p.items() if key != "confidence"} for p in listed])
    with open(os.path.join(DATA_DIR, "release.txt"), "w", encoding="utf-8") as f:
        f.write(release)
