"""Safety tests for the scanner: it must refuse rather than name a wrong medicine."""
import sqlite3
import unittest

from db_manager import DB_PATH
from label_matcher import LabelMatcher, load_extra_ingredients


class LabelMatcherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        conn = sqlite3.connect(DB_PATH)
        cls.rows = conn.execute(
            "SELECT medicine_id, brand_name, product_name, generic_composition, manufacturer FROM medicines"
        ).fetchall()
        conn.close()
        cls.extra = load_extra_ingredients()
        cls.matcher = LabelMatcher([r[:4] for r in cls.rows], cls.extra)

    def read(self, *texts):
        return self.matcher.match(list(texts))

    def test_every_perfect_label_is_right_or_refused(self):
        signature = {m.medicine_id: m.signature for m in self.matcher.medicines}
        matched = 0
        for medicine_id, _, product, composition, maker in self.rows:
            result = self.read(f"{product}\n{composition}\n{maker}")
            if result.status == "match":
                matched += 1
                self.assertEqual(signature[result.candidates[0].medicine_id], signature[medicine_id], product)
        self.assertGreater(matched / len(self.rows), 0.85)

    def test_combination_is_not_the_single_drug(self):
        result = self.read("Pan-D Capsule\nPantoprazole 40mg + Domperidone 30mg SR")
        self.assertEqual((result.status, result.candidates[0].product_name), ("match", "Pan-D Capsule"))

    def test_unread_second_ingredient_is_refused(self):
        self.assertNotEqual(self.read("Pan-D Capsule\nPantoprazole 40mg").status, "match")

    def test_extra_ingredient_is_refused(self):
        self.assertNotEqual(self.read("Dolo 650\nParacetamol 650mg\nCaffeine 50mg").status, "match")

    def test_wrong_strength_is_refused(self):
        self.assertNotEqual(self.read("Dolo 650\nParacetamol 500mg").status, "match")

    def test_broken_decimal_is_not_a_whole_number(self):
        self.assertNotEqual(self.read("Concor Cor 1.2 5 Tablet\nBisoprolol Fumarate 1.2 5mg").status, "match")

    def test_unknown_medicine_and_empty_photo(self):
        self.assertEqual(self.read("Zzyxoril 90\nQwertamide 90mg").status, "no_match")
        self.assertEqual(self.read("", "  ").status, "no_match")


if __name__ == "__main__":
    unittest.main()
