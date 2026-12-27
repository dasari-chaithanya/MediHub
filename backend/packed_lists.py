"""
Big read-only lists (hospitals, medicine clashes) come packed as .csv.gz and are unpacked into their
own SQLite file the first time. They stay out of ayuva.db, which holds people's data, because they
can be made again at any time.
"""
import csv
import gzip
import logging
import os
import sqlite3
import threading
from typing import Callable, Dict, Iterator

logger = logging.getLogger("ayuva")
_lock = threading.Lock()


def rows(path: str) -> Iterator[Dict[str, str]]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def read_release(folder: str) -> str:
    """Which version of the list this is. The database is made again when it changes."""
    with open(os.path.join(folder, "release.txt"), encoding="utf-8") as f:
        return f.read().strip()


def _is_ready(database: str, release: str) -> bool:
    if not os.path.exists(database):
        return False
    conn = sqlite3.connect(database)
    try:
        return conn.execute("SELECT release FROM about").fetchone() == (release,)
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def prepare(database: str, release: str, fill: Callable[[sqlite3.Connection], None]) -> None:
    with _lock:
        if _is_ready(database, release):
            return
        unfinished = f"{database}.new"
        if os.path.exists(unfinished):
            os.remove(unfinished)
        conn = sqlite3.connect(unfinished)
        try:
            fill(conn)
            conn.execute("CREATE TABLE about (release TEXT NOT NULL)")
            conn.execute("INSERT INTO about VALUES (?)", (release,))
            conn.commit()
        finally:
            conn.close()
        os.replace(unfinished, database)
        logger.info("%s is ready", os.path.basename(database))
