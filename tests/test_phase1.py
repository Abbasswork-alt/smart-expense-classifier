import csv
import io
import unittest
from pathlib import Path

from starlette.testclient import TestClient
from app.violet_v3 import app
from src.conversation import extract


class PhaseOne(unittest.TestCase):
    def test_intent_and_payer(self):
        self.assertEqual(extract("عبالي بكرا اشتري تياب للمدرسة"),[])
        self.assertEqual(extract("هيدي قهوة عحساب خيي"),[])
        self.assertEqual(extract("الفطور على حساب رفيقتي"),[])
        self.assertEqual(len(extract("الفطور على حسابي بعشرة دولار")),1)
        self.assertEqual(len(extract("شريت قهوة لخيي عحسابي")),1)
        self.assertEqual(len(extract("عبالي اشتري تلفون بس اشتريت شاحن بخمسة دولار")),1)

    def test_audit_extraction(self):
        for line in Path("experiments/retrain_v2/readiness_cases.txt").read_text(encoding="utf8").splitlines():
            group,gold,note = line.split("|")
            if group=="mixed":
                continue
            expected=[(float(a),c) for _,a,c in (x.split(":") for x in gold.split(",") if x)]
            with self.subTest(note=note):
                results=extract(note)
                self.assertEqual([(p.price.value,p.price.currency) if p.price else None for p in results],expected)
                for p in results:
                    self.assertEqual(p.description,note[p.start:p.end])
                    self.assertTrue(p.start<=p.price.start<p.price.end<=p.end)

    def test_totals(self):
        for note,expected in [
            ("Coffee $2 and lunch $9, total $11",[2,9]),
            ("Coffee $2; lunch $9; total: $11",[2,9]),
            ("3 tickets at $6 each, total $18",[18]),
            ("قهوة 2 دولار وتكسي 4 دولار، المجموع 6 دولار",[2,4]),
            ("Coffee $2; Coffee $2",[2]),
            ("Coffee $2; another coffee $2",[2,2]),
            ("Coffee $2; bus $2",[2,2]),
            ("Pizza $8 and paid $8",[8]),
            ("I bought lunch for $7 and paid for parking $2",[7,2]),
            ("I bought coffee for $5; I got a refund of $3",[5]),
            ("Dinner $30, my share was $12",[12]),
            ("قهوة بدولارين وسرفيس بخمسة دولار",[2,5]),
        ]:
            with self.subTest(note=note):
                self.assertEqual([r.price.value if r.price else None for r in extract(note)],expected)
        self.assertTrue(extract("Coffee $2; Coffee $2")[0].warning)
        self.assertTrue(extract("Tea $2 and lunch $3, total $8")[0].warning)

    def test_default(self):
        with TestClient(app) as client:
            for note in ("???","😄","$45","1234","free of charge","zzzzzzzzzzzzz"):
                with self.subTest(note=note):
                    data=client.post("/api/analyze",json={"description":note}).json()
                    self.assertEqual(data["mode"],"purchases")
                    self.assertEqual(data["results"],[])
            report=client.post("/api/analyze",json={"description":"coffee $4"}).json()
            self.assertEqual(report["results"][0]["category"],"Food")
            self.assertIn('data-mode="purchases" aria-pressed="true"',client.get("/").text)
            self.assertIn('mode: "purchases"',client.get("/static/workspace.js").text)

    def test_batch(self):
        with TestClient(app) as client:
            raw="id,note\n1,coffee $3\n2,got a refund\n3,taxi $4; coffee $2\n4,😀\n"
            result=client.post("/api/batch?column=1",content=raw).json()
            rows=list(csv.DictReader(io.StringIO(result["csv"].lstrip("\ufeff"))))
            self.assertEqual([r["predicted_category"] for r in rows],["Food","","",""])
            self.assertEqual(client.post("/api/batch?column=1&mode=unified",content=raw).status_code,200)
            self.assertEqual(client.post("/api/batch?column=1&mode=bad",content=raw).status_code,422)
