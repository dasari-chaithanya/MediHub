"""
Hospitals, clinics, pharmacies and labs near a point, from a list of all of India kept on this
computer. Nobody's location is sent anywhere.

The list comes from Overture Maps (see build_data.py), which gathers it from Meta, Microsoft and
Foursquare. Nobody has checked each place, so the app never calls one "verified" or "open now".
"""
import math
import os
import re
import sqlite3
from typing import Any, Dict, List

import packed_lists

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
# Its own file, because it can be made again at any time and ayuva.db, which holds people's data, can't
DATABASE = os.path.join(DATA_DIR, "care.db")

KINDS = ["hospital", "clinic", "pharmacy", "lab", "dentist", "ayush", "blood_bank"]
RADII_KM = [2, 5, 10, 25, 50, 100]
ENOUGH = 10  # places; with fewer, the next wider circle is searched
MAX_RESULTS = 30


def _release() -> str:
    return packed_lists.read_release(DATA_DIR)


def _rows(name: str):
    return packed_lists.rows(os.path.join(DATA_DIR, name))


def _fill(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE places (
            place_id INTEGER PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL, government INTEGER NOT NULL,
            lat REAL NOT NULL, lon REAL NOT NULL, address TEXT NOT NULL, pin TEXT NOT NULL, phone TEXT NOT NULL
        );
        CREATE TABLE areas (
            name TEXT NOT NULL COLLATE NOCASE, inside TEXT NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL,
            size INTEGER NOT NULL, population INTEGER NOT NULL
        );
        """
    )
    conn.executemany(
        "INSERT INTO places (name, kind, government, lat, lon, address, pin, phone) "
        "VALUES (:name, :kind, :government, :lat, :lon, :address, :pin, :phone)", _rows("places.csv.gz"))
    conn.executemany("INSERT INTO areas VALUES (:name, :inside, :lat, :lon, :size, :population)", _rows("areas.csv.gz"))
    conn.executescript(
        """
        CREATE INDEX places_position ON places(kind, lat, lon);
        CREATE INDEX places_pin ON places(pin);
        CREATE INDEX areas_name ON areas(name);
        """
    )


def prepare() -> None:
    """Make care.db the first time, and again after an update. Takes some seconds."""
    packed_lists.prepare(DATABASE, _release(), _fill)


def _connect() -> sqlite3.Connection:
    if not os.path.exists(DATABASE):
        prepare()
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    a, b = math.radians(lat1), math.radians(lat2)
    h = math.sin((b - a) / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(min(1, h)))


def nearby(lat: float, lon: float, kind: str, government: bool = False) -> Dict[str, Any]:
    """The closest places of one kind. Searches wider until there are enough."""
    conn = _connect()
    try:
        for radius in RADII_KM:
            up = radius / 111
            across = up / max(0.1, math.cos(math.radians(lat)))
            rows = conn.execute(
                "SELECT * FROM places WHERE kind = ? AND lat BETWEEN ? AND ? AND lon BETWEEN ? AND ? AND government >= ?",
                (kind, lat - up, lat + up, lon - across, lon + across, int(government)),
            ).fetchall()
            found = [{**dict(r), "government": bool(r["government"]),
                      "distance_km": round(distance_km(lat, lon, r["lat"], r["lon"]), 1)} for r in rows]
            found = sorted((p for p in found if p["distance_km"] <= radius), key=lambda p: (p["distance_km"], p["name"]))
            if len(found) >= ENOUGH:
                break
        return {"places": found[:MAX_RESULTS], "radius_km": radius, "release": _release()}
    finally:
        conn.close()


def _areas_called(conn: sqlite3.Connection, name: str, inside: List[str], limit: int) -> List[sqlite3.Row]:
    if len(name) < 2:
        return []
    rows = conn.execute("SELECT * FROM areas WHERE name >= ? AND name < ?", (name, name + "\uffff")).fetchall()
    rows = [r for r in rows if all(part.lower() in r["inside"].lower() for part in inside)]
    rows.sort(key=lambda r: (r["name"].lower() != name.lower(), -r["size"], -r["population"], r["inside"]))
    rows = rows[:60]

    def care_around(r: sqlite3.Row) -> int:
        """Many villages share a name and have no population listed. More people live where there is more care."""
        return sum(conn.execute(
            "SELECT count(*) FROM places WHERE kind = ? AND lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?",
            (kind, r["lat"] - 0.05, r["lat"] + 0.05, r["lon"] - 0.05, r["lon"] + 0.05),
        ).fetchone()[0] for kind in ("hospital", "clinic", "pharmacy"))

    rows.sort(key=lambda r: (r["name"].lower() != name.lower(), r["size"] < 4, -r["population"], -care_around(r), r["inside"]))
    return rows[:limit]


def find_areas(text: str, limit: int = 8) -> List[Dict[str, Any]]:
    """Places that match "Gachibowli", "Kandi, Sangareddy" or "Kandi Sangareddy", or a PIN code."""
    text = text.strip()
    conn = _connect()
    try:
        if re.fullmatch(r"\d{3} ?\d{3}", text):
            pin = text.replace(" ", "")
            # The middle place of all those listed with this PIN code, so one wrong listing doesn't matter
            spots = conn.execute("SELECT lat, lon FROM places WHERE pin = ?", (pin,)).fetchall()
            if not spots:
                return []
            middle = len(spots) // 2
            return [{"name": f"PIN {pin}", "inside": "", "lat": sorted(s["lat"] for s in spots)[middle],
                     "lon": sorted(s["lon"] for s in spots)[middle]}]
        name, *inside = [part.strip() for part in text.split(",")]
        rows = _areas_called(conn, name, inside, limit)
        words = name.split()
        for end in range(len(words) - 1, 0, -1):  # no comma: "Kandi Sangareddy"
            if rows:
                break
            rows = _areas_called(conn, " ".join(words[:end]), [" ".join(words[end:]), *inside], limit)
        return [{key: r[key] for key in ("name", "inside", "lat", "lon")} for r in rows]
    finally:
        conn.close()
