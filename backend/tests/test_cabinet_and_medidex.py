"""
Tests for the medicine cabinet, the MediDex filter and the list of same medicines. Runs on a temporary database.
    python -m unittest discover -s tests -p test_cabinet_and_medidex.py -v
"""
import unittest

import use_test_database  # noqa: F401  (must come first)

from fastapi.testclient import TestClient

from auth import rate_limit
from auth.service import create_session, create_user
from cabinet import service
from db_manager import get_conn
from main import app, composition_key, form_kind

PUBLIC = TestClient(app)


class Cabinet(unittest.TestCase):
    count = 0

    def setUp(self):
        rate_limit._calls.clear()
        service.init_cabinet_db()
        self.a, self.b = self.person(), self.person()

    def person(self):
        Cabinet.count += 1
        user = create_user("Test Person", f"cabinet{Cabinet.count}@example.com", "secret-pass")
        return TestClient(app, headers={"X-Session-ID": create_session(user["user_id"])})

    def items(self, api):
        return api.get("/api/cabinet").json()["items"]

    def test_add_change_and_remove(self):
        medicine = PUBLIC.get("/api/medicines?kind=tablet&limit=1").json()["medicines"][0]
        self.assertEqual(self.a.post("/api/cabinet", json={"medicine_id": medicine["medicine_id"], "name": "x"}).status_code, 201)
        item = self.items(self.a)[0]
        self.assertEqual(item["name"], medicine["product_name"])
        self.assertEqual(item["dosage_form"], medicine["dosage_form"])
        change = {"medicine_id": medicine["medicine_id"], "name": "x", "expires": "2027-03", "left": 9.5, "per_day": 2, "counted_on": "2026-12-27"}
        self.assertEqual(self.a.put(f"/api/cabinet/{item['item_id']}", json=change).status_code, 200)
        item = self.items(self.a)[0]
        self.assertEqual((item["expires"], item["left"], item["per_day"]), ("2027-03", 9.5, 2))
        self.assertEqual(self.a.delete(f"/api/cabinet/{item['item_id']}").status_code, 204)
        self.assertEqual(self.items(self.a), [])

    def test_others_cannot_see_or_change_it(self):
        self.a.post("/api/cabinet", json={"name": "Home remedy"})
        item = self.items(self.a)[0]
        self.assertEqual(self.items(self.b), [])
        self.assertEqual(self.b.put(f"/api/cabinet/{item['item_id']}", json={"name": "y"}).status_code, 404)
        self.assertEqual(self.b.delete(f"/api/cabinet/{item['item_id']}").status_code, 404)
        self.b.delete("/api/cabinet")
        self.assertEqual(self.items(self.a)[0]["name"], "Home remedy")
        self.assertEqual(PUBLIC.get("/api/cabinet").status_code, 401)

    def test_it_is_stored_encrypted(self):
        self.a.post("/api/cabinet", json={"name": "Secretmycin"})
        conn = get_conn()
        self.assertFalse(any(b"Secretmycin" in row[0] for row in conn.execute("SELECT body FROM cabinet_items")))
        conn.close()

    def test_wrong_values(self):
        for bad in ({"name": ""}, {"name": "x", "expires": "2027-13"}, {"name": "x", "left": -1, "counted_on": "2026-12-27"},
                    {"name": "x", "left": 5}, {"name": "x", "per_day": 0}, {"name": "x", "color": "red"}):
            self.assertEqual(self.a.post("/api/cabinet", json=bad).status_code, 422, bad)
        self.assertEqual(self.a.post("/api/cabinet", json={"medicine_id": "none", "name": "x"}).status_code, 404)

    def test_a_full_cabinet(self):
        for i in range(service.MOST):
            self.a.post("/api/cabinet", json={"name": f"Medicine {i}"})
        self.assertEqual(self.a.post("/api/cabinet", json={"name": "One more"}).status_code, 400)
        self.assertEqual(self.a.delete("/api/cabinet").status_code, 204)
        self.assertEqual(self.items(self.a), [])


class MediDex(unittest.TestCase):
    def test_the_kinds_add_up(self):
        def total(query):
            return PUBLIC.get(f"/api/medicines?limit=1{query}").json()["total"]
        kinds = ["tablet", "capsule", "liquid", "drops", "skin", "inhaler", "injection", "other"]
        self.assertEqual(sum(total(f"&kind={kind}") for kind in kinds), total(""))
        self.assertLess(total("&kind=liquid&search=paracetamol"), total("&search=paracetamol"))
        self.assertEqual(PUBLIC.get("/api/medicines?kind=spoon").status_code, 422)

    def test_kinds(self):
        for form, kind in {"Eye Drops": "drops", "Dry Powder Inhalation Capsule (DPI)": "inhaler", "Topical Gel": "skin", "Oral Syrup": "liquid",
                           "Soft Gelatin Capsule": "capsule", "Mouth Dissolving Tablet": "tablet", "Granules": "other", "Mouthwash / Oral Rinse": "liquid", "Foaming Face Wash": "skin", None: "other"}.items():
            self.assertEqual(form_kind(form), kind)

    def test_same_medicines(self):
        self.assertEqual(composition_key("Paracetamol 325 mg + Aceclofenac 100mg"), composition_key("Aceclofenac 100mg + Paracetamol 325mg"))
        self.assertNotEqual(composition_key("Paracetamol 500mg"), composition_key("Paracetamol 650mg"))
        one = next(m for m in PUBLIC.get("/api/medicines?search=Paracetamol 650mg&kind=tablet&limit=50").json()["medicines"]
                   if m["generic_composition"] == "Paracetamol 650mg")
        same = PUBLIC.get(f"/api/medicines/{one['medicine_id']}/same").json()["medicines"]
        self.assertGreater(len(same), 3)
        for other in same:
            self.assertEqual(composition_key(other["generic_composition"]), composition_key(one["generic_composition"]))
            self.assertEqual(other["dosage_form"].lower(), one["dosage_form"].lower())
            self.assertNotEqual(other["medicine_id"], one["medicine_id"])
        self.assertEqual(PUBLIC.get("/api/medicines/none/same").status_code, 404)


if __name__ == "__main__":
    unittest.main()
