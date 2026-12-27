"""The medicines a person has at home. Stored encrypted in ayuva.db with the Health Locker key."""
import json
import uuid
from typing import Any, Dict, List, Optional

from db_manager import get_conn
from health_locker.encryption import decrypt, encrypt

MOST = 60


class CabinetFull(Exception):
    pass


def init_cabinet_db() -> None:
    conn = get_conn()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cabinet_items (
                item_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                body BLOB NOT NULL
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS cabinet_by_user ON cabinet_items (user_id)")
        conn.commit()
    finally:
        conn.close()


def _owner(user_id: str, item_id: str) -> str:
    return f"cabinet:{user_id}:{item_id}"


def medicine_name(medicine_id: str) -> Optional[str]:
    conn = get_conn()
    try:
        row = conn.execute("SELECT product_name FROM medicines WHERE medicine_id = ?", (medicine_id,)).fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def list_items(user_id: str) -> List[Dict[str, Any]]:
    """In name order, with what MediDex knows about each medicine."""
    conn = get_conn()
    try:
        items = [
            {"item_id": item_id, **json.loads(decrypt(body, _owner(user_id, item_id)))}
            for item_id, body in conn.execute("SELECT item_id, body FROM cabinet_items WHERE user_id = ?", (user_id,))
        ]
        for item in items:
            known = conn.execute("SELECT dosage_form, generic_composition FROM medicines WHERE medicine_id = ?",
                                 (item["medicine_id"],)).fetchone()
            item["dosage_form"], item["generic_composition"] = (known[0] or "", known[1]) if known else ("", "")
    finally:
        conn.close()
    return sorted(items, key=lambda item: item["name"].lower())


def save(user_id: str, body: Dict[str, Any], item_id: Optional[str] = None) -> bool:
    """Adds an item, or replaces the one with this id. False if there is no such item."""
    conn = get_conn()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if item_id is None:
            if conn.execute("SELECT COUNT(*) FROM cabinet_items WHERE user_id = ?", (user_id,)).fetchone()[0] >= MOST:
                raise CabinetFull
            item_id = str(uuid.uuid4())
            conn.execute("INSERT INTO cabinet_items VALUES (?, ?, ?)", (item_id, user_id, _sealed(user_id, item_id, body)))
            found = True
        else:
            found = conn.execute("UPDATE cabinet_items SET body = ? WHERE item_id = ? AND user_id = ?",
                                 (_sealed(user_id, item_id, body), item_id, user_id)).rowcount > 0
        conn.commit()
        return found
    finally:
        conn.close()


def _sealed(user_id: str, item_id: str, body: Dict[str, Any]) -> bytes:
    return encrypt(json.dumps(body).encode(), _owner(user_id, item_id))


def delete(user_id: str, item_id: Optional[str] = None) -> bool:
    """One item, or the whole cabinet without an id."""
    conn = get_conn()
    try:
        if item_id is None:
            count = conn.execute("DELETE FROM cabinet_items WHERE user_id = ?", (user_id,)).rowcount
        else:
            count = conn.execute("DELETE FROM cabinet_items WHERE user_id = ? AND item_id = ?", (user_id, item_id)).rowcount
        conn.commit()
        return count > 0
    finally:
        conn.close()
