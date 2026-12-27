"""safety.db: which drugs clash, and which brand names are used for more than one drug."""
import os
import re
import sqlite3

import packed_lists
from label_matcher import FORM_WORDS

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DATABASE = os.path.join(DATA_DIR, "safety.db")

_TABLES = {
    "drugs": "drug_id TEXT PRIMARY KEY, name TEXT NOT NULL, same_as TEXT NOT NULL",
    "drug_names": "name TEXT PRIMARY KEY, drug_id TEXT NOT NULL",
    "reasons": "reason_id TEXT PRIMARY KEY, reason TEXT NOT NULL",
    # drug_a sorts before drug_b
    "clashes": "drug_a TEXT NOT NULL, drug_b TEXT NOT NULL, severity TEXT NOT NULL, reason_id TEXT NOT NULL, "
               "PRIMARY KEY (drug_a, drug_b)",
    "shared_names": "brand TEXT NOT NULL, ingredient TEXT NOT NULL, product TEXT NOT NULL, company TEXT NOT NULL",
}


def _fill(conn: sqlite3.Connection) -> None:
    for table, columns in _TABLES.items():
        conn.execute(f"CREATE TABLE {table} ({columns})")
        rows = (tuple(r.values()) for r in packed_lists.rows(os.path.join(DATA_DIR, f"{table}.csv.gz")))
        places = ", ".join("?" * len(conn.execute(f"SELECT * FROM {table}").description))
        conn.executemany(f"INSERT INTO {table} VALUES ({places})", rows)
    conn.execute("CREATE INDEX shared_names_brand ON shared_names(brand)")


def prepare() -> None:
    """Make safety.db the first time, and again after an update. Takes some seconds."""
    packed_lists.prepare(DATABASE, packed_lists.read_release(DATA_DIR), _fill)


def connect() -> sqlite3.Connection:
    prepare()  # returns at once when safety.db is up to date
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def brand_key(product: str) -> str:
    """ "Loratop 10mg Tablet" -> "loratop": the words before the first strength or form """
    words = []
    for word in re.split(r"[\s\-/]+", product.lower()):
        if word in FORM_WORDS or re.search(r"\d", word):
            break
        words.append(re.sub(r"[^a-z]", "", word))
    return " ".join(w for w in words if w)
