"""Unified serving decisions, preserving the feature-recognition guard."""
import csv
import io
import json
from pathlib import Path

from src.language_predict import load_language

POLICY = Path(__file__).resolve().parents[1] / "reports/expense_audit/review_policy.json"


def decisions(texts, threshold):
    model = load_language("unified")
    for offset in range(0, len(texts), 512):
        batch = texts[offset:offset + 512]
        cleaned = [t if isinstance(t, str) else "" for t in batch]
        features = model.named_steps["features"].transform(cleaned)
        probabilities = model.named_steps["classifier"].predict_proba(features)
        for t, size, scores in zip(cleaned, features.getnnz(axis=1), probabilities):
            if not size or not t.strip():
                yield ("", None, "Needs review", "Blank description" if not t.strip() else "No recognized words")
                continue
            i = scores.argmax()
            confidence = float(scores[i])
            status, reason = review(confidence, threshold)
            yield str(model.classes_[i]), confidence, status, reason


def review(confidence, threshold):
    if confidence < threshold:
        return "Needs review", f"Confidence below {threshold:.0%}"
    return "Accepted", ""


def serving_threshold():
    return json.loads(POLICY.read_text())["threshold"]


def read_csv(data):
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    if not header:
        raise ValueError("CSV needs a header row.")
    rows = []
    for row in reader:
        if len(row) > len(header):
            raise ValueError(f"More values than columns on line {reader.line_num}.")
        rows.append(row + [""] * (len(header) - len(row)))
    return header, rows


def classify_csv(header, rows, column, *, predictor=None):
    names = list(header)
    for base in ("predicted_category", "confidence", "review_status", "review_reason"):
        name = base
        i = 2
        while name in names:
            name = f"{base}_{i}"
            i += 1
        names.append(name)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(names)
    preview = []
    texts = [r[column] for r in rows]
    predictions = predictor(texts) if predictor else decisions(texts, serving_threshold())
    for row, result in zip(rows, predictions, strict=True):
        full = [*row, *result]
        writer.writerow(full)
        if len(preview) < 50:
            preview.append(full)
    return stream.getvalue().encode("utf-8-sig"), names, preview

