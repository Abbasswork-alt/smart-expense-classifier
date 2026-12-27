"""Regression checks for Violet's multilingual dictation route."""
from io import BytesIO
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import wave

from starlette.testclient import TestClient

from app.violet_v3 import app, purchase_app


def recording(sample):
    stream = BytesIO()
    with wave.open(stream, "wb") as output:
        output.setparams((1, 2, 16000, 0, "NONE", ""))
        output.writeframes(sample * 16000)
    return stream.getvalue()


class DictationTests(unittest.TestCase):
    @patch("app.violet_v3.small_available", return_value=True)
    def test_mixed_option_in_both_apps(self, available):
        for studio in (app, purchase_app):
            page = TestClient(studio).get("/").text
            self.assertIn('data-local-languages="en ar mixed"', page)
            self.assertIn('<option value="mixed">EN + عربي</option>', page)

    @patch("app.speech.small_available", return_value=True)
    @patch("app.speech.recognizer")
    def test_language_routing(self, recognizer, available):
        client = TestClient(app)
        engine = recognizer.return_value
        engine.transcribe.return_value = ([SimpleNamespace(text=" first "), SimpleNamespace(text="second")], None)
        for mode, language in (("en", "en"), ("ar", "ar"), ("mixed", "ar")):
            response = client.post("/api/dictate?language=" + mode, content=recording(b"\x00\x10"))
            self.assertEqual(response.json(), {"text": "first second"})
            options = engine.transcribe.call_args.kwargs
            self.assertEqual(options["language"], language)
            self.assertEqual(options["task"], "transcribe")
            if mode == "mixed":
                self.assertIn("دولار", options["initial_prompt"])
                self.assertIn("shopping", options["initial_prompt"])

    def test_silence_and_invalid_input(self):
        client = TestClient(app)
        url = "/api/dictate?language=mixed"
        self.assertEqual(client.post(url, content=recording(b"\x00\x00")).json(), {"text": ""})
        self.assertEqual(client.post(url, content=b"bad").status_code, 422)
        self.assertEqual(client.post("/api/dictate?language=unknown").status_code, 400)
