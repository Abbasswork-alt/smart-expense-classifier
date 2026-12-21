"""Replay the deployed Purchase ensemble for the December Phase 1 error review."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from threadpoolctl import threadpool_limits
from src.violet_v3_models import analyze, purchase_result


DATA = Path("data/benchmark")
MODEL = Path("models/retrain_v2/purchases.joblib")
OUT = Path("reports/pe_phase1")


def replay():
    category_file = DATA / "purchase_unseen_v4.txt"
    complete_files = [DATA / "phase1_fresh.txt", DATA / "phase1_followup.txt"]
    hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in [MODEL, category_file, *complete_files]}
    misses = []
    counts = Counter()
    for line_number, line in enumerate(category_file.read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.startswith("["):
            gold = line.strip("[]")
        elif line.strip():
            for lang, note in zip(("en", "ar"), line.split("|"), strict=True):
                note = note.strip()
                rows = analyze(note, "purchases")["results"]
                counts[lang + "_total"] += 1
                counts["one_row"] += len(rows) == 1
                if [r["category"] for r in rows] == [gold]:
                    counts[lang + "_correct"] += 1
                    continue
                misses.append(dict(id=f"{line_number}-{lang}", language=lang, expected=gold,
                                   predicted=" | ".join(r["category"] for r in rows), note=note,
                                   model_text=" | ".join(r["model_text"] for r in rows),
                                   raw_note_prediction=purchase_result(note)["category"]))

    complete = {}
    for path in complete_files:
        errors = []
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        for line in lines:
            group, labels, note = line.split("|")
            expected = [[cat, float(amount), currency] for cat, amount, currency in
                        (label.split(":") for label in labels.split(",") if label)]
            actual = [[r["category"], r["amount"], r["currency"]]
                      for r in analyze(note, "purchases")["results"]]
            if expected != actual:
                errors.append(dict(group=group, note=note, expected=expected, actual=actual))
        complete[path.name] = dict(total=len(lines), correct=len(lines)-len(errors), errors=errors)

    # Reviewer-selected verbatim spans, keyed by benchmark line and language.
    spans = dict(line.split("|", 1) for line in (OUT / "review_spans.txt").read_text(
        encoding="utf-8").splitlines())
    if set(spans) != {row["id"] for row in misses}:
        raise ValueError("Misses differ from the reviewed checkpoint; review the spans again.")
    for row in misses:
        span = spans[row["id"]]
        assert span in row["note"], row["id"]
        probe = purchase_result(span)["category"]
        if row["id"] == "145-ar":
            cause = "Ambiguous label"
        elif row["id"] in {"179-en", "212-en", "221-en"}:
            cause = "Lost purchase wording"
        elif probe == row["expected"]:
            cause = "Misleading surrounding wording"
        else:
            cause = "Weak item classification"
        row.update(reviewed_span=span, span_prediction=probe, primary_cause=cause)

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "misses.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=["id", "language", "expected", "predicted",
                                                    "note", "model_text", "raw_note_prediction",
                                                    "reviewed_span", "span_prediction", "primary_cause"])
        writer.writeheader()
        writer.writerows(misses)
    (OUT / "baseline.json").write_text(json.dumps(dict(sha256=hashes, category=counts,
        complete=complete), indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    with threadpool_limits(1):
        replay()
