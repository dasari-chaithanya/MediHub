"""
Encrypts Health Locker files on disk with AES-256-GCM.

The key comes from the AYUVA_FILE_KEY environment variable (64 hex characters), or else from
backend/.file_key, which is created the first time. Without the key the files can't be opened,
so back it up somewhere other than the files. On a public server, set AYUVA_FILE_KEY from the
host's secret store: a key that sits next to the files doesn't protect them if the whole folder is copied.
"""
import os
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".file_key")
MAGIC = b"AYUVA1\x00"
_NONCE_BYTES = 12


def _key() -> bytes:
    text = os.getenv("AYUVA_FILE_KEY")
    if not text:
        try:
            # O_EXCL fails if the file exists, so an existing key is never replaced
            with open(os.open(KEY_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
                f.write(secrets.token_hex(32))
        except FileExistsError:
            pass
        with open(KEY_PATH) as f:
            text = f.read()
    key = bytes.fromhex(text.strip())
    if len(key) != 32:
        raise ValueError("The Health Locker key must be 64 hex characters.")
    return key


def encrypt(data: bytes, document_id: str) -> bytes:
    nonce = secrets.token_bytes(_NONCE_BYTES)
    # The document id is tied in, so one person's file can't be swapped for another's on disk
    return MAGIC + nonce + AESGCM(_key()).encrypt(nonce, data, document_id.encode())


def is_encrypted(data: bytes) -> bool:
    return data.startswith(MAGIC)


def decrypt(data: bytes, document_id: str) -> bytes:
    """Raises cryptography.exceptions.InvalidTag if the key is wrong or the file was changed."""
    start = len(MAGIC)
    nonce, body = data[start:start + _NONCE_BYTES], data[start + _NONCE_BYTES:]
    return AESGCM(_key()).decrypt(nonce, body, document_id.encode())
