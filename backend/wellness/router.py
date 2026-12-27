from datetime import date, timedelta
from typing import Annotated, Any, Dict, Optional

from cryptography.exceptions import InvalidTag
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from auth.dependencies import get_current_user
from auth.rate_limit import limit
from wellness import service

router = APIRouter(prefix="/api/wellness", tags=["Wellness"])

User = Annotated[Dict[str, Any], Depends(get_current_user)]
KEY_CHANGED = ("Your check-ins can't be opened, because the key in backend/.file_key has changed. "
               "Put the old key back, or delete your check-ins on the Wellness page.")


class DayChanges(BaseModel):
    """Only the parts that are sent are changed. null clears one."""
    model_config = ConfigDict(extra="forbid")

    mood: Optional[int] = Field(None, ge=1, le=5, description="1 is very bad, 5 is very good")
    sleep_hours: Optional[float] = Field(None, ge=0, le=24, multiple_of=0.5)
    water_glasses: Optional[int] = Field(None, ge=0, le=30)
    add_breathing_minutes: int = Field(0, ge=0, le=60)


@router.get("/days")
def days(user: User, until: date = Query(..., description="The user's own date, since the server may be elsewhere"),
         count: int = Query(7, ge=1, le=90)):
    if until < date(2020, 1, 1):
        raise HTTPException(status_code=400, detail="That date is too long ago.")
    try:
        return {"days": service.last_days(user["user_id"], until, count)}
    except InvalidTag:
        raise HTTPException(status_code=500, detail=KEY_CHANGED)


@router.patch("/days/{day}")
def change(day: date, body: DayChanges, user: User):
    limit(f"wellness:{user['user_id']}", times=120, seconds=60)
    # A day of room each way, because the user's date can differ from the server's
    if not date.today() - timedelta(days=31) <= day <= date.today() + timedelta(days=1):
        raise HTTPException(status_code=400, detail="You can fill in the last 30 days.")
    changes = body.model_dump(exclude_unset=True)
    breathed = changes.pop("add_breathing_minutes", 0)
    try:
        return service.update_day(user["user_id"], day, changes, breathed)
    except InvalidTag:
        raise HTTPException(status_code=500, detail=KEY_CHANGED)


@router.delete("/days", status_code=204)
def delete(user: User):
    service.delete_all(user["user_id"])
