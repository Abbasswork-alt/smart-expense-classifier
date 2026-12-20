import unittest
from starlette.testclient import TestClient
from app.violet_v3 import app
from src.category_cues import cue


class CueTests(unittest.TestCase):
    def test_meal_context(self):
        self.assertEqual(cue("locksmith over lunch"), "Other")
        self.assertEqual(cue("وقت الغدا ركنة"), "Transport")
        self.assertIsNone(cue("a payment during dinner"))
        self.assertEqual(cue("lunch"), "Food")

    def test_ambiguity(self):
        for text in ("gas bill", "patrol", "stationary", "ticket", "phone charger and pizza",
                     "not a taxi", "repair of jeans", "refund for headphones"):
            self.assertIsNone(cue(text), text)

    def test_all_classes(self):
        for label, text in {"Shopping":"دفاتر", "Other":"نسخة مفتاح", "Transport":"taxi",
                            "Food":"mana2ish", "Health":"bandages", "Entertainment":"netflix",
                            "Bills":"internet plan"}.items():
            self.assertEqual(cue(text), label)

    def test_api(self):
        with TestClient(app) as client:
            response = client.post("/api/analyze", json={"mode":"bilingual",
                "description":"I paid 12 USD for jeans and 4 USD for a taxi"})
            self.assertEqual(response.status_code, 200)
            results = response.json()["results"]
            self.assertEqual([(r["category"],r["amount"]) for r in results],
                             [("Shopping",12),("Transport",4)])
            for r in results:
                self.assertEqual(r["review"]["status"],"Needs review")
                self.assertIsNone(r["score"])
