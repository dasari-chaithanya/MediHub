"""
Makes the lists in data/ for the medicine safety check. Only needed to update them.
    python -m medicine_safety.build_data <folder of openmrs-ddi-knowledge-base> <indian_medicine_data.csv>

Clashes: DDInter 2.0 (https://ddinter2.scbdd.com, CC BY-NC-SA 4.0, not for commercial use), as put
together by https://github.com/pbiondich/openmrs-ddi-knowledge-base (MPL 2.0).
Names: https://github.com/junioralive/Indian-Medicine-Dataset (MIT).
"""
import csv
import gzip
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
from collections import defaultdict
from typing import Any, Dict, Iterable, List, Tuple

from medicine_safety import store
from medicine_safety.ingredients import find_drug, plain_name

DATA_DIR = store.DATA_DIR


def save(name: str, columns: List[str], rows: Iterable[Tuple]) -> None:
    path = os.path.join(DATA_DIR, f"{name}.csv.gz")
    count = 0
    with open(path, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as packed:
        with io.TextIOWrapper(packed, encoding="utf-8", newline="") as text:
            writer = csv.writer(text, lineterminator="\n")
            writer.writerow(columns)
            for row in rows:
                writer.writerow(row)
                count += 1
    print(f"{name}: {count:,} rows, {os.path.getsize(path) / 1e6:.1f} MB")


def drug_names(drugs: List[Dict[str, Any]]) -> Dict[str, str]:
    """Every name to one drug. A drug's own name wins over a name that RxNorm or a country gives it."""
    names: Dict[str, str] = {}
    for drug in drugs:
        names.setdefault(drug["name"].lower().strip(), drug["id"])
    for drug in drugs:
        if "(" not in drug["name"]:  # "Cyclosporine (ophthalmic)" must not take the name "cyclosporine"
            for name in [drug["rxnorm_name"] or "", *drug["international_names"]]:
                if name:
                    names.setdefault(name.lower().strip(), drug["id"])
    return names


def shared_names(conn: sqlite3.Connection, path: str) -> Iterable[Tuple[str, str, str, str]]:
    """Brand names on sale in India that companies use for different drugs (swallowed, one ingredient)."""
    brands: Dict[str, Dict[str, Tuple[str, str, str]]] = defaultdict(dict)
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["Is_discontinued"].upper() != "FALSE" or row["short_composition2"].strip():
                continue
            if not re.search(r"\b(tablet|capsule|syrup|suspension)\b", row["name"], re.I):
                continue
            ingredient, brand = plain_name(row["short_composition1"]), store.brand_key(row["name"])
            if len(brand) < 4 or not ingredient:
                continue
            drug = find_drug(conn, ingredient)
            same_as = drug["same_as"] if drug else ingredient.lower().split()[0]
            brands[brand].setdefault(same_as, (ingredient, row["name"], row["manufacturer_name"]))
    for brand, drugs in sorted(brands.items()):
        listed = sorted(drugs.values())
        firsts = [d[0].lower().split()[0] for d in listed]
        # Rabeprazole and dexrabeprazole are forms of one drug, not a dangerous mix-up
        kept = [d for i, d in enumerate(listed)
                if not any(firsts[i] != other and other in firsts[i] for other in firsts) and firsts[i] not in firsts[:i]]
        if len(kept) > 1:
            for ingredient, product, company in kept:
                yield brand, ingredient, product, company


def main() -> None:
    source, names_path = sys.argv[1], sys.argv[2]
    with open(os.path.join(source, "out", "ddi_knowledge_base.json"), encoding="utf-8") as f:
        data = json.load(f)
    used = {row[3] for row in data["interactions"]}
    save("drugs", ["drug_id", "name", "same_as"], ((d["id"], d["name"], d["rxcui"] or d["id"]) for d in data["drugs"]))
    save("drug_names", ["name", "drug_id"], sorted(drug_names(data["drugs"]).items()))
    save("reasons", ["reason_id", "reason"],
         ((k, m["text"]) for k, m in data["mechanisms"].items() if k in used and m["text"]))
    save("clashes", ["drug_a", "drug_b", "severity", "reason_id"],
         sorted((*sorted(row[:2]), row[2], row[3]) for row in data["interactions"]))
    save("shared_names", ["brand", "ingredient", "product", "company"], [])
    commit = subprocess.run(["git", "-C", source, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()

    def release(step: str) -> None:
        with open(os.path.join(DATA_DIR, "release.txt"), "w", encoding="utf-8") as f:
            f.write(f"DDInter 2.0, {commit}{step}\n")

    release(" (unfinished)")
    store.prepare()  # the brand names are compared through the drug names above
    conn = store.connect()
    save("shared_names", ["brand", "ingredient", "product", "company"], list(shared_names(conn, names_path)))
    conn.close()
    release("")
    store.prepare()


if __name__ == "__main__":
    main()
