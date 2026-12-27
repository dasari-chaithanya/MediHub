from datetime import date
from typing import Annotated, Any, Dict, Optional

from cryptography.exceptions import InvalidTag
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from auth.dependencies import get_current_user
from auth.rate_limit import limit
from cabinet import service

router = APIRouter(prefix="/api/cabinet", tags=["Medicine cabinet"])

User = Annotated[Dict[str, Any], Depends(get_current_user)]


class ItemIn(BaseModel):
    """A medicine at home, either one of Ayuva's or a name as the person typed it."""
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    medicine_id: Optional[str] = Field(None, min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=120)
    expires: Optional[str] = Field(None, pattern=r"^20\d\d-(0[1-9]|1[0-2])$", description="The month on the pack, such as 2027-03")
    left: Optional[float] = Field(None, ge=0, le=2000, multiple_of=0.5, description="Tablets or capsules left on counted_on")
    per_day: Optional[float] = Field(None, gt=0, le=50, multiple_of=0.5)
    counted_on: Optional[date] = None

    @model_validator(mode="after")
    def count_needs_a_day(self):
        if self.left is not None and self.counted_on is None:
            raise ValueError("Say on which day you counted.")
        return self


def _body(item: ItemIn, user: Dict[str, Any]) -> Dict[str, Any]:
    limit(f"cabinet:{user['user_id']}", times=120, seconds=60)
    body = item.model_dump(mode="json")
    if item.medicine_id:
        name = service.medicine_name(item.medicine_id)
        if not name:
            raise HTTPException(status_code=404, detail="Medicine not found.")
        body["name"] = name
    return body


@router.get("")
def list_items(user: User):
    try:
        return {"items": service.list_items(user["user_id"])}
    except InvalidTag:
        raise HTTPException(status_code=500, detail="Your cabinet can't be opened, because the key in backend/.file_key has "
                                                    "changed. Put the old key back, or empty your cabinet in MediDex.")


@router.post("", status_code=201)
def add(item: ItemIn, user: User):
    try:
        service.save(user["user_id"], _body(item, user))
    except service.CabinetFull:
        raise HTTPException(status_code=400, detail=f"Your cabinet holds {service.MOST} medicines. Remove one first.")
    return {"status": "success"}


@router.put("/{item_id}")
def change(item_id: str, item: ItemIn, user: User):
    if not service.save(user["user_id"], _body(item, user), item_id):
        raise HTTPException(status_code=404, detail="This medicine isn't in your cabinet any more.")
    return {"status": "success"}


@router.delete("/{item_id}", status_code=204)
def remove(item_id: str, user: User):
    if not service.delete(user["user_id"], item_id):
        raise HTTPException(status_code=404, detail="This medicine isn't in your cabinet any more.")


@router.delete("", status_code=204)
def empty(user: User):
    service.delete(user["user_id"])
