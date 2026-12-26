import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from app.violet_v3 import purchase_app


class PurchaseClarificationTests(unittest.TestCase):
    def test_typed_reply_requires_groq_and_only_accepts_known_meanings(self):
        data = {"kind": "musakhan", "reply": "the dish", "groq_enabled": False}
        with TestClient(purchase_app) as client, patch("app.grok_review._complete") as complete:
            self.assertEqual(client.post("/api/clarify", json=data).status_code, 422)
            complete.assert_not_called()
            data["groq_enabled"] = True
            for token, label in [("DISH", "Food"), ("HEATER", "Shopping"), ("unexpected", None)]:
                complete.return_value = token
                self.assertEqual(client.post("/api/clarify", json=data).json()["category"], label)

    def analyze(self, note):
        with TestClient(purchase_app) as client:
            response = client.post("/api/analyze", json={"description": note})
        self.assertEqual(response.status_code, 200)
        return response.json()["results"]

    def test_price_for_both_applies_to_each_purchase(self):
        for note, currency in [("i payed 10 for both coffe and doctor", None),
                               ("I paid $10 for both coffee and doctor", "USD")]:
            rows = self.analyze(note)
            self.assertEqual([(r["model_text"], r["category"], r["amount"], r["currency"]) for r in rows],
                             [("coffee", "Food", 10, currency), ("doctor", "Health", 10, currency)])

    def test_ambiguous_item_preserves_price_and_defers_category(self):
        row, = self.analyze("اشتريت مسخن ب 14 دولار")
        self.assertIsNone(row["category"])
        self.assertEqual((row["amount"], row["currency"]), (14, "USD"))
        self.assertEqual(set(row["clarification"]["options"].values()), {"Food", "Shopping"})

    def test_explicit_meaning_and_clear_items(self):
        for note, categories in [
            ("اشتريت طبق مسخن ب 14 دولار", ["Food"]),
            ("اشتريت مسخن كهربائي ب 14 دولار", ["Shopping"]),
            ("Bought coffee for $4 and a shirt for $16", ["Food", "Shopping"]),
        ]:
            rows = self.analyze(note)
            self.assertEqual([r["category"] for r in rows], categories)
            self.assertTrue(all("clarification" not in row for row in rows))
