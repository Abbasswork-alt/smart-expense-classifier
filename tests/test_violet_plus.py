import unittest
from unittest.mock import patch
from starlette.testclient import TestClient

from app.violet_v3 import app, purchase_app
from src.plus_parser import extract
from src.violet_v3_models import analyze


class PlusTests(unittest.TestCase):
    def check_note(self, note, expected):
        results = analyze(note, "plus")["results"]
        self.assertEqual([(p["category"],p["amount"],p["currency"]) for p in results], expected)
        for p in results:
            self.assertEqual(note[p["start"]:p["end"]],p["description"])
            if p["amount_span"]:
                a,b = p["amount_span"]
                self.assertTrue(p["start"] <= a < b <= p["end"])
                self.assertTrue(note[a:b].strip())

    def test_context(self):
        self.check_note("رحت عالمستشفى واشتريت قهوة ب٣ دولار", [("Food",3,"USD")])
        self.check_note("اليوم بعد ما طلعت من المكتب رحت عالصيدلية واشتريت شامبو ب 7 دولار",
                        [("Shopping",7,"USD")])
        self.check_note("coffee table $20; coffee $2", [("Shopping",20,"USD"),("Food",2,"USD")])

    def test_contrast_and_prices(self):
        self.check_note("ما ركبت تاكسي بـ8$ بس دفعت دولارين للباص", [("Transport",2,"USD")])
        self.check_note("دفعت 15$ غدا، لا قصدي 12$ و 5$ parking",
                        [("Food",12,"USD"),("Transport",5,"USD")])
        self.check_note("تمن العشا ٤٠ دولار وحصتي ١٠ دولار", [("Food",10,"USD")])
        self.check_note("هل دفعت ١٠ دولار؟", [])
        self.check_note("دَفَعْتُ ٢٥٬٠٠٠ ليرة عَالقَهْوَة", [("Food",25000,"LBP")])
        self.assertFalse(extract("ـــ"))

    def test_multilingual(self):
        self.check_note("Today دفعت 20$ for groceries و 10$ عالبنزين وبعدين paid 15$ for medicine",
                        [("Food",20,"USD"),("Transport",10,"USD"),("Health",15,"USD")])
        self.check_note("marra jebet 2ahwe b3$ w taxi b5$", [("Food",3,"USD"),("Transport",5,"USD")])
        self.check_note("دفعت $7 حق coffee و$9 لل taxi", [("Food",7,"USD"),("Transport",9,"USD")])

    def test_opt_in_and_local(self):
        payload = {"mode":"plus","description":"قهوة بـ٣$","grok_review":True}
        with TestClient(app) as client, patch("app.violet_v3.review_note") as review:
            self.assertIn('hidden data-mode="plus"',client.get("/").text)
            self.assertEqual(client.post("/api/analyze",json=payload).json()["results"][0]["category"],"Food")
            review.assert_not_called()
            self.assertEqual(client.post("/api/analyze",json={"description":"coffee"}).json()["mode"],"purchases")
        with TestClient(purchase_app) as client:
            self.assertEqual(client.post("/api/analyze",json=payload).status_code,400)
