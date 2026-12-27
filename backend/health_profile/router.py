import re
from datetime import date
from typing import Annotated, Any, Dict, List, Literal, Optional

from cryptography.exceptions import InvalidTag
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from auth.dependencies import get_current_user
from auth.rate_limit import limit
from health_profile import card, service

router = APIRouter(prefix="/api/health-profile", tags=["Health profile"])

User = Annotated[Dict[str, Any], Depends(get_current_user)]
Line = Annotated[str, Field(min_length=1, max_length=60)]


class _Strict(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    @field_validator("*")
    @classmethod
    def one_line(cls, value):
        """A line break would let one entry look like another line of the card."""
        def flat(item):
            return " ".join(item.split()) if isinstance(item, str) else item
        return [flat(v) for v in value] if isinstance(value, list) else flat(value)


class Contact(_Strict):
    name: Line
    relation: str = Field("", max_length=30)
    phone: str = Field(..., max_length=20)

    @field_validator("phone")
    @classmethod
    def can_be_called(cls, phone: str) -> str:
        if not re.fullmatch(r"\+?[\d\s-]+", phone) or not 7 <= len(re.sub(r"\D", "", phone)) <= 15:
            raise ValueError("Enter a phone number, such as 98765 43210.")
        return phone


class Profile(_Strict):
    """Everything is optional."""
    date_of_birth: Optional[date] = None
    height_cm: Optional[float] = Field(None, ge=30, le=250)
    weight_kg: Optional[float] = Field(None, ge=1, le=400)
    blood_group: Optional[Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]] = None
    allergies: List[Line] = Field([], max_length=20)
    no_known_allergies: bool = False
    conditions: List[Literal[tuple(service.CONDITIONS)]] = []
    other_conditions: List[Line] = Field([], max_length=10)
    medicines: List[Line] = Field([], max_length=20)
    contacts: List[Contact] = Field([], max_length=3)
    hidden_on_card: List[Literal["born", "blood group", "allergies", "conditions", "medicines", "call"]] = []

    @field_validator("date_of_birth")
    @classmethod
    def in_the_past(cls, day: Optional[date]) -> Optional[date]:
        if day and not date(1900, 1, 1) <= day <= date.today():
            raise ValueError("Enter a real date of birth.")
        return day

    @model_validator(mode="after")
    def allergies_agree(self):
        if self.allergies and self.no_known_allergies:
            raise ValueError("Choose either allergies or no known allergies.")
        return self


def saved_profile(user: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        return service.load(user["user_id"])
    except InvalidTag:
        raise HTTPException(status_code=500, detail="Your health profile can't be opened, because the key in backend/.file_key "
                                                    "has changed. Put the old key back, or delete the profile and fill it in again.")


def _reply(user: Dict[str, Any]) -> Dict[str, Any]:
    profile = saved_profile(user)
    return {"profile": profile, "conditions": service.CONDITIONS, "dose_risks": service.dose_risks(profile)}


@router.get("")
def read(user: User):
    return _reply(user)


@router.put("")
def write(body: Profile, user: User):
    limit(f"profile:{user['user_id']}", times=60, seconds=60)
    service.save(user["user_id"], body.model_dump(mode="json"))
    return _reply(user)


@router.delete("", status_code=204)
def delete(user: User):
    service.delete(user["user_id"])


@router.get("/card")
def read_card(user: User):
    profile = saved_profile(user)
    if not profile:
        raise HTTPException(status_code=404, detail="Fill in your health profile first.")
    lines = card.card_lines(" ".join(user["name"].split()), profile, date.today())
    try:
        qr = card.qr_svg(card.card_text(lines, profile["updated_at"]))
        problem = None
    except card.CardTooLong as error:
        qr, problem = None, str(error)
    except ImportError:
        qr, problem = None, "The QR maker isn't installed. In the backend folder, run: .venv\\Scripts\\python -m pip install segno==1.6.6"
    return {"lines": lines, "updated_at": profile["updated_at"], "qr_svg": qr, "problem": problem}
