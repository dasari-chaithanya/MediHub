"""
Compares medicines with the allergies in a health profile. Fixed lists, no AI.

An allergy is matched by ingredient ("ibuprofen", or a brand such as "Combiflam"), and by family:
someone allergic to penicillin must be warned about amoxicillin. Whatever isn't recognised, such as
"peanuts" or a misspelt name, is reported as not checked.

No doctor or pharmacist has reviewed the families yet.
"""
import re
import sqlite3
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from medicine_safety.checker import Medicine, by_name


@dataclass(frozen=True)
class Family:
    name: str
    asked: str    # how people write an allergy to the whole family
    members: str  # ingredients that belong to it
    related: str = r"(?!)"  # ingredients of another family that can also cause a reaction


_PENICILLINS = r"cillin\b"
_CEPHALOSPORINS = r"\b(cef|ceph)"
_PENEMS = r"penem\b"

FAMILIES = [
    Family("penicillin", r"\bpenicillins?\b", _PENICILLINS, rf"{_CEPHALOSPORINS}|{_PENEMS}"),
    Family("cephalosporin", r"\b(cephalosporins?|cefalosporins?)\b", _CEPHALOSPORINS, rf"{_PENICILLINS}|{_PENEMS}"),
    Family("sulfa antibiotic", r"\b(sul(f|ph)a|sul(f|ph)onamides?)\b", r"\bsul(f|ph)a(?!te)\w+"),
    Family("anti-inflammatory painkiller (NSAID)", r"\b(nsaids?|pain ?killers?|anti-?inflammator\w+)\b",
           r"\b(aspirin|acetylsalicylic|\w*fenac|\w*profen|naproxen|\w+oxicam|\w+coxib|nimesulide|ketorolac|mefenamic|"
           r"indomethacin|etodolac|propyphenazone)\b"),
    Family("macrolide antibiotic", r"\bmacrolides?\b", r"thromycin\b"),
    Family("quinolone antibiotic", r"\b(fluoro)?quinolones?\b", r"floxacin\b"),
    Family("tetracycline", r"\btetracyclines?\b", r"cycline\b"),
]


@dataclass(frozen=True)
class _Allergy:
    text: str
    same_as: frozenset  # Ingredient.same_as of what it names
    families: tuple


def _understand(lists: sqlite3.Connection, text: str) -> Optional[_Allergy]:
    name = re.sub(r"\b(allerg\w+|to|tablets?|medicines?|drugs?|antibiotics?)\b", " ", text, flags=re.I).strip(" ,.") or text
    found = by_name(lists, name)
    names = [i.name for i in found.ingredients] or [name]
    families = tuple(f for f in FAMILIES if re.search(f.asked, text, re.I) or any(re.search(f.members, n, re.I) for n in names))
    if not found.ingredients and not families:
        return None
    return _Allergy(text, frozenset(i.same_as for i in found.ingredients), families)


def check(lists: sqlite3.Connection, medicines: List[Medicine], allergies: List[str]) -> Dict[str, Any]:
    """
    "warnings": how is "same" (the allergy names this ingredient), "family" or "related", worst first.
    "not_checked": allergies that Ayuva doesn't know as a medicine.
    """
    warnings, not_checked = [], []
    for text in allergies:
        allergy = _understand(lists, text)
        if not allergy:
            not_checked.append(text)
            continue
        for medicine in medicines:
            for i in medicine.ingredients:
                family = next((f for f in allergy.families if re.search(f.members, i.name, re.I)), None)
                related = next((f for f in allergy.families if re.search(f.related, i.name, re.I)), None)
                if i.same_as in allergy.same_as:
                    how, found = "same", None
                elif family:
                    how, found = "family", family
                elif related:
                    how, found = "related", related
                else:
                    continue
                warnings.append({"medicine": medicine.name, "ingredient": i.name, "allergy": text, "how": how,
                                 "family": found.name if found else None})
    warnings.sort(key=lambda w: ["same", "family", "related"].index(w["how"]))
    return {"warnings": warnings, "not_checked": not_checked}
