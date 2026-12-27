"""Medicine reminders and the record of which doses were taken. Stored in ayuva.db."""
import json
import secrets
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from db_manager import get_conn

_COLUMNS = (
    "reminder_id, medicine_name, amount, unit, frequency, days, times, "
    "start_date, end_date, instructions, is_active"
)


def init_reminders_db() -> None:
    conn = get_conn()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS reminders (
                reminder_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                medicine_name TEXT NOT NULL,
                amount TEXT NOT NULL,
                unit TEXT NOT NULL,
                frequency TEXT NOT NULL CHECK (frequency IN ('daily', 'days', 'as_needed')),
                days TEXT NOT NULL,
                times TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT,
                instructions TEXT NOT NULL DEFAULT '',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                schedule_since TEXT  -- when the times or days last changed
            );
            CREATE INDEX IF NOT EXISTS idx_reminders_user ON reminders(user_id);
            CREATE TABLE IF NOT EXISTS reminder_doses (
                reminder_id TEXT NOT NULL REFERENCES reminders(reminder_id) ON DELETE CASCADE,
                due_date TEXT NOT NULL,
                due_time TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('taken', 'skipped')),
                recorded_at TEXT NOT NULL,
                PRIMARY KEY (reminder_id, due_date, due_time)
            );
            """
        )
        if "schedule_since" not in [column[1] for column in conn.execute("PRAGMA table_info(reminders)")]:
            conn.execute("ALTER TABLE reminders ADD COLUMN schedule_since TEXT")
            conn.execute("UPDATE reminders SET schedule_since = created_at")
        conn.commit()
    finally:
        conn.close()


def _to_dict(row) -> Dict[str, Any]:
    item = dict(zip([c.strip() for c in _COLUMNS.split(",")], row))
    item["days"] = json.loads(item["days"])
    item["times"] = json.loads(item["times"])
    item["is_active"] = bool(item["is_active"])
    return item


def list_reminders(user_id: str) -> List[Dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            f"SELECT {_COLUMNS} FROM reminders WHERE user_id = ? ORDER BY is_active DESC, created_at DESC", (user_id,)
        ).fetchall()
    finally:
        conn.close()
    return [_to_dict(r) for r in rows]


def get_reminder(user_id: str, reminder_id: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    try:
        row = conn.execute(
            f"SELECT {_COLUMNS} FROM reminders WHERE user_id = ? AND reminder_id = ?", (user_id, reminder_id)
        ).fetchone()
    finally:
        conn.close()
    return _to_dict(row) if row else None


def _values(data: Dict[str, Any]) -> tuple:
    return (
        data["medicine_name"], data["amount"], data["unit"], data["frequency"], json.dumps(data["days"]),
        json.dumps(data["times"]), data["start_date"].isoformat(),
        data["end_date"].isoformat() if data["end_date"] else None, data["instructions"], int(data["is_active"]),
    )


def create_reminder(user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
    reminder_id = f"rem_{secrets.token_hex(8)}"
    now = datetime.utcnow().isoformat() + "Z"
    conn = get_conn()
    try:
        conn.execute(
            f"INSERT INTO reminders ({_COLUMNS}, user_id, created_at, schedule_since) VALUES ({', '.join('?' * 14)})",
            (reminder_id, *_values(data), user_id, now, now),
        )
        conn.commit()
    finally:
        conn.close()
    return get_reminder(user_id, reminder_id)


def update_reminder(user_id: str, reminder_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    before = get_reminder(user_id, reminder_id)
    changed = before and any(before[key] != data[key] for key in ("frequency", "days", "times", "is_active"))
    conn = get_conn()
    try:
        if changed:
            conn.execute("UPDATE reminders SET schedule_since=? WHERE reminder_id=? AND user_id=?",
                         (datetime.utcnow().isoformat() + "Z", reminder_id, user_id))
        conn.execute(
            "UPDATE reminders SET medicine_name=?, amount=?, unit=?, frequency=?, days=?, times=?, "
            "start_date=?, end_date=?, instructions=?, is_active=? WHERE reminder_id=? AND user_id=?",
            (*_values(data), reminder_id, user_id),
        )
        conn.commit()
    finally:
        conn.close()
    return get_reminder(user_id, reminder_id)


def delete_reminder(user_id: str, reminder_id: str) -> bool:
    conn = get_conn()
    try:
        deleted = conn.execute(
            "DELETE FROM reminders WHERE reminder_id = ? AND user_id = ?", (reminder_id, user_id)
        ).rowcount
        conn.commit()
        return deleted > 0
    finally:
        conn.close()


def is_due_on(reminder: Dict[str, Any], day: date) -> bool:
    if not reminder["is_active"] or reminder["frequency"] == "as_needed":
        return False
    text = day.isoformat()
    if text < reminder["start_date"] or (reminder["end_date"] and text > reminder["end_date"]):
        return False
    return reminder["frequency"] == "daily" or day.weekday() in reminder["days"]


def doses_on(user_id: str, day: date) -> List[Dict[str, Any]]:
    """Every dose due on a day, in time order, with what the person recorded for it."""
    conn = get_conn()
    try:
        recorded = {
            (r[0], r[1]): r[2]
            for r in conn.execute(
                "SELECT d.reminder_id, d.due_time, d.status FROM reminder_doses d "
                "JOIN reminders r ON r.reminder_id = d.reminder_id WHERE r.user_id = ? AND d.due_date = ?",
                (user_id, day.isoformat()),
            )
        }
    finally:
        conn.close()
    doses = [
        {
            "reminder_id": r["reminder_id"], "medicine_name": r["medicine_name"], "amount": r["amount"],
            "unit": r["unit"], "instructions": r["instructions"], "date": day.isoformat(), "time": t,
            "status": recorded.get((r["reminder_id"], t)),
        }
        for r in list_reminders(user_id) if is_due_on(r, day) for t in r["times"]
    ]
    return sorted(doses, key=lambda d: (d["time"], d["medicine_name"].lower()))


def history(user_id: str, until: date, count: int) -> List[Dict[str, Any]]:
    """
    Each day, oldest first, with its doses. A dose that nobody marked is listed only when the reminder had its
    present times and days by then: otherwise a new or changed reminder would look like missed doses.
    """
    first = until - timedelta(days=count - 1)
    reminders = {r["reminder_id"]: r for r in list_reminders(user_id)}
    conn = get_conn()
    try:
        since = dict(conn.execute("SELECT reminder_id, substr(schedule_since, 1, 10) FROM reminders WHERE user_id = ?", (user_id,)))
        recorded = {
            (r[0], r[1], r[2]): r[3]
            for r in conn.execute(
                "SELECT d.reminder_id, d.due_date, d.due_time, d.status FROM reminder_doses d "
                "JOIN reminders r ON r.reminder_id = d.reminder_id WHERE r.user_id = ? AND d.due_date BETWEEN ? AND ?",
                (user_id, first.isoformat(), until.isoformat()),
            )
        }
    finally:
        conn.close()

    days = []
    for i in range(count):
        day = first + timedelta(days=i)
        text = day.isoformat()
        due = {(rid, text, t) for rid, r in reminders.items() if is_due_on(r, day) for t in r["times"]}
        expected = {key for key in due if text > since[key[0]] or text == until.isoformat()}
        keys = expected | {key for key in recorded if key[1] == text}
        doses = [
            {**{k: reminders[rid][k] for k in ("reminder_id", "medicine_name", "amount", "unit", "instructions")},
             "date": text, "time": t, "status": recorded.get((rid, text, t)), "can_change": (rid, text, t) in due}
            for rid, _, t in keys
        ]
        days.append({"date": text, "doses": sorted(doses, key=lambda d: (d["time"], d["medicine_name"].lower()))})
    return days


def record_dose(reminder_id: str, day: date, time: str, status: Optional[str]) -> None:
    conn = get_conn()
    try:
        if status is None:
            conn.execute(
                "DELETE FROM reminder_doses WHERE reminder_id = ? AND due_date = ? AND due_time = ?",
                (reminder_id, day.isoformat(), time),
            )
        else:
            conn.execute(
                "INSERT OR REPLACE INTO reminder_doses VALUES (?, ?, ?, ?, ?)",
                (reminder_id, day.isoformat(), time, status, datetime.utcnow().isoformat() + "Z"),
            )
        conn.commit()
    finally:
        conn.close()
