"""
Phase 8 test: does RapidFuzz matching work against REAL garbled OCR output,
using the REAL seeded database, with NO image preprocessing and NO text cleaning?

This is a diagnostic script, not the final matcher. It shows raw match scores
so we can decide whether Phase 5 (preprocessing) or Phase 7 (text cleaning)
is the higher-priority next step.

Usage:
    python match_test.py
    (edit OCR_LINES below to paste in whatever ocr_raw_test.py printed)
"""
import sqlite3
import os
from rapidfuzz import fuzz, process

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "ayuva.db")

# Paste the exact raw OCR lines you got from ocr_raw_test.py here.
# This is your REAL Dolo 650 photo output, unedited.
OCR_LINES = [
    "Pho} DrHooa iis",
    "Paracetas hott 650 mg",
    "Store in adtys& dark place,",
    "#\\ a temperatiste not exceeding 30°C,",
    "hg Seracelamol more than daily",
    "nay CRs SenoUsy ;",
    "Dolo-kS0 Dolo-kry Dokhasil",
    "HirG6 Dale s50 Doin Dos cay",
]


def build_search_index(conn):
    """
    Pull every brand_name, product_name, alias, and ocr_variation from the DB
    into a flat list of (text, medicine_id, source_field) so we can fuzzy-match
    OCR lines against all of them at once.
    """
    cur = conn.cursor()
    index = []

    cur.execute("SELECT medicine_id, brand_name, product_name FROM medicines")
    for medicine_id, brand_name, product_name in cur.fetchall():
        index.append((brand_name, medicine_id, "brand_name"))
        index.append((product_name, medicine_id, "product_name"))

    cur.execute("SELECT medicine_id, alias_text FROM medicine_aliases")
    for medicine_id, alias in cur.fetchall():
        index.append((alias, medicine_id, "alias"))

    cur.execute("SELECT medicine_id, ocr_variation_text FROM medicine_ocr_variations")
    for medicine_id, ocr_var in cur.fetchall():
        index.append((ocr_var, medicine_id, "ocr_variation"))

    return index


def match_line_against_index(line, index, top_n=3):
    choices = [entry[0] for entry in index]
    results = process.extract(line, choices, scorer=fuzz.WRatio, limit=top_n)
    matches = []
    for matched_text, score, idx in results:
        _, medicine_id, source_field = index[idx]
        matches.append((matched_text, medicine_id, source_field, score))
    return matches


def main():
    if not os.path.exists(DB_PATH):
        print(f"NO DATABASE at {DB_PATH} - run db_manager.py seed first")
        return

    conn = sqlite3.connect(DB_PATH)
    index = build_search_index(conn)
    print(f"Search index built: {len(index)} entries from DB")
    print()

    # Track best score seen per medicine_id across all OCR lines
    best_per_medicine = {}

    for line in OCR_LINES:
        line = line.strip()
        if not line:
            continue
        print(f"OCR line: {line!r}")
        matches = match_line_against_index(line, index)
        for matched_text, medicine_id, source_field, score in matches:
            print(f"    -> {matched_text!r} (medicine={medicine_id}, field={source_field}, score={score:.1f})")
            if medicine_id not in best_per_medicine or score > best_per_medicine[medicine_id][0]:
                best_per_medicine[medicine_id] = (score, matched_text, source_field, line)
        print()

    print("=" * 60)
    print("BEST OVERALL MATCH PER MEDICINE (across all OCR lines):")
    ranked = sorted(best_per_medicine.items(), key=lambda x: -x[1][0])
    for medicine_id, (score, matched_text, source_field, line) in ranked:
        print(f"  {medicine_id}: score={score:.1f}  matched {line!r} -> {matched_text!r} ({source_field})")

    conn.close()


if __name__ == "__main__":
    main()