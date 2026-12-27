"""Each person's questions and answers, stored encrypted in ayuva.db with the Health Locker key."""
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

from cryptography.exceptions import InvalidTag

from db_manager import get_conn
from assistant.safety import CANT_ANSWER_NOW
from health_locker.encryption import decrypt, encrypt

logger = logging.getLogger("ayuva")
KEPT = 50


def init_assistant_db() -> None:
    conn = get_conn()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS assistant_messages (
                message_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                asked_at TEXT NOT NULL,
                body BLOB NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_assistant_user ON assistant_messages(user_id);
            """
        )
        conn.commit()
    finally:
        conn.close()


def _owner(user_id: str) -> str:
    return f"assistant:{user_id}"


def save(user_id: str, question: str, reply: Dict[str, Any]) -> Dict[str, Any]:
    """Store one question with its answer. Only the newest KEPT are kept."""
    asked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    body = encrypt(json.dumps({"question": question, **reply}).encode(), _owner(user_id))
    conn = get_conn()
    try:
        message_id = conn.execute(
            "INSERT INTO assistant_messages (user_id, asked_at, body) VALUES (?, ?, ?)", (user_id, asked_at, body)
        ).lastrowid
        conn.execute(
            "DELETE FROM assistant_messages WHERE user_id = ? AND message_id NOT IN "
            "(SELECT message_id FROM assistant_messages WHERE user_id = ? ORDER BY message_id DESC LIMIT ?)",
            (user_id, user_id, KEPT),
        )
        conn.commit()
    finally:
        conn.close()
    return {"message_id": message_id, "asked_at": asked_at, "question": question, **reply}


def load(user_id: str) -> List[Dict[str, Any]]:
    """Oldest first."""
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT message_id, asked_at, body FROM assistant_messages WHERE user_id = ? ORDER BY message_id", (user_id,)
        ).fetchall()
    finally:
        conn.close()
    messages = []
    for message_id, asked_at, body in rows:
        try:
            message = {"message_id": message_id, "asked_at": asked_at, **json.loads(decrypt(body, _owner(user_id)))}
        except InvalidTag:  # the key was lost or replaced
            logger.error("An assistant message can't be opened with the current key")
            continue
        # Older replies could show raw guideline text and setup hints when Ollama was closed
        if message.get("kind") == "passages" or "Ollama" in (message.get("message") or ""):
            message.update(message=CANT_ANSWER_NOW)
            if message["kind"] == "passages":
                message.update(kind="refused", sources=[])
        messages.append(message)
    return messages


def clear(user_id: str) -> None:
    conn = get_conn()
    try:
        conn.execute("DELETE FROM assistant_messages WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()
