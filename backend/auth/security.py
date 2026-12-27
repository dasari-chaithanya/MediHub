"""
Security utilities for AYUVA User Authentication.
Uses Argon2id for password hashing and secrets module for session tokens.
"""

import re
import secrets
from typing import Tuple
import argon2

# Initialize Argon2id password hasher
_ph = argon2.PasswordHasher()

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def hash_password(password: str) -> str:
    """Hash plaintext password using Argon2id."""
    return _ph.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify plaintext password against an Argon2id hash."""
    try:
        return _ph.verify(password_hash, password)
    except Exception:
        return False


def generate_session_id() -> str:
    """Generate a 256-bit cryptographically secure session token."""
    return secrets.token_hex(32)


def generate_user_id() -> str:
    """Generate a unique user identifier."""
    return f"usr_{secrets.token_hex(8)}"


def normalize_email(email: str) -> str:
    """Normalize email address by trimming whitespace and converting to lowercase."""
    return (email or "").strip().lower()


def is_valid_email(email: str) -> bool:
    """Check whether email matches valid RFC email format."""
    normalized = normalize_email(email)
    if not normalized or len(normalized) > 255:
        return False
    return bool(EMAIL_REGEX.match(normalized))


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """
    Validate password requirements:
      - Minimum 6 characters
      - Maximum 128 characters
    """
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if len(password) > 128:
        return False, "Password cannot exceed 128 characters."
    return True, ""
