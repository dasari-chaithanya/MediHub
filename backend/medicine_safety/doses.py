"""
"Can I take it now?" for paracetamol and ibuprofen tablets, for adults. Fixed rules, no AI.

The rules come from labels of medicines sold in India:
- Paracetamol: Calpol (GSK India, CAL/PI/IN/2025/02) and Crocin Advance (version 4, 17 July 2024)
- Ibuprofen: Combiflam, 400 mg ibuprofen with paracetamol (Sanofi India, August 2021). The NHS allows 4 hours between
  doses of ibuprofen alone; the longer gap is used here.

No doctor or pharmacist has reviewed this file yet.
"""
import json
import re
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence

from db_manager import get_conn
from medicine_safety import checker
from medicine_safety.checker import Medicine
from medicine_safety.ingredients import find_drug

DAY = timedelta(hours=24)
KEEP_LOOKING_BACK = timedelta(days=4)


@dataclass(frozen=True)
class Rule:
    name: str
    gap: timedelta
    most_at_once_mg: float
    most_in_a_day_mg: float
    days_without_doctor: int


RULES = [
    Rule("paracetamol", timedelta(hours=4), 1000, 4000, 3),
    Rule("ibuprofen", timedelta(hours=6), 400, 1200, 3),
]


@dataclass(frozen=True)
class Taken:
    name: str
    at: datetime
    amounts: Optional[Dict[str, float]]  # mg of each ingredient, by Ingredient.same_as; None when not known
    medicine: Medicine


def init_dose_log_db() -> None:
    conn = get_conn()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS dose_log (
                dose_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                medicine_id TEXT,
                medicine_name TEXT NOT NULL,
                amount REAL NOT NULL,
                taken_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_dose_log_user ON dose_log(user_id, taken_at);
            """
        )
        conn.commit()
    finally:
        conn.close()


def _text(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def add_dose(user_id: str, medicine: Medicine, amount: float, taken_at: datetime) -> str:
    dose_id = f"dose_{secrets.token_hex(8)}"
    conn = get_conn()
    try:
        conn.execute("INSERT INTO dose_log VALUES (?, ?, ?, ?, ?, ?)",
                     (dose_id, user_id, medicine.medicine_id, medicine.name, amount, _text(taken_at)))
        conn.commit()
    finally:
        conn.close()
    return dose_id


def delete_dose(user_id: str, dose_id: str) -> bool:
    conn = get_conn()
    try:
        deleted = conn.execute("DELETE FROM dose_log WHERE user_id = ? AND dose_id = ?", (user_id, dose_id)).rowcount
        conn.commit()
    finally:
        conn.close()
    return deleted > 0


def logged_doses(user_id: str, since: datetime) -> List[Dict[str, Any]]:
    """Doses added here, and doses ticked as taken in Reminders, newest first."""
    conn = get_conn()
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT dose_id, medicine_id, medicine_name, amount, 'tablet' AS unit, taken_at, 0 AS from_reminder
            FROM dose_log WHERE user_id = ?
            UNION ALL
            SELECT NULL, NULL, r.medicine_name, r.amount, r.unit, d.recorded_at, 1
            FROM reminder_doses d JOIN reminders r USING (reminder_id) WHERE r.user_id = ? AND d.status = 'taken'
            """, (user_id, user_id)).fetchall()
    finally:
        conn.close()
    recent = [dict(r) for r in rows if _moment(r["taken_at"]) >= since]
    return sorted(recent, key=lambda r: _moment(r["taken_at"]), reverse=True)


def _number(amount: Any) -> float:
    top, _, bottom = str(amount).partition("/")
    return float(top) / float(bottom) if bottom else float(top)


def _amounts(medicine: Medicine, amount: float, unit: str) -> Optional[Dict[str, float]]:
    """None when the strength isn't known. That stops the answer from being "allowed"."""
    if not medicine.ingredients:
        return None
    if unit in ("mg", "g"):
        if len(medicine.ingredients) > 1:
            return None
        return {medicine.ingredients[0].same_as: amount * (1000 if unit == "g" else 1)}
    if unit not in ("tablet", "capsule") or any(i.amount_mg is None for i in medicine.ingredients):
        return None
    totals: Dict[str, float] = {}
    for i in medicine.ingredients:
        totals[i.same_as] = totals.get(i.same_as, 0) + i.amount_mg * amount
    return totals


def taken_since(lists: sqlite3.Connection, user_id: str, since: datetime) -> List[Taken]:
    taken = []
    for row in logged_doses(user_id, since):
        medicine = checker.by_id(lists, row["medicine_id"]) if row["medicine_id"] else None
        medicine = medicine or checker.by_name(lists, row["medicine_name"])
        taken.append(Taken(row["medicine_name"], _moment(row["taken_at"]),
                           _amounts(medicine, _number(row["amount"]), row["unit"]), medicine))
    return taken


def _is_slow_release(medicine: Medicine) -> bool:
    return bool(re.search(r"\b(sr|er|xr|cr|pr|extended|sustained|prolonged|controlled|modified)\b",
                          f"{medicine.name} {medicine.dosage_form}", re.I))


def _is_swallowed_tablet(medicine: Medicine) -> bool:
    if not medicine.medicine_id:
        return True  # typed as "ibuprofen 400mg", counted in tablets
    return bool(re.search(r"\b(tablet|capsule)\b", medicine.dosage_form, re.I)) and "inhal" not in medicine.dosage_form.lower()


def _when_it_fits(doses: List[tuple], planned_mg: float, rule: Rule) -> datetime:
    """When enough of the earlier doses are more than 24 hours old."""
    total = sum(mg for _, mg in doses)
    for at, mg in sorted(doses):
        total -= mg
        if total + planned_mg <= rule.most_in_a_day_mg:
            return at + DAY
    raise ValueError("the planned dose is over the daily limit by itself")


def decide(
    lists: sqlite3.Connection, medicine: Medicine, amount: float, taken: List[Taken], now: datetime,
    has_risk: bool, log_is_complete: bool, profile_risks: Sequence[str] = (), allergic: Sequence[Dict[str, Any]] = (),
) -> Dict[str, Any]:
    """
    Answers, strictest first: allergy, too_much, daily_limit, too_early, ask, not_enough, label_allows.
    Everything that is wrong is listed; the answer is the strictest of them.
    """
    problems: List[Dict[str, Any]] = []

    def add(answer: str, text: str, wait_until: Optional[datetime] = None) -> None:
        problems.append({"answer": answer, "text": text, "wait_until": _text(wait_until) if wait_until else None})

    planned = _amounts(medicine, amount, "tablet")
    if not _is_swallowed_tablet(medicine):
        planned = None
    rules = {find_drug(lists, r.name)["same_as"]: r for r in RULES}

    for key, rule in rules.items():
        planned_mg = (planned or {}).get(key, 0)
        if not planned_mg:
            continue
        doses = [(t.at, t.amounts[key]) for t in taken if t.amounts and t.amounts.get(key)]
        today = [(at, mg) for at, mg in doses if at > now - DAY]
        today_mg = sum(mg for _, mg in today)
        if planned_mg > rule.most_at_once_mg:
            add("too_much", f"This is {planned_mg:g} mg of {rule.name}. The most an adult can take at once is {rule.most_at_once_mg:g} mg.")
        elif today_mg + planned_mg > rule.most_in_a_day_mg:
            add("daily_limit",
                f"You took {today_mg:g} mg of {rule.name} in the last 24 hours. With this dose it would be "
                f"{today_mg + planned_mg:g} mg, and the adult limit is {rule.most_in_a_day_mg:g} mg.",
                _when_it_fits(today, planned_mg, rule))
        if doses:
            last = max(at for at, _ in doses)
            if now < last + rule.gap:
                add("too_early", f"Doses with {rule.name} must be at least {rule.gap.seconds // 3600} hours apart.", last + rule.gap)
        days_in_a_row = 0
        while any(now - DAY * (days_in_a_row + 1) < at <= now - DAY * days_in_a_row for at, _ in doses):
            days_in_a_row += 1
        if days_in_a_row >= rule.days_without_doctor:
            add("ask", f"You have taken {rule.name} for {days_in_a_row} days in a row. See a doctor before you go on.")

    others = [i.name for i in medicine.ingredients if i.same_as not in rules]
    if others:
        add("ask", f"Ayuva has no dose rule for {', '.join(others)}. Follow your prescription, or ask your doctor or pharmacist.")
    elif _is_slow_release(medicine):
        add("ask", "This is a slow-release medicine, which has its own timing. Follow your prescription, or ask your doctor or pharmacist.")
    elif planned is None:
        add("not_enough", "Ayuva doesn't know how much of each ingredient is in this medicine. Follow the pack, or ask a pharmacist.")

    for warning in allergic:
        text = f"Your health profile lists an allergy to {warning['allergy']}"
        if warning["how"] == "same":
            add("allergy", f"{text}, and this medicine has {warning['ingredient']}.")
        elif warning["how"] == "family":
            add("allergy", f"{text}. {warning['ingredient']} is in the same family: {warning['family']}.")
        else:
            add("ask", f"{text}, and some people with it also react to {warning['ingredient']}.")

    if profile_risks:
        add("ask", f"Your health profile says: {', '.join(profile_risks)}. Ask your doctor or pharmacist first.")
    if has_risk:
        add("ask", "One of the points you ticked changes what is safe for you. Ask your doctor or pharmacist first.")

    today = [t for t in taken if t.at > now - DAY]
    unknown = sorted({t.name for t in today if t.amounts is None})
    if unknown:
        add("not_enough", f"Ayuva doesn't know what is in {', '.join(unknown)}, which you took in the last 24 hours.")
    if not log_is_complete:
        add("not_enough", "Add every medicine you took in the last 24 hours first.")

    seen = set()
    for t in today:
        for clash in checker.compare(lists, [medicine, t.medicine])["clashes"]:
            pair = tuple(clash["ingredients"])
            if clash["severity"] in ("Major", "Moderate") and pair not in seen:
                seen.add(pair)
                add("ask", f"{pair[0]} can clash with {pair[1]}, which you took in the last 24 hours ({t.name}).")

    order = ["allergy", "too_much", "daily_limit", "too_early", "ask", "not_enough"]
    problems.sort(key=lambda p: order.index(p["answer"]))
    waits = [p["wait_until"] for p in problems if p["wait_until"]]
    return {
        "answer": problems[0]["answer"] if problems else "label_allows",
        # Waiting doesn't help with an allergy, or when the amount itself is too much
        "wait_until": max(waits) if waits and problems[0]["answer"] not in ("allergy", "too_much") else None,
        "problems": [{"answer": p["answer"], "text": p["text"]} for p in problems],
    }
