"""
Limits on how often something can be tried.

Failed logins are stored in ayuva.db (the login_failures table, made in init_auth_db), so restarting the server doesn't reset them. Other limits
are kept in memory, which is enough while Ayuva runs as one process.
"""
import hashlib
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException

from db_manager import get_conn

LOGIN_WINDOW_SECONDS = 15 * 60
FAILS_PER_ACCOUNT_AND_ADDRESS = 5
FAILS_PER_ACCOUNT = 20    # many computers trying one account
FAILS_PER_ADDRESS = 50    # one computer trying many accounts

_lock = threading.Lock()
_calls: Dict[str, Deque[float]] = defaultdict(deque)


def _too_many(seconds: float, what: str) -> HTTPException:
    wait = max(1, int(seconds) + 1)
    minutes = -(-wait // 60)
    when = f"{minutes} minute{'s' if minutes != 1 else ''}" if wait > 60 else f"{wait} seconds"
    return HTTPException(status_code=429, detail=f"{what} Try again in {when}.", headers={"Retry-After": str(wait)})


def limit(key: str, times: int, seconds: int) -> None:
    """Allow `times` calls per `seconds` for this key, else raise 429."""
    now = time.monotonic()
    with _lock:
        if len(_calls) > 10_000:  # forget keys that have gone quiet (the longest window is an hour)
            for old in [k for k, v in _calls.items() if not v or v[-1] < now - 3600]:
                del _calls[old]
        calls = _calls[key]
        while calls and calls[0] <= now - seconds:
            calls.popleft()
        if len(calls) >= times:
            raise _too_many(calls[0] + seconds - now, "Too many requests.")
        calls.append(now)


def _login_keys(email: str, address: str) -> Dict[str, int]:
    email = (email or "").strip().lower()

    def key(kind: str, value: str) -> str:  # hashed, so the table is not a list of emails
        return kind + ":" + hashlib.sha256(value.encode()).hexdigest()

    return {
        key("both", f"{email}|{address}"): FAILS_PER_ACCOUNT_AND_ADDRESS,
        key("account", email): FAILS_PER_ACCOUNT,
        key("address", address): FAILS_PER_ADDRESS,
    }


def check_login_allowed(email: str, address: str) -> None:
    now = time.time()
    conn = get_conn()
    try:
        for key, allowed in _login_keys(email, address).items():
            # The failure that has to expire before another try is allowed
            row = conn.execute(
                "SELECT failed_at FROM login_failures WHERE key = ? AND failed_at > ? "
                "ORDER BY failed_at DESC LIMIT 1 OFFSET ?",
                (key, now - LOGIN_WINDOW_SECONDS, allowed - 1),
            ).fetchone()
            if row:
                raise _too_many(row[0] + LOGIN_WINDOW_SECONDS - now, "Too many failed sign-ins.")
    finally:
        conn.close()


def record_login_failure(email: str, address: str) -> None:
    now = time.time()
    conn = get_conn()
    try:
        conn.execute("DELETE FROM login_failures WHERE failed_at < ?", (now - LOGIN_WINDOW_SECONDS,))
        conn.executemany("INSERT INTO login_failures VALUES (?, ?)", [(k, now) for k in _login_keys(email, address)])
        conn.commit()
    finally:
        conn.close()


def clear_login_failures(email: str, address: str) -> None:
    """After a correct password. The per-address count stays, so one real account can't reset it."""
    keys = [k for k in _login_keys(email, address) if not k.startswith("address:")]
    conn = get_conn()
    try:
        conn.executemany("DELETE FROM login_failures WHERE key = ?", [(k,) for k in keys])
        conn.commit()
    finally:
        conn.close()
