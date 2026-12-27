import os
from pathlib import Path
import uuid
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from app.violet_v3 import app, purchase_app


class FeedbackTests(unittest.TestCase):
    def setUp(self):
        path = Path("tmp") / (uuid.uuid4().hex + ".sqlite3")
        self.addCleanup(path.unlink, missing_ok=True)
        env = patch.dict(os.environ, VIOLET_FEEDBACK_DB=str(path))
        env.start()
        self.addCleanup(env.stop)
        self.headers = {"X-Violet-Profile": "a"*64}
        self.client = TestClient(app, headers=self.headers)
        self.addCleanup(self.client.close)
        self.data = dict(item="coffee", original="Food", category="Shopping", consent=True)

    def save(self, **changes):
        return self.client.post("/api/feedback", json={**self.data, **changes})

    def test_validation(self):
        self.assertEqual(TestClient(app).get("/api/feedback").status_code, 401)
        for changes in [dict(consent=False), dict(category="Unknown"), dict(item=" "),
                        dict(item="x"*501), dict(original=[])]:
            self.assertEqual(self.save(**changes).status_code, 422)
        self.assertEqual(self.client.get("/api/feedback").json()["items"], {})

    def test_real_repeat_and_isolation(self):
        def predict(client):
            r = client.post("/api/analyze", json={"description":"coffee for $5 and taxi for $8"})
            self.assertEqual(r.status_code, 200)
            return r.json()["results"]
        original = predict(self.client)
        self.assertEqual(len(original), 2)
        self.assertEqual(self.save(item=original[0]["model_text"]).status_code, 200)
        with TestClient(purchase_app, headers=self.headers) as fresh:
            after = predict(fresh)
            self.assertEqual(after[0]["category"], "Shopping")
            self.assertEqual(after[0]["original_category"], "Food")
            self.assertEqual(after[0]["amount"], 5)
            self.assertEqual(after[1], original[1])
        with TestClient(app, headers={"X-Violet-Profile":"b"*64}) as other:
            self.assertEqual(predict(other), original)
        self.client.request("DELETE", "/api/feedback", json={"all":True})
        self.assertEqual(predict(self.client), original)

    def test_update_forget_and_suggestion(self):
        self.save(item="ELECTRIC coffee grinder black")
        self.save(item="electric coffee grinder white")
        with patch("app.violet_v3.analyze", return_value={"results":[
                dict(model_text="electric coffee grinder", category="Food")]}):
            row = self.client.post("/api/analyze", json={}).json()["results"][0]
            self.assertEqual(row["suggested_category"], "Shopping")
            self.assertEqual(row["category"], "Food")
        self.save(item="اشتراك المولد", category="Other")
        items = self.save(item=" اشتراك  المولد ", category="Bills").json()["items"]
        self.assertEqual(len(items), 3)
        self.assertEqual(items["اشتراك المولد"], "Bills")
        r = self.client.request("DELETE", "/api/feedback", json={"item":"اشتراك المولد"})
        self.assertEqual(len(r.json()["items"]), 2)
