"""Run python -m experiments.retrain_v2.local_spelling from the project root."""
import csv
from pathlib import Path

from threadpoolctl import threadpool_limits

from src.purchase_spelling import correct_purchase_text
from src.violet_v3_models import analyze


# Gold row order, categories, amounts and currencies set before inference.
CASES = [
    ("en", "Bought coffe for $4", "Food:4:USD"),
    ("en", "Bought a shrit for $14", "Shopping:14:USD"),
    ("en", "Paid $9 for a taxii", "Transport:9:USD"),
    ("en", "Bought medicne for $8", "Health:8:USD"),
    ("en", "Bought a shirt at coffe for $14", "Shopping:14:USD"),
    ("en", "Bought coffee for $4 and a shirt for $14", "Food:4:USD|Shopping:14:USD"),
    ("ar", "اشتريت قهوه ب 4 دولار", "Food:4:USD"),
    ("ar", "اشتريت قميصص ب 14 دولار", "Shopping:14:USD"),
    ("ar", "دفعت 9 دولار تاكسيي", "Transport:9:USD"),
    ("ar", "اشتريت دوااء ب 8 دولار", "Health:8:USD"),
    ("ar", "اشتريت قميص ب 14 دولار", "Shopping:14:USD"),
    ("mixed", "اشتريت sandwch ب 6 دولار", "Food:6:USD"),
    ("mixed", "اشتريت shrit ب 14 دولار", "Shopping:14:USD"),
    ("mixed", "paid $9 for تاكسيي", "Transport:9:USD"),
    ("mixed", "اشتريت medcine ب 8 دولار", "Health:8:USD"),
    ("mixed", "اشتريت coffee ب 4 دولار", "Food:4:USD"),
]


def prediction(note):
    rows = analyze(note, "purchases")["results"]
    return "|".join(f"{r['category']}:{r['amount']}:{r['currency']}" for r in rows)


if __name__ == "__main__":
    path = Path("reports/local_spelling_pilot.csv")
    with path.open("w", newline="", encoding="utf-8-sig") as stream, threadpool_limits(1):
        writer = csv.writer(stream)
        writer.writerow(["language", "note", "corrected", "expected", "baseline", "pilot"])
        for language, note, expected in CASES:
            corrected = correct_purchase_text(note)
            writer.writerow([language, note, corrected, expected, prediction(note), prediction(corrected)])
