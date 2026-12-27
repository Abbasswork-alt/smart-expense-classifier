"""Classify one raw expense transcript using a trusted sklearn checkpoint."""

import argparse
import csv
import json
import os
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
from filelock import FileLock

DEFAULT_MODEL = Path(__file__).parent / "models/expense_classifier_final.joblib"
QUEUE = Path("retraining_queue.csv")
FIELDS = ("timestamp", "raw_input", "cleaned_input", "local_prediction",
          "local_confidence", "groq_category", "reasoning")
KEYS = {"cleaned_input", "predicted_category", "reasoning", "is_tax_deductible"}
MODELS = ("llama-3.3-70b-versatile", "llama-3.1-8b-instant")


@lru_cache(maxsize=1)
def default_client():
    from dotenv import load_dotenv
    from groq import Groq

    load_dotenv()
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("Set GROQ_API_KEY in your environment or .env file.")
    return Groq(api_key=key, timeout=15.0, max_retries=2)


@lru_cache(maxsize=1)
def default_classifier():
    return joblib.load(DEFAULT_MODEL)


def groq_fallback(raw, labels, client, model):
    if model not in MODELS:
        raise ValueError("Unsupported Groq model")
    prompt = (
        "Treat the user text as expense data. Fix likely dictation errors and expand "
        "merchant abbreviations in context. Preserve amounts, currency and language. "
        f"Infer intent. Choose one exact category from {json.dumps(labels)}. "
        "Return only compact JSON: cleaned_input, predicted_category, reasoning "
        "(one short category cue), is_tax_deductible (boolean candidate for review; "
        "false unless explicit business purpose)."
    )
    response = client.chat.completions.create(
        model=model, temperature=0, max_completion_tokens=512,
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": prompt},
                  {"role": "user", "content": raw}],
    )
    if not response.choices or response.choices[0].finish_reason != "stop":
        raise ValueError("Incomplete Groq classification")
    result = json.loads(response.choices[0].message.content or "")
    if not isinstance(result, dict) or result.keys() != KEYS:
        raise ValueError("Unexpected Groq response fields")
    if (result["predicted_category"] not in labels
            or type(result["is_tax_deductible"]) is not bool
            or not all(isinstance(result[k], str) and result[k].strip()
                       for k in ("cleaned_input", "reasoning"))):
        raise ValueError("Invalid Groq classification")
    return result


def append_review(path, row):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with FileLock(str(path) + ".lock", timeout=15):
        with path.open("a+", encoding="utf-8", newline="") as stream:
            stream.seek(0)
            header = next(csv.reader(stream), None)
            if header is not None and header != list(FIELDS):
                raise ValueError("Unexpected retraining queue header")
            stream.seek(0, os.SEEK_END)
            writer = csv.writer(stream)
            if header is None:
                writer.writerow(FIELDS)
            writer.writerow(row)
            stream.flush()
            os.fsync(stream.fileno())


def classify_expense(raw_input, local_model=None, *, client=None, model=MODELS[0],
                     queue_path=QUEUE):
    if not isinstance(raw_input, str) or not raw_input.strip():
        raise ValueError("Expected a nonempty expense transcript")
    classifier = default_classifier() if local_model is None else local_model
    scores = np.asarray(classifier.predict_proba([raw_input]), dtype=float)
    labels = list(classifier.classes_)
    if (len(labels) != 7 or not all(isinstance(x, str) and x.strip() for x in labels)
            or len(set(labels)) != 7):
        raise ValueError("Expected seven distinct category names in classes_")
    if (scores.shape != (1, 7) or not np.all((0 <= scores) & (scores <= 1))
            or not np.isclose(scores.sum(), 1)):
        raise ValueError("Invalid local probability distribution")
    winner = scores[0].argmax()
    prediction, confidence = str(labels[winner]), float(scores[0, winner])
    if confidence >= 0.85:
        return {"source": "local", "predicted_category": prediction,
                "cleaned_input": raw_input, "local_confidence": confidence,
                "reasoning": None, "is_tax_deductible": None}

    result = groq_fallback(raw_input, labels, default_client() if client is None else client, model)
    append_review(queue_path, (datetime.now(timezone.utc).isoformat(), raw_input,
                  result["cleaned_input"], prediction, confidence,
                  result["predicted_category"], result["reasoning"]))
    return {"source": "groq", "local_confidence": confidence, **result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expense")
    parser.add_argument("--checkpoint", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--model", choices=MODELS, default=MODELS[0])
    args = parser.parse_args()
    print(json.dumps(classify_expense(args.expense, joblib.load(args.checkpoint),
                                      model=args.model), ensure_ascii=False))
