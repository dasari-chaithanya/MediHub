"""
FastAPI dependencies for User Authentication.
"""

from typing import Dict, Any, Optional
from fastapi import Request, HTTPException, Security
from fastapi.security import APIKeyCookie, HTTPBearer, HTTPAuthorizationCredentials

from auth.service import get_user_by_session

cookie_scheme = APIKeyCookie(name="ayuva_session_id", auto_error=False)
bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    session_cookie: Optional[str] = Security(cookie_scheme),
    auth_credentials: Optional[HTTPAuthorizationCredentials] = Security(bearer_scheme),
) -> Dict[str, Any]:
    """
    Dependency that retrieves the current authenticated user from:
      1. HttpOnly cookie 'ayuva_session_id'
      2. Authorization header 'Bearer <token>'
      3. Custom header 'X-Session-ID'

    Raises HTTP 401 Unauthorized if missing, invalid, or expired.
    """
    session_id = session_cookie

    if not session_id and auth_credentials:
        session_id = auth_credentials.credentials

    if not session_id:
        session_id = request.headers.get("X-Session-ID")

    if not session_id:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please sign in.",
        )

    user = get_user_by_session(session_id)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Session expired or invalid. Please sign in again.",
        )

    return user
