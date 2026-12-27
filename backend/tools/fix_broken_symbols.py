"""
Repairs symbols that were saved with the wrong text encoding, such as "â‰¥70 bpm" for "≥70 bpm"
and "25Â°C" for "25°C". Only the medicine tables are read. It copies the database first.

Usage:
    python tools\\fix_broken_symbols.py          shows what would change
    python tools\\fix_broken_symbols.py --write  makes the changes
"""
import re
import sqlite3
import sys
from datetime import datetime

import use_backend  # noqa: F401  (must come first)

from db_manager import DB_PATH


def repaired(text):
    def original(match):
        try:
            return match.group().encode("cp1252").decode("utf-8")
        except UnicodeError:
            return match.group()  # a real symbol
    return re.sub(r"[^\x00-\x7f]+", original, text)


def broken_values(conn):
    tables = [name for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name GLOB 'medicine*'")]
    for table in tables:
        for column in [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]:
            for row_id, value in conn.execute(f"SELECT rowid, {column} FROM {table}").fetchall():
                if isinstance(value, str) and repaired(value) != value:
                    yield table, column, row_id, value


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    conn = sqlite3.connect(DB_PATH)
    found = list(broken_values(conn))
    for table, column, _, value in found:
        print(f"{table}.{column}: {repaired(value)[:110]}")
    print(f"{len(found)} texts with broken symbols.")
    if "--write" in sys.argv and found:
        copy_path = f"{DB_PATH}.before_symbols_{datetime.now():%Y%m%d_%H%M%S}"
        with sqlite3.connect(copy_path) as copy:
            conn.backup(copy)
        for table, column, row_id, value in found:
            conn.execute(f"UPDATE {table} SET {column} = ? WHERE rowid = ?", (repaired(value), row_id))
        conn.commit()
        print(f"Repaired. The old database is in {copy_path}")
    conn.close()


if __name__ == "__main__":
    main()
