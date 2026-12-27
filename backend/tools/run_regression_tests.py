"""
Regression test suite for the AYUVA identification pipeline.

Runs every known real test photo through identify_medicine() and checks
the result against the expected correct answer. Exists because we found
a real case (Tesseract version drift between environments) where the same
code produced different results on different machines - this script gives
a single, fast, repeatable way to check "does the pipeline still work
correctly on THIS machine" after any code change, library upgrade, or
environment change, instead of manually re-running and eyeballing 5 photos.

Usage:
    python tools\run_regression_tests.py

Add new photos to TEST_CASES below as you collect more real test images
(e.g. once Dart 650 and Hifenac SP photos are available).

Exit code 0 = all tests passed or degraded gracefully as expected.
Exit code 1 = something that used to work now gives a WRONG answer
(not just a lower confidence - an actively incorrect identification).
"""
import os
import sys

import use_backend  # noqa: F401  (must come first)

from local_pill_lookup import identify_medicine

# The photos are in Ayuva/data-source/test_photos
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEST_PHOTOS_DIR = os.path.join(SCRIPT_DIR, "..", "..", "data-source", "test_photos")

# Each entry: (photo_filename, expected_medicine_id, expected_product_name,
#              minimum_acceptable_status)
#
# minimum_acceptable_status options:
#   "success_or_confirm" - must correctly identify at HIGH or MEDIUM confidence
#   "no_wrong_guess"     - LOW confidence is fine (photo is genuinely hard),
#                          but if it DOES commit to an answer, that answer
#                          must be correct - a wrong HIGH/MEDIUM guess is
#                          a real failure, a correct LOW refusal is not
TEST_CASES = [
    ("dolo650_real.jpg",      "AYUVA-000001", "Dolo 650",    "success_or_confirm"),
    ("paracip650_a.jpg",      "AYUVA-000005", "Paracip 650", "success_or_confirm"),
    ("paracip650_b.jpg",      "AYUVA-000005", "Paracip 650", "no_wrong_guess"),
    ("paracip650_c.jpg",      "AYUVA-000005", "Paracip 650", "no_wrong_guess"),
    ("lpar_a.jpg",            "AYUVA-000006", "L-par 2mg",   "success_or_confirm"),
]


def resolve_photo_path(filename):
    """Check TEST_PHOTOS_DIR first (new layout), fall back to the script's
    own directory (old flat layout) so this still works either way."""
    new_path = os.path.join(TEST_PHOTOS_DIR, filename)
    if os.path.exists(new_path):
        return new_path
    old_path = os.path.join(SCRIPT_DIR, filename)
    if os.path.exists(old_path):
        return old_path
    return new_path  # doesn't exist either way - return this for the error message


def run_test(photo_filename, expected_id, expected_name, min_status):
    photo = resolve_photo_path(photo_filename)
    if not os.path.exists(photo):
        return "SKIPPED", f"photo not found: {photo_filename} (looked in {TEST_PHOTOS_DIR} and script dir)", None

    result = identify_medicine(photo)
    confidence = result["meta"]["confidence_score"]
    listed = [a["medicine_id"] for a in result["alternatives"]]
    level = result["meta"]["confidence_level"]

    identified = result.get("identified_product")
    identified_id = identified["medicine_id"] if identified else None
    identified_name = identified["product_name"] if identified else None

    if min_status == "success_or_confirm":
        if identified_id == expected_id:
            return "PASS", f"{identified_name} at {confidence:.1f} ({level})", result
        elif identified_id is None and listed[:1] == [expected_id]:
            return "PASS", f"not sure, but lists {expected_name} first for the person to confirm", result
        else:
            got = identified_name or "(no identification - LOW confidence)"
            return "FAIL", f"expected {expected_name}, got {got} ({confidence:.1f} {level})", result

    elif min_status == "no_wrong_guess":
        if identified_id is None:
            return "PASS", f"correctly declined to guess ({confidence:.1f} {level}) - acceptable for a hard photo", result
        elif identified_id == expected_id:
            return "PASS", f"correctly identified {identified_name} at {confidence:.1f} ({level}) - better than expected!", result
        else:
            return "FAIL", f"WRONG GUESS: said {identified_name} but this is actually {expected_name} ({confidence:.1f} {level})", result

    return "ERROR", f"unknown min_status: {min_status}", result


def main():
    print("AYUVA Pipeline Regression Test")
    print("=" * 70)

    results = []
    for photo, expected_id, expected_name, min_status in TEST_CASES:
        status, detail, _ = run_test(photo, expected_id, expected_name, min_status)
        results.append((photo, status, detail))
        marker = {"PASS": "PASS", "FAIL": "FAIL !!!", "SKIPPED": "SKIP", "ERROR": "ERROR"}[status]
        print(f"[{marker:>8}] {photo:<25} {detail}")

    print("=" * 70)
    passed = sum(1 for _, s, _ in results if s == "PASS")
    failed = sum(1 for _, s, _ in results if s == "FAIL")
    skipped = sum(1 for _, s, _ in results if s == "SKIPPED")
    print(f"Results: {passed} passed, {failed} FAILED, {skipped} skipped (photo not found)")

    if failed > 0:
        print()
        print("FAILURES mean the pipeline gave a WRONG confident answer on a photo")
        print("it previously handled correctly (or should handle correctly) -")
        print("this needs investigation before trusting the pipeline further.")
        sys.exit(1)
    else:
        print()
        print("No wrong guesses on any tested photo.")
        sys.exit(0)


if __name__ == "__main__":
    main()