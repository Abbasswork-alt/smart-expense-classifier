"""Replay the existing PE clarification cutoff and compare prior benchmark IDs."""
import csv
import json
from pathlib import Path
from collections import Counter

from src.violet_v3_models import analyze


def audit():
    with Path("reports/pe_phase1/misses.csv").open(encoding="utf-8-sig") as stream:
        old_errors = {row["id"] for row in csv.DictReader(stream)}
    current_errors = set()
    bins = {"ask": Counter(), "no_score": Counter(), "above_or_equal": Counter()}
    data = Path("data/benchmark/purchase_unseen_v4.txt")
    for line_num, line in enumerate(data.read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.startswith("["):
            expected = line.strip("[]")
        elif line.strip():
            for lang, note in zip(("en", "ar"), line.split("|"), strict=True):
                results = analyze(note.strip(), "purchases")["results"]
                row = results[0] if len(results) == 1 else {}
                score = row.get("score")
                group = ("no_score" if score is None or row.get("clarification") or not row.get("category")
                         else "ask" if score < .75 else "above_or_equal")
                bins[group]["n"] += 1
                if row.get("category") == expected:
                    bins[group]["correct"] += 1
                else:
                    bins[group]["wrong"] += 1
                    current_errors.add(f"{line_num}-{lang}")
    print(json.dumps({"cutoff": .75, "review": bins, "vs_original_475": {
        "corrected": sorted(old_errors - current_errors),
        "regressed": sorted(current_errors - old_errors)}}, indent=2))


if __name__ == "__main__":
    audit()
