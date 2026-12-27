"""
AYUVA DB manager.

Usage:
    python db_manager.py seed <path_to_json>   # builds schema + loads medicines
    python db_manager.py verify                # prints full DB contents for manual check

DB engine: SQLite (ayuva.db in the same folder as this script).
To move to PostgreSQL later: swap sqlite3.connect(DB_PATH) for a psycopg2/SQLAlchemy
connection and run the same schema.sql (minor AUTOINCREMENT -> SERIAL edits needed).
"""
import json
import shutil
import sqlite3
import sys
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.getenv("AYUVA_DB_PATH") or os.path.join(BASE_DIR, "ayuva.db")
STARTER_PATH = os.path.join(BASE_DIR, "starter.db")  # only the medicines, without any account
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")


def prepare_db():
    """The first start makes ayuva.db from starter.db. Accounts and health data are only ever in ayuva.db."""
    if not os.path.exists(DB_PATH) and os.path.exists(STARTER_PATH):
        part = f"{DB_PATH}.{os.getpid()}.part"
        shutil.copyfile(STARTER_PATH, part)
        os.replace(part, DB_PATH)


prepare_db()


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def build_schema(conn):
    with open(SCHEMA_PATH, "r") as f:
        conn.executescript(f.read())
    conn.commit()


def seed_medicine(conn, med):
    cur = conn.cursor()

    dosage = med.get("dosage", {}) or {}

    cur.execute(
        """
        INSERT OR REPLACE INTO medicines
        (medicine_id, brand_name, product_name, generic_composition, manufacturer,
         strength, dosage_form, price, pack_size, discontinued_status, disclaimer, verification_note)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            med["medicine_id"],
            med.get("brand_name"),
            med.get("product_name"),
            med.get("generic_composition"),
            med.get("manufacturer"),
            med.get("strength"),
            med.get("dosage_form"),
            med.get("price"),
            med.get("pack_size"),
            med.get("discontinued_status"),
            med.get("disclaimer"),
            med.get("verification_note"),
        ),
    )

    cur.execute(
        """
        INSERT OR REPLACE INTO medicine_dosage
        (medicine_id, general_adult_dosage, frequency, maximum_daily_limit, notes)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            med["medicine_id"],
            dosage.get("general_adult_dosage"),
            dosage.get("frequency"),
            dosage.get("maximum_daily_limit"),
            dosage.get("notes"),
        ),
    )

    list_field_map = {
        "uses": ("medicine_uses", "use_text"),
        "symptoms": ("medicine_symptoms", "symptom_text"),
        "side_effects": ("medicine_side_effects", "side_effect_text"),
        "precautions": ("medicine_precautions", "precaution_text"),
        "aliases": ("medicine_aliases", "alias_text"),
        "ocr_variations": ("medicine_ocr_variations", "ocr_variation_text"),
        "brand_variations": ("medicine_brand_variations", "brand_variation_text"),
        "strength_variations": ("medicine_strength_variations", "strength_variation_text"),
        "alternatives": ("medicine_alternatives", "alternative_text"),
        "sources": ("medicine_sources", "source_url"),
    }

    for json_key, (table, column) in list_field_map.items():
        # clear existing rows for this medicine in this table (idempotent re-seed)
        cur.execute(f"DELETE FROM {table} WHERE medicine_id = ?", (med["medicine_id"],))
        for value in med.get(json_key, []) or []:
            cur.execute(
                f"INSERT INTO {table} (medicine_id, {column}) VALUES (?, ?)",
                (med["medicine_id"], value),
            )

    conn.commit()


def seed(json_path):
    with open(json_path, "r") as f:
        data = json.load(f)

    conn = get_conn()
    build_schema(conn)

    count = 0
    for med in data["medicines"]:
        seed_medicine(conn, med)
        count += 1

    conn.close()
    print(f"Seeded {count} medicines into {DB_PATH}")


def verify():
    if not os.path.exists(DB_PATH):
        print(f"NO DATABASE FOUND at {DB_PATH}")
        sys.exit(1)

    conn = get_conn()
    cur = conn.cursor()

    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [r[0] for r in cur.fetchall()]
    print("TABLES:", tables)
    print()

    cur.execute("SELECT medicine_id, brand_name, product_name, manufacturer FROM medicines ORDER BY medicine_id")
    rows = cur.fetchall()
    print(f"MEDICINES ({len(rows)} rows):")
    for row in rows:
        print(" ", row)
    print()

    for table in ["medicine_uses", "medicine_ocr_variations", "medicine_aliases",
                  "medicine_side_effects", "medicine_precautions", "medicine_sources"]:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        n = cur.fetchone()[0]
        print(f"{table}: {n} rows")

    print()
    cur.execute("SELECT * FROM medicine_dosage")
    print("DOSAGE TABLE:")
    for row in cur.fetchall():
        print(" ", row)

    conn.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python db_manager.py [seed <json_path> | verify]")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "seed":
        if len(sys.argv) < 3:
            print("Usage: python db_manager.py seed <path_to_json>")
            sys.exit(1)
        seed(sys.argv[2])
    elif cmd == "verify":
        verify()
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)