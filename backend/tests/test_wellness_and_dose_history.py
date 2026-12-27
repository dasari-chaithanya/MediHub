"""
Tests for the daily check-ins and the dose history. Runs on a temporary database.
    python -m unittest discover -s tests -p test_wellness_and_dose_history.py -v
"""
import unittest
from datetime import date, timedelta

import use_test_database  # noqa: F401  (must come first)

from fastapi.testclient import TestClient

from auth import rate_limit
from auth.service import create_session, create_user
from db_manager import get_conn
from main import app
from reminders.service import init_reminders_db
from wellness.service import init_wellness_db

TODAY = date.today()


def ago(days):
    return (TODAY - timedelta(days=days)).isoformat()


class ApiTest(unittest.TestCase):
    count = 0

    def setUp(self):
        rate_limit._calls.clear()
        init_reminders_db()
        init_wellness_db()
        self.a, self.b = self.person(), self.person()

    def person(self):
        ApiTest.count += 1
        user = create_user("Test Person", f"wellness{ApiTest.count}@example.com", "secret-pass")
        return TestClient(app, headers={"X-Session-ID": create_session(user["user_id"])})


class CheckIns(ApiTest):
    def days(self, api, count=7):
        return api.get(f"/api/wellness/days?until={ago(0)}&count={count}").json()["days"]

    def save(self, day, **changes):
        return self.a.patch(f"/api/wellness/days/{day}", json=changes)

    def test_needs_sign_in(self):
        self.assertEqual(TestClient(app).get(f"/api/wellness/days?until={ago(0)}").status_code, 401)

    def test_only_what_is_sent_changes(self):
        self.save(ago(0), mood=4)
        self.save(ago(0), water_glasses=3)
        self.save(ago(0), add_breathing_minutes=5)
        saved = self.save(ago(0), add_breathing_minutes=1).json()
        self.assertEqual(saved, {"date": ago(0), "mood": 4, "sleep_hours": None, "water_glasses": 3, "breathing_minutes": 6})
        self.assertIsNone(self.save(ago(0), mood=None).json()["mood"])

    def test_days_are_in_order_and_private(self):
        self.save(ago(2), sleep_hours=6.5)
        days = self.days(self.a)
        self.assertEqual([d["date"] for d in days], [ago(i) for i in range(6, -1, -1)])
        self.assertEqual([d["sleep_hours"] for d in days], [None] * 4 + [6.5, None, None])
        self.assertTrue(all(d["sleep_hours"] is None for d in self.days(self.b)))

    def test_bad_values_refused(self):
        for bad in ({"mood": 0}, {"mood": 6}, {"sleep_hours": 25}, {"sleep_hours": 7.2}, {"water_glasses": -1}, {"note": "x"}):
            self.assertEqual(self.save(ago(0), **bad).status_code, 422, bad)
        self.assertEqual(self.save(ago(40), mood=3).status_code, 400)
        self.assertEqual(self.save(ago(-3), mood=3).status_code, 400)
        self.assertEqual(self.a.get("/api/wellness/days?until=0001-01-01").status_code, 400)

    def test_stored_encrypted_and_deleted(self):
        self.save(ago(0), mood=1)
        self.b.patch(f"/api/wellness/days/{ago(0)}", json={"mood": 5})
        conn = get_conn()
        bodies = [row[0] for row in conn.execute("SELECT body FROM wellness_days")]
        conn.close()
        self.assertFalse(any(b"mood" in body for body in bodies))
        self.assertEqual(self.a.delete("/api/wellness/days").status_code, 204)
        self.assertIsNone(self.days(self.a)[-1]["mood"])
        self.assertEqual(self.days(self.b)[-1]["mood"], 5)


class DoseHistory(ApiTest):
    REMINDER = {"medicine_name": "Dolo 650", "amount": "1", "unit": "tablet", "frequency": "daily",
                "times": ["08:00", "20:00"], "start_date": ago(10)}

    def setUp(self):
        super().setUp()
        self.id = self.a.post("/api/reminders", json=self.REMINDER).json()["reminder_id"]

    def set_since(self, days):
        conn = get_conn()
        conn.execute("UPDATE reminders SET schedule_since = ? WHERE reminder_id = ?", (f"{ago(days)}T10:00:00Z", self.id))
        conn.commit()
        conn.close()

    def history(self, api=None, count=7):
        days = (api or self.a).get(f"/api/reminders/history?until={ago(0)}&count={count}").json()["days"]
        return {d["date"]: [(x["time"], x["status"], x["can_change"]) for x in d["doses"]] for d in days}

    def mark(self, days, time, status="taken"):
        return self.a.post(f"/api/reminders/{self.id}/doses", json={"date": ago(days), "time": time, "status": status})

    def test_a_new_reminder_has_no_missed_doses(self):
        found = self.history()
        self.assertEqual(len(found[ago(0)]), 2)
        self.assertTrue(all(not doses for day, doses in found.items() if day != ago(0)))

    def test_unmarked_doses_are_listed_after_the_first_day(self):
        self.set_since(3)
        self.mark(1, "08:00")
        found = self.history()
        self.assertEqual(found[ago(3)], [])
        self.assertEqual(found[ago(2)], [("08:00", None, True), ("20:00", None, True)])
        self.assertEqual(found[ago(1)], [("08:00", "taken", True), ("20:00", None, True)])
        self.assertTrue(all(not doses for doses in self.history(self.b).values()))

    def test_a_changed_or_paused_reminder_keeps_what_was_marked(self):
        self.set_since(3)
        self.mark(1, "08:00")
        self.a.put(f"/api/reminders/{self.id}", json={**self.REMINDER, "times": ["09:00"]})
        found = self.history()
        self.assertEqual(found[ago(1)], [("08:00", "taken", False)])
        self.assertEqual(found[ago(2)], [])
        self.a.put(f"/api/reminders/{self.id}", json={**self.REMINDER, "times": ["09:00"], "is_active": False})
        self.assertEqual(self.history()[ago(1)], [("08:00", "taken", False)])
        self.assertEqual(self.history()[ago(0)], [])

    def test_a_new_name_does_not_restart_the_history(self):
        self.set_since(3)
        self.a.put(f"/api/reminders/{self.id}", json={**self.REMINDER, "medicine_name": "Crocin"})
        self.assertEqual(len(self.history()[ago(2)]), 2)

    def test_an_old_database_gets_the_new_column(self):
        conn = get_conn()
        conn.execute("ALTER TABLE reminders DROP COLUMN schedule_since")
        conn.commit()
        conn.close()
        init_reminders_db()
        self.assertEqual(len(self.history()[ago(0)]), 2)


if __name__ == "__main__":
    unittest.main()
