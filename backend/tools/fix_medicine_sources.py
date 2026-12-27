"""
Removes source links that were never real, and records which medicines had
their ingredients checked against a public dataset.

Why: most 1mg and PharmEasy links end in numbers that go up by exactly one
from each medicine to the next. Real shop links do not do that, and the ones
tried open other medicines or fail.

Usage:
    python tools\\fix_medicine_sources.py path\\to\\indian_medicine_data.json
(from https://github.com/junioralive/Indian-Medicine-Dataset, MIT licence)
"""
import json
import re
import sqlite3
import sys
from collections import defaultdict

import use_backend  # noqa: F401  (must come first)

from db_manager import DB_PATH
from label_matcher import ingredient_key, parse_composition, product_key

SHOP_LINK = re.compile(r"(1mg|pharmeasy)\.[a-z]+/.*-(\d+)/?$")


def numbered_links(rows):
    """Row ids of links whose number is one away from a neighbouring medicine's."""
    by_shop = defaultdict(list)
    for row_id, url in rows:
        m = SHOP_LINK.search(url)
        if m:
            by_shop[m.group(1)].append((row_id, int(m.group(2))))
    bad = set()
    for links in by_shop.values():
        for (id_a, a), (id_b, b) in zip(links, links[1:]):
            if b - a == 1:
                bad.update((id_a, id_b))
    return bad


def checked_medicines(medicines, dataset):
    """Same product name, same ingredients, same strengths where both give them."""
    by_name = defaultdict(list)
    for item in dataset:
        parts = [item.get("short_composition1") or "", item.get("short_composition2") or ""]
        by_name[product_key(item["name"])].append([p for p in parts if p.strip()])
    checked = []
    for medicine_id, name, composition in medicines:
        ours = parse_composition(composition)
        for parts in by_name.get(product_key(name), []):
            # The dataset lists two ingredients at most, so longer ones stay unchecked.
            theirs = {ingredient_key(p): parse_amount(p) for p in parts}
            if set(theirs) == set(ours) and all(
                not ours[k] or not theirs[k] or ours[k] == theirs[k] for k in ours
            ):
                checked.append(medicine_id)
                break
    return checked


def parse_amount(part):
    from label_matcher import strengths_in
    amounts = strengths_in(part)
    return amounts[0] if amounts else None


def main(dataset_path):
    with open(dataset_path, encoding="utf-8") as f:
        dataset = json.load(f)
    conn = sqlite3.connect(DB_PATH)
    with conn:
        rows = conn.execute("SELECT id, source_url FROM medicine_sources ORDER BY medicine_id, id").fetchall()
        bad = numbered_links(rows)
        conn.executemany("DELETE FROM medicine_sources WHERE id = ?", [(i,) for i in bad])
        conn.execute("CREATE TABLE IF NOT EXISTS medicine_checks (medicine_id TEXT PRIMARY KEY REFERENCES medicines(medicine_id), checked_against TEXT NOT NULL)")
        conn.execute("DELETE FROM medicine_checks")
        medicines = conn.execute("SELECT medicine_id, product_name, generic_composition FROM medicines").fetchall()
        checked = checked_medicines(medicines, dataset)
        conn.executemany("INSERT INTO medicine_checks VALUES (?, 'junioralive/Indian-Medicine-Dataset')", [(m,) for m in checked])
    conn.close()
    print(f"Removed {len(bad)} of {len(rows)} source links.")
    print(f"Ingredients checked for {len(checked)} of {len(medicines)} medicines.")


if __name__ == "__main__":
    main(sys.argv[1])
