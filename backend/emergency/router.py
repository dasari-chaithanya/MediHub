from fastapi import APIRouter

from emergency.guides import all_guides

router = APIRouter(prefix="/api/emergency", tags=["Emergency"])


@router.get("/guides")
def guides():
    """Open without signing in: the guides hold nothing personal."""
    return {"guides": all_guides()}
