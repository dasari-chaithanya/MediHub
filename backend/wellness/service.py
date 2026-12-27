"""One check-in for each day: mood, sleep, water and breathing. Stored encrypted in ayuva.db with the Health Locker key."""
import json
from datetime import date, timedelta
from typing import Any, Dict, List

from db_manager import get_conn
from health_locker.encryption import decrypt, encrypt


def init_wellness_db() -> None:
    conn = get_conn()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS wellness_days (
                user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                day TEXT NOT NULL,
                body BLOB NOT NULL,
                PRIMARY KEY (user_id, day)
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def _owner(user_id: str, day: str) -> str:
    return f"wellness:{user_id}:{day}"


def update_day(user_id: str, day: date, changes: Dict[str, Any], breathed: int = 0) -> Dict[str, Any]:
    """Changes only the parts that are given, and adds the minutes of breathing to the ones already there."""
    key = day.isoformat()
    conn = get_conn()
    try:
        # Locks before reading, so two taps at once can't undo each other
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT body FROM wellness_days WHERE user_id = ? AND day = ?", (user_id, key)).fetchone()
        saved = json.loads(decrypt(row[0], _owner(user_id, key))) if row else {}
        saved = {**saved, **changes, "breathing_minutes": min(1440, saved.get("breathing_minutes", 0) + breathed)}
        conn.execute("INSERT OR REPLACE INTO wellness_days VALUES (?, ?, ?)",
                     (user_id, key, encrypt(json.dumps(saved).encode(), _owner(user_id, key))))
        conn.commit()
    finally:
        conn.close()
    return _as_day(key, saved)


def _as_day(day: str, saved: Dict[str, Any]) -> Dict[str, Any]:
    return {"date": day, "mood": saved.get("mood"), "sleep_hours": saved.get("sleep_hours"),
            "water_glasses": saved.get("water_glasses"), "breathing_minutes": saved.get("breathing_minutes", 0)}


def last_days(user_id: str, until: date, count: int) -> List[Dict[str, Any]]:
    """Every day, oldest first, with empty ones where nothing was saved."""
    first = until - timedelta(days=count - 1)
    conn = get_conn()
    try:
        rows = conn.execute("SELECT day, body FROM wellness_days WHERE user_id = ? AND day BETWEEN ? AND ?",
                            (user_id, first.isoformat(), until.isoformat())).fetchall()
    finally:
        conn.close()
    saved = {day: json.loads(decrypt(body, _owner(user_id, day))) for day, body in rows}
    days = [(first + timedelta(days=i)).isoformat() for i in range(count)]
    return [_as_day(day, saved.get(day, {})) for day in days]


def delete_all(user_id: str) -> None:
    conn = get_conn()
    try:
        conn.execute("DELETE FROM wellness_days WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()
