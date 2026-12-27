"""
Authentication & User Management Database Service for AYUVA.
Manages users and user_sessions tables in ayuva.db without touching medicines data.
"""

import hashlib
import os
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

from db_manager import get_conn
from auth.security import (
    hash_password,
    verify_password,
    generate_session_id,
    generate_user_id,
    normalize_email,
    is_valid_email,
    validate_password_strength,
)


def _stored(session_id: str) -> str:
    """Sessions are stored hashed, so a copy of the database can't be used to sign in as someone."""
    return hashlib.sha256(session_id.encode()).hexdigest()


def hash_old_sessions() -> None:
    """Hash the sessions saved before hashing was added. PRAGMA user_version remembers that it's done."""
    conn = get_conn()
    try:
        if conn.execute("PRAGMA user_version").fetchone()[0] >= 1:
            return
        for (session_id,) in conn.execute("SELECT session_id FROM user_sessions").fetchall():
            conn.execute("UPDATE user_sessions SET session_id = ? WHERE session_id = ?", (_stored(session_id), session_id))
        conn.execute("PRAGMA user_version = 1")
        conn.commit()
    finally:
        conn.close()


def init_auth_db() -> None:
    """
    Initialize users and user_sessions tables in ayuva.db if they do not exist.
    Will NEVER drop, delete, or alter the medicines table.
    """
    conn = get_conn()
    cur = conn.cursor()
    try:
        # Create users table
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(lower(email))")

        # Create user_sessions table
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS user_sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )
            """
        )
        cur.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions(user_id)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON user_sessions(expires_at)")

        # Failed sign-ins, for the limit in rate_limit.py
        cur.execute("CREATE TABLE IF NOT EXISTS login_failures (key TEXT NOT NULL, failed_at REAL NOT NULL)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_login_failures ON login_failures(key, failed_at)")

        conn.commit()
    finally:
        conn.close()


def create_user(name: str, email: str, password: str) -> Dict[str, Any]:
    """
    Register a new user in the database.
    Email is normalized before checking uniqueness.
    Password is hashed using Argon2id.
    """
    init_auth_db()

    clean_name = (name or "").strip()
    if not clean_name or len(clean_name) > 100:
        raise ValueError("Name must be between 1 and 100 characters.")

    normalized_email = normalize_email(email)
    if not is_valid_email(normalized_email):
        raise ValueError("Please enter a valid email address.")

    valid_pass, pass_err = validate_password_strength(password)
    if not valid_pass:
        raise ValueError(pass_err)

    conn = get_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    try:
        # Check duplicate email (case-insensitive)
        cur.execute("SELECT user_id FROM users WHERE lower(email) = lower(?)", (normalized_email,))
        if cur.fetchone():
            raise ValueError("An account with this email address already exists.")

        user_id = generate_user_id()
        pw_hash = hash_password(password)
        now_iso = datetime.utcnow().isoformat() + "Z"

        cur.execute(
            """
            INSERT INTO users (user_id, name, email, password_hash, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, 1, ?, ?)
            """,
            (user_id, clean_name, normalized_email, pw_hash, now_iso, now_iso),
        )
        conn.commit()

        return {
            "user_id": user_id,
            "name": clean_name,
            "email": normalized_email,
            "created_at": now_iso,
        }
    finally:
        conn.close()


def authenticate_user(email: str, password: str) -> Optional[Dict[str, Any]]:
    """
    Authenticate user with email and password.
    Returns user dict on success, None on failure (generic security response).
    """
    init_auth_db()
    normalized_email = normalize_email(email)
    if not normalized_email or not password:
        return None

    conn = get_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT user_id, name, email, password_hash, is_active, created_at
            FROM users
            WHERE lower(email) = lower(?)
            """,
            (normalized_email,),
        )
        user = cur.fetchone()

        if not user or not user["is_active"]:
            # Take as long as a real check, so timing doesn't show which emails have accounts
            verify_password(password, _UNUSED_HASH)
            return None

        if not verify_password(password, user["password_hash"]):
            return None

        return {
            "user_id": user["user_id"],
            "name": user["name"],
            "email": user["email"],
            "created_at": user["created_at"],
        }
    finally:
        conn.close()


def create_session(user_id: str, lifetime_days: int = 7) -> str:
    """Create a new authenticated session in database and return session_id."""
    init_auth_db()
    session_id = generate_session_id()
    now = datetime.utcnow()
    created_at = now.isoformat() + "Z"
    expires_at = (now + timedelta(days=lifetime_days)).isoformat() + "Z"

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO user_sessions (session_id, user_id, created_at, expires_at)
            VALUES (?, ?, ?, ?)
            """,
            (_stored(session_id), user_id, created_at, expires_at),
        )
        conn.commit()
        return session_id
    finally:
        conn.close()


def get_user_by_session(session_id: str) -> Optional[Dict[str, Any]]:
    """
    Validate session_id and return current active user.
    Returns None if session is invalid, expired, or user is inactive.
    """
    if not session_id or not isinstance(session_id, str):
        return None

    init_auth_db()
    now_iso = datetime.utcnow().isoformat() + "Z"

    conn = get_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT u.user_id, u.name, u.email, u.created_at, s.expires_at
            FROM user_sessions s
            JOIN users u ON s.user_id = u.user_id
            WHERE s.session_id = ? AND s.expires_at > ? AND u.is_active = 1
            """,
            (_stored(session_id), now_iso),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "user_id": row["user_id"],
            "name": row["name"],
            "email": row["email"],
            "created_at": row["created_at"],
        }
    finally:
        conn.close()


def invalidate_session(session_id: str) -> bool:
    """Delete a session from user_sessions table."""
    if not session_id:
        return False

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM user_sessions WHERE session_id = ?", (_stored(session_id),))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def invalidate_user_sessions(user_id: str, except_session_id: Optional[str] = None) -> None:
    """Invalidate all sessions for a user (e.g., after password change)."""
    conn = get_conn()
    cur = conn.cursor()
    try:
        if except_session_id:
            cur.execute("DELETE FROM user_sessions WHERE user_id = ? AND session_id != ?", (user_id, _stored(except_session_id)))
        else:
            cur.execute("DELETE FROM user_sessions WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()


def update_user_profile(user_id: str, name: Optional[str] = None, email: Optional[str] = None) -> Dict[str, Any]:
    """Update name and/or email for an authenticated user."""
    conn = get_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    try:
        cur.execute("SELECT user_id, name, email, created_at FROM users WHERE user_id = ? AND is_active = 1", (user_id,))
        user = cur.fetchone()
        if not user:
            raise ValueError("User not found.")

        updated_name = user["name"]
        updated_email = user["email"]

        if name is not None:
            clean_name = name.strip()
            if not clean_name or len(clean_name) > 100:
                raise ValueError("Name must be between 1 and 100 characters.")
            updated_name = clean_name

        if email is not None:
            norm_email = normalize_email(email)
            if not is_valid_email(norm_email):
                raise ValueError("Please enter a valid email address.")

            # Check duplicate email if changed
            if norm_email != lower_str(user["email"]):
                cur.execute("SELECT user_id FROM users WHERE lower(email) = lower(?) AND user_id != ?", (norm_email, user_id))
                if cur.fetchone():
                    raise ValueError("An account with this email address already exists.")
                updated_email = norm_email

        now_iso = datetime.utcnow().isoformat() + "Z"
        cur.execute(
            "UPDATE users SET name = ?, email = ?, updated_at = ? WHERE user_id = ?",
            (updated_name, updated_email, now_iso, user_id),
        )
        conn.commit()

        return {
            "user_id": user_id,
            "name": updated_name,
            "email": updated_email,
            "created_at": user["created_at"],
        }
    finally:
        conn.close()


def change_user_password(user_id: str, current_password: str, new_password: str) -> None:
    """Verify current password and update to new Argon2id hashed password."""
    valid_pass, pass_err = validate_password_strength(new_password)
    if not valid_pass:
        raise ValueError(pass_err)

    if current_password == new_password:
        raise ValueError("The new password must be different from the current one.")

    conn = get_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    try:
        cur.execute("SELECT password_hash FROM users WHERE user_id = ? AND is_active = 1", (user_id,))
        user = cur.fetchone()
        if not user:
            raise ValueError("User not found.")

        if not verify_password(current_password, user["password_hash"]):
            raise ValueError("The current password is incorrect.")

        new_hash = hash_password(new_password)
        now_iso = datetime.utcnow().isoformat() + "Z"

        cur.execute(
            "UPDATE users SET password_hash = ?, updated_at = ? WHERE user_id = ?",
            (new_hash, now_iso, user_id),
        )
        conn.commit()

        # Invalidate all user sessions so re-authentication is required
        invalidate_user_sessions(user_id)
    finally:
        conn.close()


_UNUSED_HASH = hash_password("no account uses this")


def lower_str(s: str) -> str:
    return (s or "").lower()
