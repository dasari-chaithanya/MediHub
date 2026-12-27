"""
The emergency card: a QR code that holds the details themselves as plain text.

It holds no link, so any phone can read it without internet, without Ayuva and without an account.
That also means that anyone who scans the card can read it.
"""
from datetime import date
from typing import Any, Dict, List

from health_profile.service import CONDITIONS, age_on

# More text makes a denser code, which phones find hard to read when it is printed small
MOST_BYTES = 600


class CardTooLong(ValueError):
    pass


def card_lines(name: str, profile: Dict[str, Any], today: date) -> List[Dict[str, str]]:
    """What is on the card, most urgent first. Left out: whatever the person hasn't filled in or chose to hide."""
    lines = [("Name", name)]
    if profile["date_of_birth"]:
        lines.append(("Born", f"{profile['date_of_birth'][:4]} (age {age_on(today, profile['date_of_birth'])})"))
    if profile["blood_group"]:
        lines.append(("Blood group", f"{profile['blood_group']} (told by the person, test before giving blood)"))
    if profile["allergies"]:
        lines.append(("ALLERGIES", ", ".join(profile["allergies"])))
    elif profile["no_known_allergies"]:
        lines.append(("Allergies", "none known"))
    conditions = [CONDITIONS[c] for c in profile["conditions"]] + profile["other_conditions"]
    if conditions:
        lines.append(("Conditions", ", ".join(conditions)))
    if profile["medicines"]:
        lines.append(("Medicines", ", ".join(profile["medicines"])))
    for contact in profile["contacts"]:
        who = f"{contact['name']} ({contact['relation']})" if contact["relation"] else contact["name"]
        lines.append(("Call", f"{who} {contact['phone']}"))
    hidden = set(profile["hidden_on_card"])
    return [{"label": label, "text": text} for label, text in lines if label.lower() not in hidden]


def card_text(lines: List[Dict[str, str]], updated_at: str) -> str:
    return "\n".join(["EMERGENCY CARD", *(f"{line['label']}: {line['text']}" for line in lines), f"Updated: {updated_at[:10]}"])


def qr_svg(text: str) -> str:
    """Raises CardTooLong when the text would make a code that is hard to scan."""
    import segno  # only the card needs it, so Ayuva still starts when it isn't installed yet

    if len(text.encode()) > MOST_BYTES:
        raise CardTooLong("This is too much for a QR code that phones can read. Take something off the card, or shorten it.")
    return segno.make(text, error="m", micro=False).svg_inline(border=4, omitsize=True)
