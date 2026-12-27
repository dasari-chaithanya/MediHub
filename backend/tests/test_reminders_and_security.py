"""
Tests for reminders, sign-in limits and file encryption. Runs on a temporary database.
    python -m unittest discover -s tests -p test_reminders_and_security.py -v
"""
import hashlib
import unittest
from pathlib import Path
from unittest import mock

import use_test_database  # noqa: F401  (must come first)

from fastapi.testclient import TestClient

from auth import rate_limit
from auth.service import create_session, create_user, hash_old_sessions
from db_manager import get_conn
from health_locker import service as locker
from main import app

def make_client(email):
    client = TestClient(app)
    user = create_user("Test Person", email, "correct-password")
    client.cookies.set("ayuva_session_id", create_session(user["user_id"]))
    return client


class Upgrade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TestClient(app):  # runs the startup steps
            pass
        cls.a, cls.b = make_client("a@example.com"), make_client("b@example.com")

    def setUp(self):
        rate_limit._calls.clear()

    # ------------------------------------------------------------ reminders
    REMINDER = {"medicine_name": "Dolo, 650", "amount": "1/2", "unit": "tablet", "frequency": "daily",
                "times": ["20:00", "08:00"], "start_date": "2027-01-04", "end_date": "2027-01-10", "instructions": "After food;\nwith water"}

    def make(self, **changes):
        return self.a.post("/api/reminders", json={**self.REMINDER, **changes})

    def test_reminder_life(self):
        r = self.make()
        self.assertEqual(r.status_code, 201, r.text)
        rid = r.json()["reminder_id"]
        day = lambda d: [x for x in self.a.get(f"/api/reminders/doses?day={d}").json()["doses"] if x["reminder_id"] == rid]
        self.assertEqual([d["time"] for d in day("2027-01-04")], ["08:00", "20:00"])
        self.assertEqual((day("2027-01-03"), day("2027-01-11")), ([], []))
        dose = {"date": "2027-01-04", "time": "08:00", "status": "taken"}
        self.assertEqual(self.a.post(f"/api/reminders/{rid}/doses", json=dose).status_code, 200)
        self.assertEqual([d["status"] for d in day("2027-01-04")], ["taken", None])
        self.assertEqual([d["status"] for d in day("2027-01-05")], [None, None])
        self.a.post(f"/api/reminders/{rid}/doses", json={**dose, "status": None})
        self.assertEqual([d["status"] for d in day("2027-01-04")], [None, None])
        self.assertEqual(self.a.post(f"/api/reminders/{rid}/doses", json={**dose, "time": "09:00"}).status_code, 400)
        # Someone else can't see, change or delete it
        self.assertEqual(self.b.get("/api/reminders").json()["reminders"], [])
        self.assertEqual(self.b.put(f"/api/reminders/{rid}", json=self.REMINDER).status_code, 404)
        self.assertEqual(self.b.post(f"/api/reminders/{rid}/doses", json=dose).status_code, 404)
        self.assertEqual(self.b.delete(f"/api/reminders/{rid}").status_code, 404)
        self.assertEqual(self.a.put(f"/api/reminders/{rid}", json={**self.REMINDER, "is_active": False}).status_code, 200)
        self.assertEqual(day("2027-01-04"), [])
        self.assertEqual(self.a.delete(f"/api/reminders/{rid}").status_code, 204)

    def test_chosen_days(self):
        rid = self.make(frequency="days", days=[2, 0], end_date=None, start_date="2027-01-05").json()["reminder_id"]
        due = [d for d in range(5, 19) if any(x["reminder_id"] == rid for x in
               self.a.get(f"/api/reminders/doses?day=2027-01-{d:02}").json()["doses"])]
        self.assertEqual(due, [6, 11, 13, 18])  # Wednesdays and Mondays

    def test_bad_reminders_rejected(self):
        for bad in ({"times": []}, {"times": ["25:00"]}, {"amount": "0"}, {"amount": "1/0"}, {"amount": "lots"},
                    {"medicine_name": "  "}, {"end_date": "2027-01-01"}, {"frequency": "days", "days": []},
                    {"frequency": "days", "days": [6], "end_date": "2027-01-05"}, {"unit": "spoon"}):
            self.assertEqual(self.make(**bad).status_code, 422, bad)
        self.assertEqual(self.make(frequency="as_needed").json()["times"], [])

    # ------------------------------------------------------------ security
    def test_login_limit(self):
        create_user("Locked", "locked@example.com", "correct-password")
        client = TestClient(app)
        login = lambda pw, email="locked@example.com": client.post("/api/auth/login", json={"email": email, "password": pw})
        for _ in range(4):
            self.assertEqual(login("wrong").status_code, 401)
        self.assertEqual(login("correct-password").status_code, 200)  # a success starts the count again
        for _ in range(5):
            self.assertEqual(login("wrong").status_code, 401)
        blocked = login("correct-password")
        self.assertEqual(blocked.status_code, 429)
        self.assertGreater(int(blocked.headers["retry-after"]), 800)
        self.assertEqual(login("correct-password", "a@example.com").status_code, 200)  # others still can
        with mock.patch.object(rate_limit.time, "time", return_value=rate_limit.time.time() + 901):
            self.assertEqual(login("correct-password").status_code, 200)

    def test_sessions_are_hashed(self):
        client = TestClient(app)
        r = client.post("/api/auth/login", json={"email": "b@example.com", "password": "correct-password"})
        token = r.cookies["ayuva_session_id"]
        self.assertNotIn(token, r.text)
        conn = get_conn()
        stored = {row[0] for row in conn.execute("SELECT session_id FROM user_sessions")}
        self.assertNotIn(token, stored)
        self.assertIn(hashlib.sha256(token.encode()).hexdigest(), stored)
        self.assertEqual(TestClient(app, cookies={"ayuva_session_id": hashlib.sha256(token.encode()).hexdigest()})
                         .get("/api/auth/me").status_code, 401)
        # Sessions from before the upgrade keep working, and are hashed only once
        user_id = conn.execute("SELECT user_id FROM users WHERE email = 'b@example.com'").fetchone()[0]
        conn.execute("INSERT INTO user_sessions VALUES ('old-token', ?, '2026', '2999')", (user_id,))
        conn.execute("PRAGMA user_version = 0")
        conn.commit()
        conn.close()
        hash_old_sessions()
        hash_old_sessions()
        self.assertEqual(TestClient(app, cookies={"ayuva_session_id": "old-token"}).get("/api/auth/me").status_code, 200)

    def test_files_are_encrypted(self):
        content = b"%PDF-1.4 private report"
        def upload():
            r = self.a.post("/api/health-locker/documents", data={"title": "Report", "document_type": "Lab Report"},
                            files={"file": ("hiv test.pdf", content, "application/pdf")})
            self.assertEqual(r.status_code, 201, r.text)
            doc = r.json()["document_id"]
            conn = locker.get_db_connection()
            path = conn.execute("SELECT file_path FROM health_documents WHERE document_id = ?", (doc,)).fetchone()[0]
            conn.close()
            return f"/api/health-locker/documents/{doc}/download", path
        url, path = upload()
        raw = Path(path).read_bytes()
        self.assertNotIn(b"private", raw)
        self.assertNotIn("hiv", path)
        self.assertEqual(self.a.get(url).content, content)
        self.assertEqual(self.b.get(url).status_code, 404)
        # A changed file, or another person's file put in its place, is refused
        _, other = upload()
        for swapped in (raw[:-1] + bytes([raw[-1] ^ 1]), Path(other).read_bytes()):
            Path(path).write_bytes(swapped)
            self.assertEqual(self.a.get(url).status_code, 500)
        # Files from before the upgrade get encrypted
        Path(path).write_bytes(content)
        self.assertEqual(self.a.get(url).content, content)
        self.assertEqual((locker.encrypt_existing_files(), locker.encrypt_existing_files()), (1, 0))
        self.assertNotIn(b"private", Path(path).read_bytes())
        self.assertEqual(self.a.get(url).content, content)

    def test_merged_medicine_opens(self):
        old, kept = (self.a.get(f"/api/medicines/{i}").json() for i in ("AYUVA-000921", "AYUVA-000196"))
        self.assertEqual(old, kept)
        self.assertIn("elemental Iron 100mg", kept["generic_composition"])
        self.assertTrue(kept["uses"] and kept["side_effects"] and kept["precautions"])

    def test_big_photo_refused(self):
        big = b"x" * (10 * 1024 * 1024 + 1)
        self.assertEqual(self.a.post("/identify", files={"file": ("a.jpg", big, "image/jpeg")}).status_code, 413)


if __name__ == "__main__":
    unittest.main()
