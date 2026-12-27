from typing import Annotated, Any, Dict, Literal

from fastapi import APIRouter, Depends, Query

from auth.dependencies import get_current_user
from auth.rate_limit import limit
from care import places

router = APIRouter(prefix="/api/care", tags=["Nearby care"])

User = Annotated[Dict[str, Any], Depends(get_current_user)]
Kind = Literal["hospital", "clinic", "pharmacy", "lab", "dentist", "ayush", "blood_bank"]


@router.get("/nearby")
def nearby(
    user: User,
    lat: Annotated[float, Query(ge=6, le=38)],
    lon: Annotated[float, Query(ge=68, le=98)],
    kind: Kind = "hospital",
    government: bool = False,
):
    limit(f"care:{user['user_id']}", times=60, seconds=60)
    return places.nearby(lat, lon, kind, government)


@router.get("/areas")
def areas(user: User, q: Annotated[str, Query(min_length=2, max_length=100)]):
    limit(f"care:{user['user_id']}", times=60, seconds=60)
    return {"areas": places.find_areas(q)}
