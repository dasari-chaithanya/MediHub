import os
import sqlite3
import uuid
import re
from datetime import datetime
from typing import List, Optional, Dict, Any

from db_manager import DB_PATH  # same database as the main project
from health_locker.encryption import decrypt, encrypt, is_encrypted

# Dedicated storage directory for health document files
STORAGE_DIR = os.getenv("AYUVA_FILES_DIR") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "health_documents"
)

ALLOWED_MIME_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png"
}

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

ALLOWED_DOCUMENT_TYPES = {
    "Prescription",
    "Lab Report",
    "Medical Report",
    "Scan / Imaging",
    "Vaccination Record",
    "Insurance",
    "Other"
}

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_health_locker_db():
    os.makedirs(STORAGE_DIR, exist_ok=True)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS health_documents (
            document_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            title TEXT NOT NULL,
            document_type TEXT NOT NULL,
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            mime_type TEXT NOT NULL,
            file_size INTEGER NOT NULL,
            uploaded_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
        );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_health_docs_user_id ON health_documents(user_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_health_docs_uploaded_at ON health_documents(uploaded_at);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_health_docs_type ON health_documents(document_type);")
    conn.commit()
    conn.close()

def read_document_file(document: Dict[str, Any]) -> bytes:
    """The original bytes of a stored document."""
    with open(document["file_path"], "rb") as f:
        data = f.read()
    return decrypt(data, document["document_id"]) if is_encrypted(data) else data


def encrypt_existing_files() -> int:
    """Encrypt files saved before encryption was added. Safe to run again."""
    conn = get_db_connection()
    rows = conn.execute("SELECT document_id, file_path FROM health_documents").fetchall()
    conn.close()
    changed = 0
    for row in rows:
        path = row["file_path"]
        if not os.path.exists(path):
            continue
        with open(path, "rb") as f:
            data = f.read()
        if is_encrypted(data):
            continue
        # Write a second file, then swap, so a crash can't leave a half-written document
        with open(path + ".tmp", "wb") as f:
            f.write(encrypt(data, row["document_id"]))
        os.replace(path + ".tmp", path)
        changed += 1
    return changed


def sanitize_filename(filename: str) -> str:
    cleaned = re.sub(r'[^a-zA-Z0-9_.-]', '_', filename)
    return cleaned[:100]

def save_document(
    user_id: str,
    title: str,
    document_type: str,
    filename: str,
    mime_type: str,
    file_bytes: bytes
) -> Dict[str, Any]:
    title = title.strip() if title else ""
    if not title:
        raise ValueError("Give the record a name.")
    if len(title) > 200:
        raise ValueError("The name can have 200 characters at most.")

    document_type = document_type.strip() if document_type else ""
    if not document_type or document_type not in ALLOWED_DOCUMENT_TYPES:
        raise ValueError("Choose one of the kinds of record in the list.")

    if not file_bytes or len(file_bytes) == 0:
        raise ValueError("This file is empty.")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError("This file is too large. The limit is 10 MB.")

    ext = os.path.splitext(filename)[1].lower() if filename else ""
    if ext not in ALLOWED_EXTENSIONS or mime_type.lower() not in ALLOWED_MIME_TYPES:
        raise ValueError("This kind of file can't be kept here. Choose a PDF, JPG or PNG.")

    os.makedirs(STORAGE_DIR, exist_ok=True)
    doc_id = f"DOC-{uuid.uuid4().hex[:12].upper()}"
    sanitized_original = sanitize_filename(filename or "document")
    # The original name can say what the file is about, so it isn't used on disk
    stored_filename = f"{doc_id}.enc"
    stored_filepath = os.path.join(STORAGE_DIR, stored_filename)

    with open(stored_filepath, "wb") as f:
        f.write(encrypt(file_bytes, doc_id))

    now = datetime.utcnow().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO health_documents (
            document_id, user_id, title, document_type, file_name,
            file_path, mime_type, file_size, uploaded_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            doc_id, user_id, title, document_type, sanitized_original,
            stored_filepath, mime_type.lower(), len(file_bytes), now, now
        )
    )
    conn.commit()
    conn.close()

    return {
        "document_id": doc_id,
        "user_id": user_id,
        "title": title,
        "document_type": document_type,
        "file_name": sanitized_original,
        "mime_type": mime_type.lower(),
        "file_size": len(file_bytes),
        "uploaded_at": now,
        "updated_at": now
    }

def get_user_documents(user_id: str, document_type: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if document_type and document_type.strip():
        cursor.execute(
            """
            SELECT document_id, user_id, title, document_type, file_name,
                   mime_type, file_size, uploaded_at, updated_at
            FROM health_documents
            WHERE user_id = ? AND document_type = ?
            ORDER BY uploaded_at DESC
            """,
            (user_id, document_type.strip())
        )
    else:
        cursor.execute(
            """
            SELECT document_id, user_id, title, document_type, file_name,
                   mime_type, file_size, uploaded_at, updated_at
            FROM health_documents
            WHERE user_id = ?
            ORDER BY uploaded_at DESC
            """,
            (user_id,)
        )
        
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_document_by_id(user_id: str, document_id: str) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT document_id, user_id, title, document_type, file_name, file_path,
               mime_type, file_size, uploaded_at, updated_at
        FROM health_documents
        WHERE document_id = ? AND user_id = ?
        """,
        (document_id, user_id)
    )
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return dict(row)

def update_document(
    user_id: str,
    document_id: str,
    title: Optional[str] = None,
    document_type: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    existing = get_document_by_id(user_id, document_id)
    if not existing:
        return None

    new_title = existing["title"]
    if title is not None:
        title_str = title.strip()
        if not title_str:
            raise ValueError("Give the record a name.")
        if len(title_str) > 200:
            raise ValueError("The name can have 200 characters at most.")
        new_title = title_str

    new_doc_type = existing["document_type"]
    if document_type is not None:
        type_str = document_type.strip()
        if not type_str or type_str not in ALLOWED_DOCUMENT_TYPES:
            raise ValueError("Choose one of the kinds of record in the list.")
        new_doc_type = type_str

    now = datetime.utcnow().isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE health_documents
        SET title = ?, document_type = ?, updated_at = ?
        WHERE document_id = ? AND user_id = ?
        """,
        (new_title, new_doc_type, now, document_id, user_id)
    )
    conn.commit()
    conn.close()

    return {
        "document_id": document_id,
        "user_id": user_id,
        "title": new_title,
        "document_type": new_doc_type,
        "file_name": existing["file_name"],
        "mime_type": existing["mime_type"],
        "file_size": existing["file_size"],
        "uploaded_at": existing["uploaded_at"],
        "updated_at": now
    }

def delete_document(user_id: str, document_id: str) -> bool:
    doc = get_document_by_id(user_id, document_id)
    if not doc:
        return False

    file_path = doc.get("file_path")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM health_documents WHERE document_id = ? AND user_id = ?",
        (document_id, user_id)
    )
    affected = cursor.rowcount
    conn.commit()
    conn.close()

    if affected > 0 and file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError:
            pass

    return affected > 0
