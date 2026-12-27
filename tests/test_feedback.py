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

    def test_learning_notes_consent_retry_and_isolation(self):
        from app.feedback import database
        from contextlib import closing

        note = {"id": "1"*32, "kind": "note", "text": "Check shared taxi fares.", "consent": True}
        def send(**changes):
            return self.client.post("/api/learning-notes", json={**note, **changes})
        self.assertEqual(send(consent=False).status_code, 422)
        self.assertEqual(send(kind="expense").status_code, 422)
        self.assertEqual(send().json(), {"saved": True})
        self.assertEqual(send().json(), {"saved": True})
        self.assertEqual(send(text="Different message").status_code, 422)
        with closing(database()) as db:
            self.assertEqual(db.execute("SELECT kind,text FROM learning_notes").fetchall(),
                             [("note", note["text"])])
        self.assertEqual(self.client.get("/api/feedback").json()["items"], {})

    def test_review_decisions_gate_training_and_preserve_browser_isolation(self):
        from app.feedback import database
        from contextlib import closing

        note = dict(id="2"*32, text="Coffee grinder belongs in Shopping.", kind="correction", consent=True)
        self.client.post("/api/learning-notes", json=note).raise_for_status()
        url = "/api/learning-review"
        self.assertEqual(self.client.get(url).json()["notes"][0]["status"], "pending")
        with TestClient(app, headers={"X-Violet-Profile": "b"*64}) as other:
            self.assertEqual(other.get(url).json()["notes"], [])
            self.assertEqual(other.post(url, json=dict(id=note["id"], status="approved")).status_code, 422)
        for state in ("approved", "approved", "rejected", "pending"):
            self.client.post(url, json=dict(id=note["id"], status=state)).raise_for_status()
            self.assertEqual(self.client.get(url).json()["notes"][0]["status"], state)
            with closing(database()) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM approved_learning_notes").fetchone()[0],
                                 int(state == "approved"))

    def test_low_confidence_capture_and_approval_gate(self):
        from tempfile import TemporaryDirectory
        import joblib

        label_url, compare_url = "/api/clarification-labels", "/api/learning-comparison"
        body = dict(id="c"*32, text="Coffee grinder and a bus ride", item="coffee grinder",
                    model_text="coffee grinder", mode="purchases", predicted="Food",
                    confidence=.7499, corrected="Shopping")
        def decide(state):
            return self.client.post("/api/learning-review",
                                    json=dict(id=body["id"], corrected=body["corrected"], status=state))
        def compare():
            return self.client.post(compare_url, json={}).json()
        with TemporaryDirectory(dir="tmp") as folder, patch.dict(os.environ,
                VIOLET_FEEDBACK_DB=str(Path(folder)/"private.sqlite3")):
            self.assertEqual(self.client.post(label_url, json={**body, "confidence": .75}).status_code, 422)
            self.client.post(label_url, json=body).raise_for_status()
            self.client.post(label_url, json=body).raise_for_status()
            self.assertFalse(compare()["trained"])
            decide("rejected").raise_for_status()
            self.assertFalse(compare()["trained"])
            decide("approved").raise_for_status()
            self.client.post(label_url, json={**body, "id": "d"*32, "corrected": "Food"}).raise_for_status()
            self.client.post("/api/learning-notes", json=dict(id="e"*32, kind="note", text="A note", consent=True))
            self.client.post("/api/learning-review", json=dict(id="e"*32, status="approved")).raise_for_status()
            report = compare()
            self.assertEqual((report["approved"], report["used"], report["tested"]), (1, 1, 560))
            model, heads = joblib.load(next((Path(folder)/"learning_candidates").glob("*.joblib")))
            self.assertEqual(len(heads[1].predict(model.transform(["coffee grinder"]))), 1)
            self.client.post(label_url, json={**body, "corrected": "Other"}).raise_for_status()
            self.assertEqual(decide("approved").status_code, 422)
            self.assertFalse(compare()["trained"])
            with TestClient(app, headers={"X-Violet-Profile":"b"*64}) as other:
                self.assertFalse(other.post(compare_url, json={}).json()["trained"])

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
