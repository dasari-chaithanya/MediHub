"""
Tests for the health profile, the emergency card, allergy warnings and the emergency guides.
    python -m unittest discover -s tests -p test_health_profile.py -v
"""
import os
import sqlite3
import tempfile
import unittest
from datetime import date
from unittest import mock

import use_test_database  # noqa: F401  (must come first)

from fastapi.testclient import TestClient

from auth import rate_limit
from auth.service import create_session, create_user
from db_manager import get_conn
from emergency.guides import all_guides
from health_profile import card, service
from main import app
from medicine_safety import allergies, checker, store
from medicine_safety.doses import init_dose_log_db
from reminders.service import init_reminders_db

FULL = {
    "date_of_birth": "2005-06-15", "height_cm": 170, "weight_kg": 62.5, "blood_group": "B+",
    "allergies": ["Penicillin", "Peanuts"], "conditions": ["asthma"], "other_conditions": ["Migraine"],
    "medicines": ["Dolo 650"], "contacts": [{"name": "Amma", "relation": "mother", "phone": "+91 98765 43210"}],
}


def setUpModule():
    global _folder, _patch, lists
    _folder = tempfile.TemporaryDirectory()
    _patch = mock.patch.object(store, "DATABASE", os.path.join(_folder.name, "safety.db"))
    _patch.start()
    lists = store.connect()


def tearDownModule():
    lists.close()
    _patch.stop()
    _folder.cleanup()


class ApiTest(unittest.TestCase):
    count = 0

    def setUp(self):
        rate_limit._calls.clear()
        for init in (service.init_health_profile_db, init_dose_log_db, init_reminders_db):
            init()
        self.user, self.api = self.person("Test Person")

    def person(self, name):
        ApiTest.count += 1
        user = create_user(name, f"profile{ApiTest.count}@example.com", "secret-pass")
        return user, TestClient(app, headers={"X-Session-ID": create_session(user["user_id"])})

    def save(self, **changes):
        reply = self.api.put("/api/health-profile", json={**FULL, **changes})
        self.assertEqual(reply.status_code, 200, reply.text)
        return reply.json()


class ProfileTest(ApiTest):
    def test_needs_sign_in(self):
        for path in ("", "/card"):
            self.assertEqual(TestClient(app).get(f"/api/health-profile{path}").status_code, 401)

    def test_empty_then_saved_then_deleted(self):
        self.assertIsNone(self.api.get("/api/health-profile").json()["profile"])
        self.save()
        saved = self.api.get("/api/health-profile").json()["profile"]
        self.assertEqual({k: saved[k] for k in FULL}, FULL)
        self.assertEqual(self.api.delete("/api/health-profile").status_code, 204)
        self.assertIsNone(self.api.get("/api/health-profile").json()["profile"])

    def test_others_cannot_see_it(self):
        self.save()
        self.assertIsNone(self.person("Someone Else")[1].get("/api/health-profile").json()["profile"])

    def test_encrypted_in_the_database(self):
        self.save()
        conn = get_conn()
        body = conn.execute("SELECT body FROM health_profiles WHERE user_id = ?", (self.user["user_id"],)).fetchone()[0]
        conn.close()
        for text in (b"Penicillin", b"98765", b"2005"):
            self.assertNotIn(text, body)

    def test_moved_to_another_person_cannot_be_opened(self):
        self.save()
        other, api = self.person("Someone Else")
        conn = get_conn()
        conn.execute("INSERT INTO health_profiles SELECT ?, updated_at, body FROM health_profiles WHERE user_id = ?",
                     (other["user_id"], self.user["user_id"]))
        conn.commit()
        conn.close()
        self.assertEqual(api.get("/api/health-profile").status_code, 500)

    def test_deleted_with_the_account(self):
        self.save()
        conn = get_conn()
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("DELETE FROM users WHERE user_id = ?", (self.user["user_id"],))
        left = conn.execute("SELECT COUNT(*) FROM health_profiles WHERE user_id = ?", (self.user["user_id"],)).fetchone()[0]
        conn.rollback()
        conn.close()
        self.assertEqual(left, 0)

    def test_wrong_values(self):
        for wrong in (
            {"date_of_birth": "2999-01-01"}, {"date_of_birth": "1850-01-01"}, {"height_cm": 5}, {"weight_kg": 0},
            {"blood_group": "C+"}, {"conditions": ["cough"]}, {"allergies": ["x" * 61]}, {"allergies": ["Dust"] * 21},
            {"no_known_allergies": True}, {"allergies": [""]}, {"extra": 1},
            {"contacts": [{"name": "Amma", "phone": "12"}]}, {"contacts": [{"name": "Amma", "phone": "call me"}]},
        ):
            with self.subTest(wrong):
                self.assertEqual(self.api.put("/api/health-profile", json={**FULL, **wrong}).status_code, 422)

    def test_a_line_break_cannot_add_a_line_to_the_card(self):
        self.save(allergies=["Dust\nBlood group: O-"])
        self.assertEqual(self.api.get("/api/health-profile").json()["profile"]["allergies"], ["Dust Blood group: O-"])

    def test_age(self):
        self.assertEqual(service.age_on(date(2026, 6, 14), "2005-06-15"), 20)
        self.assertEqual(service.age_on(date(2026, 6, 15), "2005-06-15"), 21)
        self.assertEqual(service.age_on(date(2026, 3, 1), "2008-02-29"), 18)


class CardTest(ApiTest):
    def test_needs_a_profile(self):
        self.assertEqual(self.api.get("/api/health-profile/card").status_code, 404)

    def test_what_is_on_it(self):
        self.save()
        reply = self.api.get("/api/health-profile/card").json()
        lines = {line["label"]: line["text"] for line in reply["lines"]}
        self.assertEqual(lines["Name"], "Test Person")
        self.assertTrue(lines["Blood group"].startswith("B+"))
        self.assertEqual(lines["ALLERGIES"], "Penicillin, Peanuts")
        self.assertEqual(lines["Conditions"], "Asthma, Migraine")
        self.assertEqual(lines["Call"], "Amma (mother) +91 98765 43210")
        self.assertTrue(reply["qr_svg"].startswith("<svg"))

    def test_no_allergies_only_when_the_person_said_so(self):
        self.save(allergies=[])
        self.assertNotIn("none known", str(self.api.get("/api/health-profile/card").json()["lines"]))
        self.save(allergies=[], no_known_allergies=True)
        self.assertIn("none known", str(self.api.get("/api/health-profile/card").json()["lines"]))

    def test_hidden_parts_are_not_in_the_code(self):
        self.save(hidden_on_card=["conditions", "call", "born", "allergies"])
        with mock.patch.object(card, "qr_svg", return_value="<svg/>") as qr:
            self.api.get("/api/health-profile/card")
        for hidden in ("Asthma", "98765", "2005", "Penicillin"):
            self.assertNotIn(hidden, qr.call_args.args[0])

    def test_too_much_text(self):
        self.save(other_conditions=["x" * 60] * 10)
        reply = self.api.get("/api/health-profile/card").json()
        self.assertIsNone(reply["qr_svg"])
        self.assertIn("too much", reply["problem"])

    def test_works_without_the_qr_maker(self):
        self.save()
        with mock.patch.dict("sys.modules", {"segno": None}):
            reply = self.api.get("/api/health-profile/card").json()
        self.assertIn("pip install segno", reply["problem"])
        self.assertTrue(reply["lines"])


class AllergyTest(unittest.TestCase):
    def found(self, allergy, *medicines):
        result = allergies.check(lists, [checker.by_name(lists, m) for m in medicines], [allergy])
        return [(w["how"], w["ingredient"]) for w in result["warnings"]], result["not_checked"]

    def test_same_ingredient(self):
        self.assertEqual(self.found("paracetamol", "Dolo 650")[0][0][0], "same")
        self.assertEqual(self.found("Allergic to ibuprofen tablets", "ibuprofen 400mg")[0][0][0], "same")

    def test_family(self):
        for allergy, medicine, how in (
            ("Penicillin", "amoxicillin 500mg", "family"), ("amoxicillin", "ampicillin 500mg", "family"),
            ("penicillin", "cefixime 200mg", "related"), ("Sulfa drugs", "sulfamethoxazole 400mg", "family"),
            ("sulpha", "sulfamethoxazole 400mg", "family"), ("aspirin", "diclofenac sodium 50mg", "family"),
            ("painkillers", "ibuprofen 400mg", "family"), ("azithromycin", "clarithromycin 250mg", "family"),
        ):
            with self.subTest(allergy=allergy, medicine=medicine):
                self.assertEqual([w[0] for w in self.found(allergy, medicine)[0]], [how])

    def test_a_brand_as_the_allergy(self):
        self.assertEqual(self.found("Combiflam", "ibuprofen 400mg"), ([("same", "ibuprofen")], []))

    def test_no_false_family(self):
        for allergy, medicine in (("penicillin", "Dolo 650"), ("sulfa", "ferrous sulfate 200mg"), ("sulfa", "magnesium sulphate"),
                                  ("aspirin", "Dolo 650")):
            with self.subTest(allergy=allergy, medicine=medicine):
                self.assertEqual(self.found(allergy, medicine), ([], []))

    def test_not_recognised_is_said(self):
        self.assertEqual(self.found("Peanuts", "Dolo 650"), ([], ["Peanuts"]))
        self.assertEqual(self.found("penicilin", "amoxicillin 500mg"), ([], ["penicilin"]))


class SafetyWithProfileTest(ApiTest):
    def check(self, *names):
        return self.api.post("/api/medicine-safety/check", json={"medicines": [{"name": n} for n in names]}).json()["allergies"]

    def ask(self, name, amount=1):
        return self.api.post("/api/medicine-safety/can-i-take-it", json={
            "medicine": {"name": name}, "amount": amount, "has_risk": False, "log_is_complete": True}).json()

    def test_check_without_a_profile(self):
        self.assertEqual(self.check("amoxicillin 500mg"), {"recorded": False, "warnings": [], "not_checked": []})

    def test_check_with_allergies(self):
        self.save()
        found = self.check("amoxicillin 500mg", "Dolo 650")
        self.assertTrue(found["recorded"])
        self.assertEqual([(w["medicine"], w["allergy"]) for w in found["warnings"]], [("amoxicillin 500mg", "Penicillin")])
        self.assertEqual(found["not_checked"], ["Peanuts"])

    def test_healthy_adult_is_not_stopped(self):
        self.save(allergies=[], conditions=[])
        self.assertEqual(self.ask("paracetamol 500mg")["answer"], "label_allows")

    def test_profile_stops_even_when_nothing_is_ticked(self):
        this_year = date.today().year
        for change, words in (({"weight_kg": 45}, "less than 50 kg"), ({"date_of_birth": f"{this_year - 10}-01-01"}, "Under 18"),
                              ({"conditions": ["liver"]}, "Liver disease")):
            with self.subTest(change):
                self.save(**{"allergies": [], "conditions": [], **change})
                reply = self.ask("paracetamol 500mg")
                self.assertEqual(reply["answer"], "ask")
                self.assertIn(words, reply["problems"][0]["text"])

    def test_allergy_is_the_strictest_answer(self):
        self.save(allergies=["aspirin"], conditions=[])
        reply = self.ask("ibuprofen 400mg", amount=4)
        self.assertEqual(reply["answer"], "allergy")
        self.assertIsNone(reply["wait_until"])
        self.assertIn("too_much", [p["answer"] for p in reply["problems"]])


class GuidesTest(unittest.TestCase):
    def test_open_and_complete(self):
        guides = TestClient(app).get("/api/emergency/guides").json()["guides"]
        self.assertEqual(len(guides), 14)
        self.assertEqual(len({g["topic"] for g in guides}), 14)
        for guide in guides:
            with self.subTest(guide["topic"]):
                self.assertTrue(guide["steps"] and guide["sources"])
                self.assertTrue(all(s["url"] is None or s["url"].startswith("https://") for s in guide["sources"]))
                self.assertNotIn("999", " ".join(guide["steps"]))


if __name__ == "__main__":
    unittest.main()
