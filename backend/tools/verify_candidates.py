"""
Phase 9 test: candidate verification.

match_test.py (Phase 8) proved that single-score fuzzy matching can't reliably
tell Dolo 650 apart from Dart 650, because both share "650" and "Paracetamol"
in their text. This script fixes that by scoring each candidate on THREE
separate signals - brand, strength, composition - then combining them,
instead of one blended string-similarity score.

Usage:
    python verify_candidates.py
    (edit OCR_LINES below with real ocr_raw_test.py output)
"""
import sqlite3
import os
import re
from rapidfuzz import fuzz

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "ayuva.db")

# Same real Dolo 650 OCR output used in match_test.py, for direct comparison.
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

FULL_OCR_TEXT = " ".join(OCR_LINES)

# Weights: brand identity matters most (that's what distinguishes Dolo vs Dart),
# strength and composition confirm it, they don't identify it alone.
WEIGHTS = {
    "brand": 0.5,
    "strength": 0.25,
    "composition": 0.25,
}


def extract_strength_numbers(text):
    """
    Pull out number+mg patterns like '650mg', '650 mg', '100/325/15mg',
    normalized (whitespace stripped, lowercased) so '650 mg' and '650mg'
    compare as equal.
    """
    raw_matches = re.findall(r"\d+(?:\.\d+)?\s*mg", text, re.IGNORECASE)
    normalized = {re.sub(r"\s+", "", m).lower() for m in raw_matches}
    return normalized


def get_all_medicines(conn):
    cur = conn.cursor()
    cur.execute("""
        SELECT medicine_id, brand_name, product_name, generic_composition, strength
        FROM medicines
    """)
    return cur.fetchall()


def get_ocr_variations(conn, medicine_id):
    cur = conn.cursor()
    cur.execute("SELECT ocr_variation_text FROM medicine_ocr_variations WHERE medicine_id = ?", (medicine_id,))
    return [r[0] for r in cur.fetchall()]


def get_aliases(conn, medicine_id):
    cur = conn.cursor()
    cur.execute("SELECT alias_text FROM medicine_aliases WHERE medicine_id = ?", (medicine_id,))
    return [r[0] for r in cur.fetchall()]


def score_brand(full_text, brand_name, ocr_variations, aliases):
    """
    Best fuzzy score of brand_name OR any of its known OCR-garbled variants
    OR aliases, found anywhere in the full OCR text (partial match, since
    brand name is usually a substring of a longer noisy line).
    """
    candidates = [brand_name] + ocr_variations + aliases
    best = 0
    for candidate in candidates:
        score = fuzz.partial_ratio(candidate.lower(), full_text.lower())
        best = max(best, score)
    return best


def score_strength(full_text, strength):
    """
    Compare the set of numeric strength values found in OCR text against
    the medicine's declared strength. Exact numeric overlap = high score,
    since 'contains 650mg somewhere' is common (many meds share strengths)
    this is a CONFIRMING signal, not a distinguishing one - hence lower weight.
    """
    ocr_numbers = extract_strength_numbers(full_text)
    declared_numbers = extract_strength_numbers(strength or "")
    if not declared_numbers:
        return 0
    overlap = ocr_numbers & declared_numbers
    return 100 if overlap else 0


def score_composition(full_text, generic_composition):
    """
    Fuzzy match the active ingredient name(s) against OCR text.
    Also a confirming signal - many products share 'Paracetamol'.
    """
    if not generic_composition:
        return 0
    # Take just the drug name words, not the mg numbers, for this check
    comp_words = re.sub(r"\d+(?:\.\d+)?\s*mg", "", generic_composition, flags=re.IGNORECASE)
    comp_words = comp_words.replace("+", " ").strip()
    if not comp_words:
        return 0
    return fuzz.partial_ratio(comp_words.lower(), full_text.lower())


def verify_candidates(conn, full_text):
    medicines = get_all_medicines(conn)
    results = []

    for medicine_id, brand_name, product_name, generic_composition, strength in medicines:
        ocr_variations = get_ocr_variations(conn, medicine_id)
        aliases = get_aliases(conn, medicine_id)

        brand_score = score_brand(full_text, brand_name, ocr_variations, aliases)
        strength_score = score_strength(full_text, strength)
        composition_score = score_composition(full_text, generic_composition)

        combined = (
            brand_score * WEIGHTS["brand"]
            + strength_score * WEIGHTS["strength"]
            + composition_score * WEIGHTS["composition"]
        )

        results.append({
            "medicine_id": medicine_id,
            "brand_name": brand_name,
            "product_name": product_name,
            "brand_score": brand_score,
            "strength_score": strength_score,
            "composition_score": composition_score,
            "combined_score": combined,
        })

    results.sort(key=lambda r: -r["combined_score"])
    return results


def classify_confidence(score):
    if score >= 90:
        return "HIGH - auto-identify"
    elif score >= 70:
        return "MEDIUM - ask user to confirm"
    else:
        return "LOW - ask for clearer image"


def main():
    if not os.path.exists(DB_PATH):
        print(f"NO DATABASE at {DB_PATH} - run db_manager.py seed first")
        return

    conn = sqlite3.connect(DB_PATH)

    print(f"Full OCR text being analyzed:\n  {FULL_OCR_TEXT!r}\n")
    print("=" * 70)

    results = verify_candidates(conn, FULL_OCR_TEXT)

    print(f"{'Medicine':<20} {'Brand':>7} {'Strength':>9} {'Comp':>6} {'Combined':>9}")
    print("-" * 70)
    for r in results:
        print(
            f"{r['product_name']:<20} "
            f"{r['brand_score']:>7.1f} "
            f"{r['strength_score']:>9.1f} "
            f"{r['composition_score']:>6.1f} "
            f"{r['combined_score']:>9.1f}"
        )

    print()
    top = results[0]
    runner_up = results[1] if len(results) > 1 else None
    gap = top["combined_score"] - runner_up["combined_score"] if runner_up else None

    print(f"TOP MATCH: {top['product_name']} (combined score {top['combined_score']:.1f})")
    print(f"CONFIDENCE: {classify_confidence(top['combined_score'])}")
    if gap is not None:
        print(f"GAP over runner-up ({runner_up['product_name']}): {gap:.1f} points")

    conn.close()


if __name__ == "__main__":
    main()