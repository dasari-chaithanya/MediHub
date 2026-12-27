from datetime import date, timedelta
from typing import Annotated, Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from auth.dependencies import get_current_user
from reminders import service

router = APIRouter(prefix="/api/reminders", tags=["Reminders"])

Time = Annotated[str, StringConstraints(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
User = Annotated[Dict[str, Any], Depends(get_current_user)]


class ReminderIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    medicine_name: str = Field(..., min_length=1, max_length=120)
    amount: str = Field(..., pattern=r"^\d{1,5}([./]\d{1,3})?$", description="500, 2.5 or 1/2")
    unit: Literal["mg", "g", "ml", "tablet", "capsule", "drops", "units", "puffs"]
    frequency: Literal["daily", "days", "as_needed"]
    days: List[Annotated[int, Field(ge=0, le=6)]] = Field([], max_length=7, description="0 is Monday")
    times: List[Time] = Field([], max_length=12)
    start_date: date
    end_date: Optional[date] = None
    instructions: str = Field("", max_length=500)
    is_active: bool = True

    @model_validator(mode="after")
    def check_schedule(self):
        self.times = sorted(set(self.times))
        self.days = sorted(set(self.days)) if self.frequency == "days" else []
        if self.frequency == "as_needed":
            self.times = []
        elif not self.times:
            raise ValueError("Add at least one time.")
        if self.frequency == "days" and not self.days:
            raise ValueError("Choose at least one day.")
        if self.end_date and self.end_date < self.start_date:
            raise ValueError("The end date is before the start date.")
        if self.end_date and self.frequency == "days":
            span = (self.end_date - self.start_date).days
            if span < 6 and not any((self.start_date + timedelta(days=i)).weekday() in self.days for i in range(span + 1)):
                raise ValueError("None of the chosen days fall between the start and end dates.")
        top, _, bottom = self.amount.partition("/")
        if float(top) == 0 or (bottom and int(bottom) == 0):
            raise ValueError("The amount can't be zero.")
        return self


class DoseIn(BaseModel):
    date: date
    time: Time
    status: Optional[Literal["taken", "skipped"]] = Field(None, description="null undoes it")


def _own(user: Dict[str, Any], reminder_id: str) -> Dict[str, Any]:
    reminder = service.get_reminder(user["user_id"], reminder_id)
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    return reminder


@router.get("")
def list_all(user: User):
    return {"reminders": service.list_reminders(user["user_id"])}


@router.get("/doses")
def doses(user: User, day: date = Query(..., description="The user's own date, since the server may be elsewhere")):
    return {"doses": service.doses_on(user["user_id"], day)}


@router.get("/history")
def history(user: User, until: date = Query(..., description="The user's own date"), count: int = Query(28, ge=1, le=35)):
    if until < date(2020, 1, 1):
        raise HTTPException(status_code=400, detail="That date is too long ago.")
    return {"days": service.history(user["user_id"], until, count)}


@router.post("", status_code=201)
def create(body: ReminderIn, user: User):
    if len(service.list_reminders(user["user_id"])) >= 100:
        raise HTTPException(status_code=400, detail="You already have 100 reminders. Delete some first.")
    return service.create_reminder(user["user_id"], body.model_dump())


@router.put("/{reminder_id}")
def update(reminder_id: str, body: ReminderIn, user: User):
    _own(user, reminder_id)
    return service.update_reminder(user["user_id"], reminder_id, body.model_dump())


@router.delete("/{reminder_id}", status_code=204)
def delete(reminder_id: str, user: User):
    if not service.delete_reminder(user["user_id"], reminder_id):
        raise HTTPException(status_code=404, detail="Reminder not found.")


@router.post("/{reminder_id}/doses")
def record(reminder_id: str, body: DoseIn, user: User):
    reminder = _own(user, reminder_id)
    if not service.is_due_on(reminder, body.date) or body.time not in reminder["times"]:
        raise HTTPException(status_code=400, detail="No dose is due then.")
    service.record_dose(reminder_id, body.date, body.time, body.status)
    return {"status": body.status}
