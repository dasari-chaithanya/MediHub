"""
Merge medicines that are in ayuva.db twice under two ids.

    python tools\fix_duplicate_medicines.py

35 products were listed twice. For 33 of them the two entries are the same product, so the
first is kept. Its search names and aliases gain the second one's, and the removed id is remembered in
medicine_merges, so old links still open the right medicine.

Where the two entries disagreed, the kept one was compared with the public Indian-Medicine-Dataset:
Nexito Forte (clonazepam 0.5 mg, not 0.25 mg), Qutan 25, Seroquin 50 and Calutide 50 (manufacturer).

Two are left as they are, because the entries disagree and nothing here can settle which is
right: Autrin Capsule and Alkarate Liquid. Check them against a real pack.

Safe to run again, for example after seeding the database from seed_data.
"""
import re

import use_backend  # noqa: F401  (must come first)

from db_manager import get_conn

UNRESOLVED = {"Autrin Capsule", "Alkarate Liquid"}
# The strength on the pack is elemental iron, which only the second entry said
BETTER_COMPOSITION = {"Orofer XT Tablet": "Ferrous Ascorbate (eq. to elemental Iron 100mg) + Folic Acid 1.5mg"}
SEARCH_TABLES = {
    "medicine_aliases": None,
    "medicine_ocr_variations": "ocr_variation_text",
    "medicine_brand_variations": "brand_variation_text",
    "medicine_strength_variations": "strength_variation_text",
}


def plain(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def main() -> None:
    conn = get_conn()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS medicine_merges "
        "(old_id TEXT PRIMARY KEY, medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id))"
    )
    tables = [t for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
    children = [
        t for t in tables
        if t not in ("medicines", "medicine_merges")
        and any(col[1] == "medicine_id" for col in conn.execute(f"PRAGMA table_info({t})"))
    ]
    first, merged = {}, 0
    for medicine_id, name in conn.execute("SELECT medicine_id, product_name FROM medicines ORDER BY medicine_id").fetchall():
        kept = first.setdefault(plain(name), medicine_id)
        if kept == medicine_id or name in UNRESOLVED:
            continue
        for table, column in SEARCH_TABLES.items():
            if table not in children:
                continue
            column = column or [c[1] for c in conn.execute(f"PRAGMA table_info({table})") if c[1] not in ("id", "medicine_id")][0]
            conn.execute(
                f"INSERT INTO {table} (medicine_id, {column}) SELECT ?, {column} FROM {table} WHERE medicine_id = ? "
                f"AND {column} NOT IN (SELECT {column} FROM {table} WHERE medicine_id = ?)",
                (kept, medicine_id, kept),
            )
        for table in children:
            conn.execute(f"DELETE FROM {table} WHERE medicine_id = ?", (medicine_id,))
        conn.execute("UPDATE medicine_merges SET medicine_id = ? WHERE medicine_id = ?", (kept, medicine_id))
        conn.execute("DELETE FROM medicines WHERE medicine_id = ?", (medicine_id,))
        conn.execute("INSERT OR REPLACE INTO medicine_merges VALUES (?, ?)", (medicine_id, kept))
        merged += 1
    for name, composition in BETTER_COMPOSITION.items():
        conn.execute("UPDATE medicines SET generic_composition = ? WHERE product_name = ?", (composition, name))
    conn.commit()
    left = conn.execute("SELECT COUNT(*) FROM medicines").fetchone()[0]
    broken = conn.execute("PRAGMA foreign_key_check").fetchall()
    conn.close()
    print(f"Merged {merged} duplicates. {left} medicines left. Broken links: {len(broken)}.")


if __name__ == "__main__":
    main()
