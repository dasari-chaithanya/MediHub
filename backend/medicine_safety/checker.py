"""
Compares the ingredients of two or more medicines: clashes, and one ingredient taken twice.

Everything comes from lists, never from AI. The lists have gaps, so a result says what was not
covered, and an empty result means "nothing found", not "safe".
"""
import sqlite3
from dataclasses import dataclass, field
from itertools import combinations
from typing import Any, Dict, List, Optional

from db_manager import get_conn
from label_matcher import FORM_WORDS, name_tokens
from medicine_safety import store
from medicine_safety.ingredients import Ingredient, find_drug, ingredients_of

SEVERITIES = ["Major", "Moderate", "Minor", "Unknown"]


@dataclass(frozen=True)
class Medicine:
    name: str
    medicine_id: Optional[str] = None  # None: typed by the person and not one of Ayuva's medicines
    composition: str = ""
    dosage_form: str = ""
    ingredients: List[Ingredient] = field(default_factory=list)  # empty: Ayuva doesn't know what's in it


def _rows(sql: str, values: tuple = ()) -> List[sqlite3.Row]:
    conn = get_conn()
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(f"SELECT medicine_id, product_name, generic_composition, dosage_form FROM medicines {sql}",
                            values).fetchall()
    finally:
        conn.close()


def _medicine(lists: sqlite3.Connection, row: sqlite3.Row) -> Medicine:
    composition, dosage_form = row["generic_composition"] or "", row["dosage_form"] or ""
    return Medicine(row["product_name"], row["medicine_id"], composition, dosage_form,
                    ingredients_of(lists, composition, dosage_form))


def by_id(lists: sqlite3.Connection, medicine_id: str) -> Optional[Medicine]:
    rows = _rows(
        "WHERE medicine_id = COALESCE((SELECT medicine_id FROM medicine_merges WHERE old_id = ? COLLATE NOCASE), ?) "
        "COLLATE NOCASE", (medicine_id, medicine_id))
    return _medicine(lists, rows[0]) if rows else None


def _name_key(name: str) -> tuple:
    return tuple(t for t in name_tokens(name) if t not in FORM_WORDS)


def by_name(lists: sqlite3.Connection, name: str) -> Medicine:
    """
    A name someone typed: one of Ayuva's medicines, or an ingredient such as "warfarin 5mg".
    When Ayuva has the name with different ingredients, it can't tell which one they have.
    """
    key = _name_key(name)
    found = [_medicine(lists, row) for row in _rows("") if key and _name_key(row["product_name"]) == key]
    if found:
        contents = {tuple((i.same_as, i.amount_mg) for i in sorted(m.ingredients, key=lambda i: i.same_as)) for m in found}
        return found[0] if len(contents) == 1 else Medicine(name)
    typed = ingredients_of(lists, name)
    if typed and all(i.drug_id for i in typed):
        return Medicine(name, composition=name, ingredients=typed)
    return Medicine(name)


def same_name(lists: sqlite3.Connection, name: str, ingredients: List[Ingredient]) -> List[Dict[str, str]]:
    """Other medicines sold in India under this brand name."""
    rows = lists.execute(
        "SELECT ingredient, product, company FROM shared_names WHERE brand = ?", (store.brand_key(name),)).fetchall()
    known = {i.same_as for i in ingredients}
    others = []
    for row in rows:
        drug = find_drug(lists, row["ingredient"])
        if (drug["same_as"] if drug else row["ingredient"].lower()) not in known:
            others.append(dict(row))
    return others


def _clash(lists: sqlite3.Connection, a: Ingredient, b: Ingredient) -> Optional[sqlite3.Row]:
    if not a.drug_id or not b.drug_id:
        return None
    return lists.execute(
        "SELECT severity, reason FROM clashes LEFT JOIN reasons USING (reason_id) WHERE drug_a = ? AND drug_b = ?",
        tuple(sorted((a.drug_id, b.drug_id)))).fetchone()


def compare(lists: sqlite3.Connection, medicines: List[Medicine]) -> Dict[str, List[Dict[str, Any]]]:
    """Ingredients within one product aren't compared: they were put together on purpose."""
    repeated: Dict[str, Dict[str, Any]] = {}
    clashes: Dict[tuple, Dict[str, Any]] = {}
    for one, other in combinations(medicines, 2):
        for a in one.ingredients:
            for b in other.ingredients:
                if a.same_as == b.same_as:
                    entry = repeated.setdefault(a.same_as, {"names": [], "medicines": []})
                    entry["names"] = list(dict.fromkeys([*entry["names"], a.name, b.name]))
                    entry["medicines"] = list(dict.fromkeys([*entry["medicines"], one.name, other.name]))
                    continue
                found = _clash(lists, a, b)
                if not found:
                    continue
                entry = clashes.setdefault(tuple(sorted((a.same_as, b.same_as))), {
                    "ingredients": [a.name, b.name], "severity": found["severity"], "reason": found["reason"],
                    "medicines": [], "outside_only": a.outside_only or b.outside_only,
                })
                pair = [one.name, other.name]
                if pair not in entry["medicines"]:
                    entry["medicines"].append(pair)
    return {
        "same_ingredient": list(repeated.values()),
        "clashes": sorted(clashes.values(), key=lambda c: SEVERITIES.index(c["severity"])),
    }


def check(lists: sqlite3.Connection, medicines: List[Medicine]) -> Dict[str, Any]:
    return {
        "medicines": [
            {
                "name": m.name,
                "medicine_id": m.medicine_id,
                "ingredients": [i.name for i in m.ingredients],
                "not_covered": [i.name for i in m.ingredients if not i.drug_id],
                "same_name": same_name(lists, m.name, m.ingredients),
            }
            for m in medicines
        ],
        **compare(lists, medicines),
    }
