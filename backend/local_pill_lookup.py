"""
Identifies a medicine from a photo of its strip or box.

    photo -> services/ocr.py (read the text) -> label_matcher.py (decide or refuse)

Usage as a script:
    python local_pill_lookup.py path\\to\\photo.jpg
"""
import json
import os
import sqlite3
import sys

from db_manager import DB_PATH
from label_matcher import LabelMatcher, MatchResult, load_matcher
from services.ocr import UnreadableImage, read_label

_matcher = None


def get_matcher() -> LabelMatcher:
    """Built once: preparing the 1,000+ medicines takes longer than one lookup."""
    global _matcher
    if _matcher is None:
        conn = sqlite3.connect(DB_PATH)
        try:
            _matcher = load_matcher(conn)
        finally:
            conn.close()
    return _matcher


def match_photo(image_path: str) -> MatchResult:
    return get_matcher().match(read_label(image_path))


def fetch_full_medicine_record(conn, medicine_id):
    cur = conn.cursor()
    cur.execute("SELECT * FROM medicines WHERE medicine_id = ?", (medicine_id,))
    row = cur.fetchone()
    if not row:
        return None
    record = dict(zip([d[0] for d in cur.description], row))

    lists = {
        "uses": ("medicine_uses", "use_text"),
        "symptoms": ("medicine_symptoms", "symptom_text"),
        "side_effects": ("medicine_side_effects", "side_effect_text"),
        "precautions": ("medicine_precautions", "precaution_text"),
        "alternatives": ("medicine_alternatives", "alternative_text"),
        "sources": ("medicine_sources", "source_url"),
    }
    for key, (table, column) in lists.items():
        cur.execute(f"SELECT {column} FROM {table} WHERE medicine_id = ?", (medicine_id,))
        record[key] = [r[0] for r in cur.fetchall()]

    cur.execute("SELECT * FROM medicine_dosage WHERE medicine_id = ?", (medicine_id,))
    columns = [d[0] for d in cur.description]
    dosage = cur.fetchone()
    record["dosage"] = dict(zip(columns, dosage)) if dosage else {}
    return record


def identify_medicine(image_path):
    """
    Result used by /identify and /api/pill-lookup. `identified_product` is
    filled only for a full match; otherwise the possibilities are listed in
    `alternatives` without any dosage, for the person to check on the pack.
    """
    response = {
        "status": "error",
        "identified_product": None,
        "alternatives": [],
        "meta": {"confidence_level": "LOW", "confidence_score": 0.0},
        "error": None,
    }
    if not os.path.exists(image_path):
        response["error"] = "Image not found."
        return response
    try:
        result = match_photo(image_path)
    except UnreadableImage:
        response["error"] = "This file could not be opened as an image."
        return response

    if result.candidates:
        response["meta"]["confidence_score"] = result.candidates[0].score
    if result.status == "match":
        conn = sqlite3.connect(DB_PATH)
        try:
            response["identified_product"] = fetch_full_medicine_record(conn, result.candidates[0].medicine_id)
        finally:
            conn.close()
        response["status"] = "success"
        response["meta"]["confidence_level"] = "HIGH"
        return response

    response["status"] = "low_confidence"
    response["error"] = result.reason
    response["alternatives"] = [
        {"medicine_id": c.medicine_id, "product_name": c.product_name, "score": c.score}
        for c in result.candidates
    ]
    return response


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python local_pill_lookup.py path\\to\\image.jpg")
        sys.exit(1)
    print(json.dumps(identify_medicine(sys.argv[1]), indent=2))
