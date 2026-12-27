"""
Tests for Nearby Care: the packed list, distances, area search and sign-in.
    python -m unittest discover -s tests -p test_care.py -v
"""
import os
import tempfile
import unittest
from unittest import mock

import use_test_database  # noqa: F401  (must come first)

from fastapi.testclient import TestClient

from auth import rate_limit
from auth.service import create_session, create_user
from care import places
from care.build_data import kind_of, phone_of, without_repeats
from main import app

GACHIBOWLI = {"lat": 17.4436, "lon": 78.3520}


class NearbyCare(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.patch = mock.patch.object(places, "DATABASE", os.path.join(cls.folder.name, "care.db"))
        cls.patch.start()
        with TestClient(app):  # runs the startup steps
            pass
        places.prepare()
        cls.client = TestClient(app)
        cls.client.cookies.set(
            "ayuva_session_id", create_session(create_user("Test Person", "care@example.com", "correct-password")["user_id"]))

    @classmethod
    def tearDownClass(cls):
        cls.patch.stop()
        cls.folder.cleanup()

    def setUp(self):
        rate_limit._calls.clear()

    def nearby(self, **query):
        return self.client.get("/api/care/nearby", params={**GACHIBOWLI, **query})

    def test_places_are_close_and_in_order(self):
        reply = self.nearby().json()
        distances = [p["distance_km"] for p in reply["places"]]
        self.assertGreaterEqual(len(distances), places.ENOUGH)
        self.assertEqual(distances, sorted(distances))
        self.assertLessEqual(distances[-1], reply["radius_km"])
        self.assertEqual({p["kind"] for p in reply["places"]}, {"hospital"})

    def test_searches_wider_where_there_are_few(self):
        leh = self.nearby(lat=34.15, lon=77.57).json()
        self.assertTrue(leh["places"])
        self.assertGreater(leh["radius_km"], self.nearby().json()["radius_km"])

    def test_government_hospitals_only(self):
        found = self.nearby(government=True).json()["places"]
        self.assertTrue(found and all(p["government"] for p in found))

    def test_known_hospital_is_where_it_should_be(self):
        found = self.nearby(lat=17.4239, lon=78.5035).json()["places"]  # Gandhi Hospital, Secunderabad
        self.assertIn("Gandhi Hospital", [p["name"] for p in found if p["distance_km"] <= 0.5])

    def test_distance(self):
        self.assertAlmostEqual(places.distance_km(17.3850, 78.4867, 28.6139, 77.2090), 1255, delta=10)  # Hyderabad to Delhi

    def test_areas_and_pin_codes(self):
        def first(text):
            return self.client.get("/api/care/areas", params={"q": text}).json()["areas"][0]

        self.assertIn("Telangana", first("hyderabad")["inside"])
        for text in ("Kandi, Sangareddy", "kandi sangareddy"):
            self.assertIn("Sangareddy", first(text)["inside"], text)
        pin = first("500032")
        self.assertLess(places.distance_km(pin["lat"], pin["lon"], *GACHIBOWLI.values()), 5)
        for text in ("999999", "zzzzzz", "%%", "a'; drop table areas"):
            self.assertEqual(self.client.get("/api/care/areas", params={"q": text}).json()["areas"], [], text)

    def test_bad_requests_and_sign_in(self):
        for query in ({"lat": 51.5, "lon": 0.1}, {"kind": "spaceship"}, {"lat": "nan"}):
            self.assertEqual(self.nearby(**query).status_code, 422, query)
        self.assertEqual(TestClient(app).get("/api/care/nearby", params=GACHIBOWLI).status_code, 401)

    def test_list_is_made_once_and_again_after_an_update(self):
        made = os.path.getmtime(places.DATABASE)
        places.prepare()
        self.assertEqual(os.path.getmtime(places.DATABASE), made)
        with mock.patch.object(places, "_release", return_value="newer"), mock.patch.object(places, "_rows", return_value=iter(())):
            places.prepare()
            self.assertEqual(places.nearby(17.4, 78.4, "hospital")["places"], [])
        places.prepare()
        self.assertTrue(places.nearby(17.4, 78.4, "hospital")["places"])

    def test_names_decide_the_kind(self):
        for name, kind in [("City Hospital", "hospital"), ("Smile Dental Hospital", "dentist"), ("Sri Ayurvedic Hospital", "ayush"),
                           ("Pet Care Hospital", None), ("Dr A Rao - Surgeon, City Hospital", "clinic"), ("Dr Rao's Hospital", "hospital"),
                           ("Apollo Pharmacy City Hospital Road", "pharmacy"), ("City Hospital Blood Bank", "blood_bank")]:
            self.assertEqual(kind_of(name, "hospital", "hospital"), kind, name)

    def test_phones_and_repeats(self):
        self.assertEqual(phone_of(["+9118605001066"]), "18605001066")
        self.assertEqual(phone_of(["123", "040 2323 1234"[1:]]), "+914023231234")
        self.assertEqual(phone_of(["+919000000000", None or ""]), "")
        base = {"kind": "hospital", "lat": 17.4, "lon": 78.4, "phone": "", "confidence": 0.9, "address": ""}
        found = without_repeats([{**base, "name": "Rao Hospital"}, {**base, "name": "Rao Hospitals", "confidence": 0.6},
                                 {**base, "name": "Sai Hospital"}, {**base, "name": "Rao Hospital", "lat": 17.5}])
        self.assertEqual(sorted(p["name"] for p in found), ["Rao Hospital", "Rao Hospital", "Sai Hospital"])


if __name__ == "__main__":
    unittest.main()
