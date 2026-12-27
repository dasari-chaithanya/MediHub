from datetime import datetime, timedelta, timezone
from typing import Annotated, Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from auth.dependencies import get_current_user
from auth.rate_limit import limit
from health_profile.router import saved_profile
from health_profile.service import dose_risks
from medicine_safety import allergies, checker, doses, store

router = APIRouter(prefix="/api/medicine-safety", tags=["Medicine safety"])

User = Annotated[Dict[str, Any], Depends(get_current_user)]


class MedicineIn(BaseModel):
    """One of Ayuva's medicines, or a name as the person typed it."""
    model_config = ConfigDict(str_strip_whitespace=True)

    medicine_id: Optional[str] = Field(None, min_length=1, max_length=64)
    name: Optional[str] = Field(None, min_length=1, max_length=120)

    @model_validator(mode="after")
    def one_of_them(self):
        if bool(self.medicine_id) == bool(self.name):
            raise ValueError("Give a medicine_id or a name.")
        return self


class CheckIn(BaseModel):
    medicines: List[MedicineIn] = Field(..., min_length=1, max_length=20)


class DoseIn(BaseModel):
    medicine: MedicineIn
    amount: Literal[0.5, 1, 1.5, 2, 3, 4] = Field(..., description="Tablets or capsules")


class TakenIn(DoseIn):
    taken_at: AwareDatetime


class AskIn(DoseIn):
    has_risk: bool = Field(..., description="Under 18, pregnant, liver or kidney disease and so on")
    log_is_complete: bool = Field(..., description="Every medicine of the last 24 hours has been added")


def _find(lists, item: MedicineIn) -> checker.Medicine:
    if item.name:
        return checker.by_name(lists, item.name)
    medicine = checker.by_id(lists, item.medicine_id)
    if not medicine:
        raise HTTPException(status_code=404, detail="Medicine not found.")
    return medicine


def _allow(user: Dict[str, Any]) -> None:
    limit(f"safety:{user['user_id']}", times=120, seconds=60)


@router.post("/check")
def check(body: CheckIn, user: User):
    _allow(user)
    lists = store.connect()
    try:
        medicines = [_find(lists, item) for item in body.medicines]
        profile = saved_profile(user) or {}
        return {
            **checker.check(lists, medicines),
            "allergies": {
                "recorded": bool(profile.get("allergies") or profile.get("no_known_allergies")),
                **allergies.check(lists, medicines, profile.get("allergies", [])),
            },
        }
    finally:
        lists.close()


@router.get("/doses")
def list_doses(user: User):
    _allow(user)
    return {"doses": doses.logged_doses(user["user_id"], datetime.now(timezone.utc) - doses.DAY)}


@router.post("/doses", status_code=201)
def add_dose(body: TakenIn, user: User):
    _allow(user)
    now = datetime.now(timezone.utc)
    if body.taken_at > now + timedelta(minutes=2):
        raise HTTPException(status_code=400, detail="That time is still to come.")
    if body.taken_at < now - doses.KEEP_LOOKING_BACK:
        raise HTTPException(status_code=400, detail="Only doses from the last 4 days are needed.")
    lists = store.connect()
    try:
        medicine = _find(lists, body.medicine)
    finally:
        lists.close()
    return {"dose_id": doses.add_dose(user["user_id"], medicine, body.amount, body.taken_at)}


@router.delete("/doses/{dose_id}", status_code=204)
def delete_dose(dose_id: str, user: User):
    if not doses.delete_dose(user["user_id"], dose_id):
        raise HTTPException(status_code=404, detail="Dose not found.")


@router.post("/can-i-take-it")
def can_i_take_it(body: AskIn, user: User):
    _allow(user)
    now = datetime.now(timezone.utc)
    lists = store.connect()
    try:
        medicine = _find(lists, body.medicine)
        taken = doses.taken_since(lists, user["user_id"], now - doses.KEEP_LOOKING_BACK)
        profile = saved_profile(user)
        allergic = allergies.check(lists, [medicine], (profile or {}).get("allergies", []))["warnings"]
        return doses.decide(lists, medicine, body.amount, taken, now, body.has_risk, body.log_is_complete,
                            dose_risks(profile), allergic)
    finally:
        lists.close()
