"""
Tests for the medicine safety check: ingredients, clashes, shared brand names and dose timing.
    python -m unittest discover -s tests -p test_medicine_safety.py -v
"""
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import use_test_database  # noqa: F401  (must come first)

from fastapi.testclient import TestClient

from auth import rate_limit
from auth.service import create_session, create_user
from db_manager import get_conn
from main import app
from medicine_safety import checker, doses, store
from medicine_safety.doses import Taken, decide
from medicine_safety.ingredients import OTHER_NAMES, find_drug, ingredients_of

NOW = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)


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


def names(*typed):
    return [checker.by_name(lists, name) for name in typed]


class Ingredients(unittest.TestCase):
    def test_the_plain_drug_is_picked_not_a_variant(self):
        for name in ("Gabapentin", "Esomeprazole", "Omeprazole", "Cyclosporine", "Salicylic Acid", "Iron", "Warfarin"):
            self.assertEqual(find_drug(lists, name)["name"].lower(), name.lower())

    def test_indian_names_are_known(self):
        for typed, drug in {"Paracetamol": "Acetaminophen", "Thyroxine Sodium": "Levothyroxine", "Vitamin D3": "Cholecalciferol",
                            "Metoprolol Succinate": "Metoprolol", "Amoxycillin": "Amoxicillin"}.items():
            found = find_drug(lists, typed)
            self.assertIsNotNone(found, typed)
            self.assertEqual(found["name"], drug)

    def test_every_other_name_leads_to_a_drug(self):
        self.assertEqual([n for n in OTHER_NAMES if not find_drug(lists, n)], [])

    def test_a_similar_spelling_is_never_guessed(self):
        for name in ("Domperidone", "Aceclofenac", "Ibuprofin", "sodium", ""):
            self.assertIsNone(find_drug(lists, name), name)

    def test_names_and_amounts_are_split(self):
        found = ingredients_of(lists, "Amoxicillin (as Trihydrate) 500mg + Clavulanic Acid (as Potassium + Salt) 125mg")
        self.assertEqual([(i.name, i.amount_mg) for i in found], [("Amoxicillin", 500), ("Clavulanic Acid", 125)])

    def test_eye_drops_use_the_eye_form(self):
        drops = ingredients_of(lists, "Timolol Maleate 0.5%", "Eye Drops")[0]
        self.assertNotEqual(drops.drug_id, ingredients_of(lists, "Timolol Maleate 10mg", "Tablet")[0].drug_id)
        self.assertFalse(drops.outside_only)


class Clashes(unittest.TestCase):
    def clash(self, *typed):
        return {frozenset(c["ingredients"]): c["severity"] for c in checker.compare(lists, names(*typed))["clashes"]}

    def test_known_dangerous_pairs(self):
        for a, b in (("Warfarin", "Ibuprofen"), ("Sildenafil", "Nitroglycerin"), ("Methotrexate", "Trimethoprim"),
                     ("Simvastatin", "Clarithromycin"), ("Telmisartan", "Spironolactone")):
            self.assertEqual(self.clash(a, b), {frozenset((a, b)): "Major"})

    def test_order_does_not_matter(self):
        self.assertEqual(self.clash("Warfarin", "Ibuprofen"), self.clash("Ibuprofen", "Warfarin"))

    def test_worst_comes_first(self):
        found = checker.compare(lists, names("Paracetamol", "Warfarin", "Ibuprofen"))["clashes"]
        ranks = [checker.SEVERITIES.index(c["severity"]) for c in found]
        self.assertEqual(ranks, sorted(ranks))

    def test_one_product_does_not_clash_with_itself(self):
        self.assertEqual(checker.compare(lists, names("Combiflam")), {"same_ingredient": [], "clashes": []})

    def test_same_ingredient_in_two_brands(self):
        found = checker.compare(lists, names("Dolo 650", "Combiflam", "Crocin 650"))["same_ingredient"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["names"], ["Paracetamol"])
        self.assertEqual(sorted(found[0]["medicines"]), ["Combiflam", "Crocin 650", "Dolo 650"])

    def test_two_forms_of_one_drug_count_as_the_same(self):
        self.assertEqual(checker.compare(lists, names("Omeprazole", "Esomeprazole"))["same_ingredient"][0]["names"],
                         ["Omeprazole", "Esomeprazole"])

    def test_what_is_not_covered_is_said(self):
        result = checker.check(lists, names("Domperidone 10mg", "Zerodol-P", "Some new medicine"))
        self.assertEqual([m["ingredients"] for m in result["medicines"]], [[], ["Aceclofenac", "Paracetamol"], []])
        self.assertEqual(result["medicines"][1]["not_covered"], ["Aceclofenac"])


class SharedNames(unittest.TestCase):
    def others(self, name):
        medicine = checker.by_name(lists, name)
        return {o["ingredient"] for o in checker.same_name(lists, name, medicine.ingredients)}

    def test_one_name_two_drugs(self):
        self.assertEqual(self.others("Loratop 10mg"), {"Loratadine", "Lorazepam"})

    def test_the_medicine_itself_is_left_out(self):
        self.assertEqual(self.others("Olmax 20 Tablet"), {"Omeprazole"})

    def test_ordinary_names_have_no_warning(self):
        for name in ("Dolo 650", "Combiflam", "Ibuprofen 400mg"):
            self.assertEqual(self.others(name), set(), name)


class DoseTiming(unittest.TestCase):
    def ask(self, name, amount=1, taken=(), risk=False, complete=True):
        """taken: (name, tablets, hours ago)"""
        history = []
        for taken_name, count, hours in taken:
            medicine = checker.by_name(lists, taken_name)
            history.append(Taken(taken_name, NOW - timedelta(hours=hours), doses._amounts(medicine, count, "tablet"), medicine))
        return decide(lists, checker.by_name(lists, name), amount, history, NOW, risk, complete)

    def test_first_dose(self):
        self.assertEqual(self.ask("Dolo 650"), {"answer": "label_allows", "wait_until": None, "problems": []})

    def test_the_gap_is_exact(self):
        early = self.ask("Dolo 650", taken=[("Dolo 650", 1, 3.99)])
        self.assertEqual((early["answer"], early["wait_until"]), ("too_early", "2026-12-27T12:00:36Z"))
        self.assertEqual(self.ask("Dolo 650", taken=[("Dolo 650", 1, 4)])["answer"], "label_allows")

    def test_ibuprofen_needs_six_hours(self):
        self.assertEqual(self.ask("Brufen 400", taken=[("Brufen 400", 1, 5)])["answer"], "too_early")
        self.assertEqual(self.ask("Brufen 400", taken=[("Brufen 400", 1, 6)])["answer"], "label_allows")

    def test_another_brand_counts(self):
        self.assertEqual(self.ask("Dolo 650", taken=[("Crocin 650", 1, 2)])["answer"], "too_early")
        self.assertEqual(self.ask("Brufen 400", taken=[("Combiflam", 1, 2)])["answer"], "too_early")

    def test_daily_limit_and_when_it_ends(self):
        six = [("Dolo 650", 1, h) for h in (4, 8, 12, 16, 20, 23)]  # 3,900 mg
        result = self.ask("Dolo 650", taken=six)
        self.assertEqual((result["answer"], result["wait_until"]), ("daily_limit", "2026-12-27T13:00:00Z"))
        self.assertEqual(self.ask("Dolo 650", taken=six[:5])["answer"], "label_allows")

    def test_exactly_the_limit_is_allowed(self):
        self.assertEqual(self.ask("Brufen 400", taken=[("Brufen 400", 1, h) for h in (7, 14)])["answer"], "label_allows")
        self.assertEqual(self.ask("Brufen 400", taken=[("Brufen 400", 1, h) for h in (7, 14, 21)])["answer"], "daily_limit")

    def test_a_dose_24_hours_ago_no_longer_counts(self):
        self.assertEqual(self.ask("Brufen 400", taken=[("Brufen 400", 1, h) for h in (8, 16, 24)])["answer"], "label_allows")

    def test_too_much_at_once_has_no_waiting_time(self):
        result = self.ask("Dolo 650", amount=2, taken=[("Dolo 650", 1, 1)])
        self.assertEqual((result["answer"], result["wait_until"]), ("too_much", None))

    def test_several_days_in_a_row(self):
        self.assertEqual(self.ask("Dolo 650", taken=[("Dolo 650", 1, h) for h in (10, 34, 58)])["answer"], "ask")
        self.assertEqual(self.ask("Dolo 650", taken=[("Dolo 650", 1, h) for h in (10, 58)])["answer"], "label_allows")

    def test_a_health_risk_is_never_allowed(self):
        self.assertEqual(self.ask("Dolo 650", risk=True)["answer"], "ask")

    def test_an_unfinished_log_is_never_allowed(self):
        self.assertEqual(self.ask("Dolo 650", complete=False)["answer"], "not_enough")

    def test_an_unknown_medicine_today_is_never_allowed(self):
        self.assertEqual(self.ask("Dolo 650", taken=[("Some new medicine", 1, 10)])["answer"], "not_enough")
        self.assertEqual(self.ask("Some new medicine")["answer"], "not_enough")
        self.assertEqual(self.ask("Ibuprofen")["answer"], "not_enough")  # no strength

    def test_other_ingredients_are_never_allowed(self):
        for name in ("Warfarin 5mg", "Zerodol-P", "Sinarest New", "Ultracet"):
            self.assertEqual(self.ask(name)["answer"], "ask", name)

    def test_slow_release_is_never_allowed(self):
        self.assertEqual(self.ask("Paracetamol 650mg SR")["answer"], "ask")

    def test_a_clash_with_something_taken_today(self):
        result = self.ask("Brufen 400", taken=[("Warfarin 5mg", 1, 10)])
        self.assertEqual(result["answer"], "ask")
        self.assertIn("Warfarin", result["problems"][0]["text"])

    def test_every_problem_is_listed_strictest_first(self):
        result = self.ask("Dolo 650", taken=[("Dolo 650", 1, 1)], risk=True, complete=False)
        self.assertEqual([p["answer"] for p in result["problems"]], ["too_early", "ask", "not_enough"])

    def test_syrup_is_not_counted_in_tablets(self):
        self.assertEqual(self.ask("Dolo 250 Suspension")["answer"], "not_enough")


class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TestClient(app):  # runs the startup steps
            pass
        cls.clients = []
        for email in ("safe1@example.com", "safe2@example.com"):
            user = create_user("Test Person", email, "correct-password")
            client = TestClient(app)
            client.cookies.set("ayuva_session_id", create_session(user["user_id"]))
            cls.clients.append(client)
        cls.client, cls.other = cls.clients

    def setUp(self):
        rate_limit._calls.clear()
        conn = get_conn()
        conn.execute("DELETE FROM dose_log")
        conn.execute("DELETE FROM reminders")
        conn.commit()
        conn.close()

    def ask(self, client=None, name="Dolo 650", **changes):
        body = {"medicine": {"name": name}, "amount": 1, "has_risk": False, "log_is_complete": True, **changes}
        return (client or self.client).post("/api/medicine-safety/can-i-take-it", json=body)

    def take(self, name="Dolo 650", hours=1.0, amount=1):
        at = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        return self.client.post("/api/medicine-safety/doses", json={"medicine": {"name": name}, "amount": amount, "taken_at": at})

    def test_sign_in_is_needed(self):
        self.assertEqual(TestClient(app).get("/api/medicine-safety/doses").status_code, 401)
        self.assertEqual(TestClient(app).post("/api/medicine-safety/check", json={"medicines": [{"name": "x"}]}).status_code, 401)

    def test_check(self):
        reply = self.client.post("/api/medicine-safety/check", json={"medicines": [{"name": "Warfarin 5mg"}, {"name": "Combiflam"}]})
        self.assertEqual(reply.status_code, 200)
        self.assertEqual(reply.json()["clashes"][0]["severity"], "Major")
        self.assertEqual(self.client.post("/api/medicine-safety/check", json={"medicines": [{"medicine_id": "nope"}]}).status_code, 404)
        self.assertEqual(self.client.post("/api/medicine-safety/check", json={"medicines": [{}]}).status_code, 422)

    def test_a_logged_dose_changes_the_answer_only_for_its_owner(self):
        self.assertEqual(self.ask().json()["answer"], "label_allows")
        dose_id = self.take().json()["dose_id"]
        self.assertEqual(self.ask().json()["answer"], "too_early")
        self.assertEqual(self.ask(self.other).json()["answer"], "label_allows")
        self.assertEqual(self.other.delete(f"/api/medicine-safety/doses/{dose_id}").status_code, 404)
        self.assertEqual(self.other.get("/api/medicine-safety/doses").json(), {"doses": []})
        self.assertEqual(self.client.delete(f"/api/medicine-safety/doses/{dose_id}").status_code, 204)
        self.assertEqual(self.ask().json()["answer"], "label_allows")

    def test_a_dose_ticked_in_reminders_counts(self):
        today = datetime.now().date().isoformat()
        reminder = self.client.post("/api/reminders", json={
            "medicine_name": "Crocin 650", "amount": "1", "unit": "tablet", "frequency": "daily", "times": ["08:00"],
            "start_date": today}).json()
        self.client.post(f"/api/reminders/{reminder['reminder_id']}/doses", json={"date": today, "time": "08:00", "status": "taken"})
        self.assertEqual(self.ask().json()["answer"], "too_early")
        self.assertTrue(self.client.get("/api/medicine-safety/doses").json()["doses"][0]["from_reminder"])

    def test_wrong_times_and_amounts(self):
        self.assertEqual(self.take(hours=-1).status_code, 400)
        self.assertEqual(self.take(hours=24 * 5).status_code, 400)
        self.assertEqual(self.take(amount=0).status_code, 422)
        self.assertEqual(self.ask(amount=-1).status_code, 422)


if __name__ == "__main__":
    unittest.main()
