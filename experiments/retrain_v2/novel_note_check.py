"""Paired purchase-row evaluation of two new dish aliases."""
import csv
import re
from pathlib import Path
from unittest.mock import patch

from threadpoolctl import threadpool_limits
from src import violet_v3_models as violet
from .local_spelling import CASES, correct_purchase_text, prediction
from .pe_item_pilot import authored, benchmarks


def run():
    with Path("reports/purchase_vocabulary.csv").open(encoding="utf-8-sig") as stream:
        catalog = list(csv.DictReader(stream))
    assert all(row["model_after"] == row["catalog_labels"] for row in catalog)
    words = set(re.findall(r"\w+", " ".join(row["item"] for row in catalog)))
    with Path("data/purchase_novel_notes.tsv").open(encoding="utf8") as stream:
        cases = list(csv.DictReader(stream, delimiter="\t"))
    aliases = violet.purchase_aliases()
    first_pass = {k: v for k, v in aliases.items() if k not in {"ravioli", "عكااز", "cardigan", "برياني"}}
    baseline = {k: v for k, v in first_pass.items() if k not in {"gnocchi", "مقلوبة"}}
    for case in cases:
        assert case["target"] not in words, case
        with patch.object(violet, "purchase_aliases", return_value=baseline):
            case["before"] = prediction(case["note"])
        with patch.object(violet, "purchase_aliases", return_value=first_pass):
            case["first_pass"] = prediction(case["note"])
        case["after"] = prediction(case["note"])
    with Path("reports/purchase_novel_notes.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=cases[0].keys())
        writer.writeheader()
        writer.writerows(cases)
    categories, complete = benchmarks()
    notes = [r[2] for r in categories] + [r[1] for r in complete] + [r[2] for r in authored("development")]
    items = [p.model_text for note in notes for p in violet.extract(note)]
    for start in range(0, len(items), 128):
        batch = items[start:start + 128]
        scores = list(violet.purchase_predictions(batch))
        with patch.object(violet, "purchase_aliases", return_value=baseline):
            assert scores == list(violet.purchase_predictions(batch))
    for _, text, gold in CASES:
        assert prediction(text) == prediction(correct_purchase_text(text)) == gold
    print(f"Verified {len(catalog)} catalog forms, {len(notes)} earlier notes and {len(CASES)} spelling cases.")


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
