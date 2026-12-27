"""Handwritten regression examples, separate from generated data and validation."""
import unittest

from starlette.testclient import TestClient

from app.violet_v3 import app
from src.conversation import extract
from src.violet_v3_models import purchase_segments


class ConversationTests(unittest.TestCase):
    def test_payment_details_preserve_subject(self):
        for note, expected in [
            ("The airport bus took cash only so I paid in notes", "The airport bus"),
            ("Our electricity bill doubled so I paid my half early", "Our electricity bill doubled"),
            ("The broadband provider took the first payment today", "The broadband provider"),
            ("Our gym took the final installment yesterday", "Our gym"),
        ]:
            with self.subTest(note=note):
                item, = extract(note)
                self.assertEqual(item.model_text, expected)
        self.assertIn("jacket", extract("The shop took cash for a jacket")[0].model_text)
        self.assertIn("lunch", extract("Yesterday I paid my share for lunch")[0].model_text)

    def test_subject_before_payment(self):
        self.assertEqual(extract("Streaming service took its fee yesterday")[0].model_text,
                         "Streaming service")
        self.assertIn("gloves", extract("Found gloves so I bought them")[0].model_text)
        self.assertEqual(extract("Yesterday I bought bread")[0].model_text, "bread")

    def test_payment_details_and_context(self):
        for note in ("Ordered lunch and paid by card", "طلبت شاي ودفعت كاش",
                     "They charged separately for water", "Renewed PlayStation Plus today"):
            self.assertEqual(purchase_segments(note), [note])
        self.check_amounts("سندويشة بمية وثلاثين", [(130, None)])
        self.check_amounts("ركبت باص ودفعت ميتين", [(200, None)])
        self.assertEqual(extract("Bought a rain jacket for a mountain trip")[0].model_text,
                         "a rain jacket")
        self.assertEqual(len(extract("اشتريت تياب ودفعت فاتورة النت")), 2)

    def check_amounts(self, text, expected):
        rows = extract(text)
        self.assertEqual([(p.price.value, p.price.currency) if p.price else None for p in rows], expected)
        for p in rows:
            self.assertEqual(text[p.start:p.end], p.description)
            if p.price:
                self.assertTrue(p.start <= p.price.start < p.price.end <= p.end)
        return rows

    def test_mixed_priced_and_unpriced_purchase_clauses(self):
        text = ("I ordered pizza yesterday for 5 dollars. I got a cup of coffee before work. "
                "And I went shopping for books that cost me around 30 dollars")
        rows = self.check_amounts(text, [(5, "USD"), None, (30, "USD")])
        self.assertEqual([row.description for row in rows], text.replace(". And ", ". ").split(". "))
        self.assertEqual(rows[-1].model_text, "books")
        for separator, action in [(". And we ", "ordered"), (" and ", "shopped for"),
                                  (", and I ", "went shopping for")]:
            with self.subTest(separator=separator, action=action):
                rows = self.check_amounts("I bought tea" + separator + action + " gloves for $12",
                                          [None, (12, "USD")])
                self.assertEqual([row.model_text for row in rows], ["tea", "gloves"])
        self.check_amounts("I bought tea. And I paid $3 by card", [(3, "USD")])
        self.check_amounts("I went shopping for bread and milk for $4", [(4, "USD")])

    def test_waw_and_unstated_currency(self):
        rows = self.check_amounts("دفعت عشرة عالبنزين وخمسة عالقهوة وعشرين عالنت",
                                  [(10, None), (5, None), (20, None)])
        self.assertTrue(all(row.warning for row in rows))

    def test_mixed_money_and_scales(self):
        self.check_amounts("دفعت ٢٥٠ ألف ليرة عالسرفيس و ٣ دولارات عالقهوة و$2.50 parking",
                           [(250000, "LBP"), (3, "USD"), (2.5, "USD")])
        self.check_amounts("دفعت ١٬٢٥٠٬٠٠٠ ليرة للموتور و 10 USD عالـ wifi",
                           [(1250000, "LBP"), (10, "USD")])

    def test_compound_number_and_conjunction(self):
        self.check_amounts("دفعت خمسة وعشرين دولار على البنزين وعشرة دولار عالنت",
                           [(25, "USD"), (10, "USD")])
        self.check_amounts("bread and milk for $4 and coffee for $3", [(4, "USD"), (3, "USD")])
        self.assertEqual(len(extract("اشتريت بندورة وخيار")), 1)
        self.assertEqual(len(extract("اشتريت قهوة وبنزين ودواء")), 3)

    def test_asr_no_punctuation(self):
        for text in ("قهوة ٣ دولار تاكسي ٥ دولار نت ٢٠ دولار", "دفعت ٣ دولار قهوة ٥ دولار تاكسي ٢٠ دولار نت"):
            self.check_amounts(text, [(3, "USD"), (5, "USD"), (20, "USD")])

    def test_dont_classify_unspent_money(self):
        for text in ("ما دفعت شي", "بكرا رح اشتري تلفون", "ما اشتريت ولا شي بالمول",
                     "My friend paid for dinner", "I didn't pay for the shoes", "I cancelled the order"):
            with self.subTest(text=text):
                self.assertEqual(extract(text), [])
        rows = self.check_amounts("ما طلبت pizza بس اشتريت دوا بخمسة دولار", [(5, "USD")])
        self.assertNotIn("pizza", rows[0].model_text)
        self.check_amounts("ما دفعت شي غير خمسة دولار عالقهوة", [(5, "USD")])

    def test_corrections_and_shares(self):
        rows = self.check_amounts("I paid twenty dollars for lunch, sorry, I mean fifteen dollars, and another five for parking.",
                                  [(15, "USD"), (5, None)])
        self.assertEqual(rows[0].resolution, "correction")
        rows = self.check_amounts("دفعنا 30 dollars عالـ dinner وحصتي كانت 10 dollars", [(10, "USD")])
        self.assertEqual(rows[0].resolution, "personal_share")
        self.assertEqual(rows[0].model_text, "dinner")
        self.check_amounts("دفعت 10 دولار على الغدا لا قصدي 12 دولار و5 عالقهوة", [(12, "USD"), (5, None)])

    def test_repeated_category(self):
        self.check_amounts("I bought coffee for $3, lunch for $12 and dinner for $20.",
                           [(3, "USD"), (12, "USD"), (20, "USD")])

    def test_unresolved_amounts(self):
        rows = self.check_amounts("The lunch receipt says $20 or $22", [None])
        self.assertTrue(rows[0].warning)

    def test_existing_separators(self):
        self.assertEqual(purchase_segments("Paid for groceries; then I took a taxi\nاشتريت شاحن"),
                         ["Paid for groceries", "I took a taxi", "اشتريت شاحن"])
        self.assertEqual(purchase_segments("Bought groceries, took a taxi, and purchased headphones"),
                         ["Bought groceries", "took a taxi", "purchased headphones"])
        self.assertEqual(purchase_segments("قهوة Food\nScores and review status"), ["قهوة"])
        self.assertEqual(purchase_segments("Coffee before work , and payed for netflix\tShopping\nScores"),
                         ["Coffee before work", "payed for netflix"])


class ConversationApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def post(self, text, mode="multiple"):
        return self.client.post("/api/analyze", json={"mode": mode, "description": text})

    def test_lebanese(self):
        response = self.post("دفعت عشرة عالبنزين وخمسة عالقهوة وعشرين عالنت")
        self.assertEqual(response.status_code, 200)
        rows = response.json()["results"]
        self.assertEqual([row["category"] for row in rows], ["Transport", "Food", "Bills"])
        self.assertTrue(all(row["review"]["status"] == "Needs review" for row in rows))

    def test_mixed(self):
        text = "دفعت 10 دولار بنزين واشتريت coffee بخمسة دولار ودفعت اشتراك الموتور 50 دولار"
        rows = self.post(text).json()["results"]
        self.assertEqual([(r["category"], r["amount"]) for r in rows],
                         [("Transport", 10), ("Food", 5), ("Bills", 50)])
        for row in rows:
            self.assertEqual(text[row["start"]:row["end"]], row["description"])

    def test_single_with_context(self):
        text = ("Today after finishing university I went to see my friend at the hospital "
                "and while waiting for him I bought a coffee for five dollars.")
        row, = self.post(text).json()["results"]
        self.assertEqual((row["category"], row["amount"]), ("Food", 5))
        self.assertNotIn("hospital", row["model_text"])

    def test_empty_negative_and_single_mode(self):
        self.assertEqual(self.post(" ").status_code, 422)
        self.assertEqual(self.post("a"*1001).status_code, 422)
        self.assertEqual(self.post("ما صرفت شي").json()["results"], [])
        result = self.post("paid for coffee and took a taxi", "unified").json()
        self.assertEqual(len(result["results"]), 1)
        self.assertNotIn("amount", result["results"][0])


if __name__ == "__main__":
    unittest.main()
