"""Turns "Diclofenac Sodium 50mg + Paracetamol 325mg" into drugs that can be looked up in the clash list."""
import re
import sqlite3
from dataclasses import dataclass
from typing import List, Optional

from label_matcher import SALT_WORDS, strengths_in

# Names used in India that the clash list spells differently. Checked one by one: each pair is the same
# drug, or a salt or form that clashes in the same way.
OTHER_NAMES = {
    "aluminium hydroxide": "aluminum hydroxide", "dried aluminium hydroxide gel": "aluminum hydroxide",
    "dried aluminum hydroxide": "aluminum hydroxide", "acetylsalicylic acid": "aspirin", "soluble aspirin": "aspirin",
    "calcium": "calcium carbonate", "elemental calcium": "calcium carbonate", "carbonyl iron": "iron",
    "dabigatran etexilate mesylate": "dabigatran etexilate", "dapagliflozin propanediol": "dapagliflozin",
    "dried ferrous sulfate": "ferrous sulfate anhydrous", "ferrous ascorbate": "iron", "ferric ammonium citrate": "iron",
    "glycopyrrolate": "glycopyrronium", "l-carnitine": "levocarnitine", "liquid paraffin": "mineral oil",
    "methylcobalamin": "mecobalamin", "milk of magnesia": "magnesium hydroxide", "multivitamins": "multivitamin",
    "multivitamins with minerals and trace elements": "multivitamin with minerals", "n-acetylcysteine": "acetylcysteine",
    "natural micronized progesterone": "progesterone", "neostigmine methylsulfate": "neostigmine",
    "perindopril arginine": "perindopril", "alpha lipoic acid": "lipoic acid", "povidone iodine": "povidone-iodine",
    "rizatriptan benzoate": "rizatriptan", "salmeterol xinafoate": "salmeterol", "sevelamer carbonate": "sevelamer",
    "sodium picosulfate": "picosulfuric acid", "sonamukhi": "senna leaf", "succinylcholine chloride": "succinylcholine",
    "thyroxine": "levothyroxine", "tocopheryl": "vitamin e", "triamcinolone acetonide": "triamcinolone",
    "vitamin c": "ascorbic acid", "vitamin d3": "cholecalciferol", "zinc": "zinc sulfate", "ciclopirox olamine": "ciclopirox",
    "zinc sulfate monohydrate": "zinc sulfate",
}
_ROUTES = [
    ("ophthalmic", r"\b(eye|ophthalmic)\b"), ("otic", r"\bear\b"), ("nasal", r"\bnasal\b"),
    ("topical", r"\b(topical|cream|ointment|shampoo|lotion|soap|dusting)\b"),
]


@dataclass(frozen=True)
class Ingredient:
    name: str                 # as the pack writes it, without the strength
    amount_mg: Optional[float]
    drug_id: Optional[str]    # None: the clash list doesn't have it
    same_as: str              # equal for two forms of one drug, such as omeprazole and esomeprazole
    outside_only: bool        # used on the skin, eye, ear or nose, but the list only has the swallowed form


def route_of(dosage_form: Optional[str]) -> Optional[str]:
    text = (dosage_form or "").lower()
    return next((route for route, pattern in _ROUTES if re.search(pattern, text)), None)


def split_composition(text: str) -> List[str]:
    """Splits at " + ", except inside brackets."""
    parts, depth, start = [], 0, 0
    for i, letter in enumerate(text):
        depth += (letter == "(") - (letter == ")")
        if letter == "+" and depth <= 0:
            parts.append(text[start:i])
            start = i + 1
    return [p.strip() for p in [*parts, text[start:]] if p.strip()]


def plain_name(part: str) -> str:
    """ "Clopidogrel Bisulphate (equivalent to Clopidogrel 75mg)" -> "Clopidogrel Bisulphate" """
    text = re.sub(r"\(.*?\)|\(.*$", " ", part)
    text = re.split(r"\s\d", " ".join(text.split()))[0]
    return text.strip(" ,.-") or part.strip()


def find_drug(conn: sqlite3.Connection, name: str, route: Optional[str] = None) -> Optional[sqlite3.Row]:
    """The drug with exactly this name, also without its salt. Never a guess from a similar spelling."""
    name = " ".join(name.lower().split())
    core = " ".join(w for w in re.findall(r"[a-z0-9\-']+", name) if w not in SALT_WORDS)
    tries = []
    for candidate in (name, core):
        if candidate:
            tries += [OTHER_NAMES.get(candidate, candidate)]
    if route:
        tries = [f"{t} ({route})" for t in tries] + tries
    for candidate in tries:
        found = conn.execute(
            "SELECT d.* FROM drug_names n JOIN drugs d USING (drug_id) WHERE n.name = ?", (candidate,)).fetchone()
        if found:
            return found
    return None


def ingredients_of(conn: sqlite3.Connection, composition: str, dosage_form: Optional[str] = None) -> List[Ingredient]:
    route = route_of(dosage_form)
    found = []
    for part in split_composition(composition or ""):
        name = plain_name(part)
        drug = find_drug(conn, name, route)
        amounts = [amount for amount, unit in strengths_in(re.sub(r"\(.*?\)", " ", part)) if unit == "mg"]
        found.append(Ingredient(
            name=name,
            amount_mg=amounts[0] if amounts else None,
            drug_id=drug["drug_id"] if drug else None,
            same_as=(drug["same_as"] if drug else " ".join(name.lower().split())),
            outside_only=bool(route and drug and f"({route})" not in drug["name"].lower()),
        ))
    return found
