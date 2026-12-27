"""Each person's health profile, stored encrypted in ayuva.db with the Health Locker key."""
import json
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from db_manager import get_conn
from health_locker.encryption import decrypt, encrypt

# Conditions that change which medicines or doses are safe. The names are shown to the person.
CONDITIONS = {
    "pregnant": "Pregnant",
    "breastfeeding": "Breastfeeding",
    "liver": "Liver disease",
    "kidney": "Kidney disease",
    "heart": "Heart disease",
    "stomach_ulcer": "Stomach ulcer or bleeding",
    "asthma": "Asthma",
    "blood_thinner": "Takes a blood thinner",
    "diabetes": "Diabetes",
    "high_blood_pressure": "High blood pressure",
    "epilepsy": "Epilepsy",
}
# The ones in the "Is any of this true for you?" list of "Can I take it now?"
_DOSE_RISKS = ["pregnant", "breastfeeding", "liver", "kidney", "heart", "stomach_ulcer", "asthma", "blood_thinner"]


def init_health_profile_db() -> None:
    conn = get_conn()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS health_profiles (
                user_id TEXT PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
                updated_at TEXT NOT NULL,
                body BLOB NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def _owner(user_id: str) -> str:
    return f"health_profile:{user_id}"


def save(user_id: str, profile: Dict[str, Any]) -> None:
    updated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn = get_conn()
    try:
        conn.execute("INSERT OR REPLACE INTO health_profiles VALUES (?, ?, ?)",
                     (user_id, updated_at, encrypt(json.dumps(profile).encode(), _owner(user_id))))
        conn.commit()
    finally:
        conn.close()


def load(user_id: str) -> Optional[Dict[str, Any]]:
    """None when nothing is saved. Raises InvalidTag when the key was lost or replaced."""
    conn = get_conn()
    try:
        row = conn.execute("SELECT updated_at, body FROM health_profiles WHERE user_id = ?", (user_id,)).fetchone()
    finally:
        conn.close()
    return {**json.loads(decrypt(row[1], _owner(user_id))), "updated_at": row[0]} if row else None


def delete(user_id: str) -> None:
    conn = get_conn()
    try:
        conn.execute("DELETE FROM health_profiles WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()


def age_on(day: date, date_of_birth: str) -> int:
    born = date.fromisoformat(date_of_birth)
    return day.year - born.year - ((day.month, day.day) < (born.month, born.day))


def dose_risks(profile: Optional[Dict[str, Any]]) -> List[str]:
    """What in the profile makes the adult dose limits on a label unsafe to rely on."""
    if not profile:
        return []
    risks = []
    if profile["date_of_birth"] and age_on(date.today(), profile["date_of_birth"]) < 18:
        risks.append("Under 18")
    if profile["weight_kg"] and profile["weight_kg"] < 50:
        risks.append("Weighs less than 50 kg")
    return risks + [CONDITIONS[c] for c in _DOSE_RISKS if c in profile["conditions"]]
