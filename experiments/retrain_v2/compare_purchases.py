"""Compare checkpoints using the same held-out API extraction results."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import joblib
from threadpoolctl import threadpool_limits

from .unseen import OUT, CLASSES, LANGUAGES, MODEL, sha


def compare(previous, version="v3"):
    folder = OUT / f"unseen_{version}"
    report = json.loads((folder / "summary.json").read_text())
    if report["model_sha256"] != sha(MODEL):
        raise ValueError(f"Run unseen --version {version} for the current checkpoint first")
    with (folder / "predictions.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    baseline = Counter()
    vector, heads = joblib.load(previous)
    singles = [r for r in rows if int(r["count"]) == 1]
    with threadpool_limits(1):
        x = vector.transform([r["model_text"] for r in singles])
        scores = sum(head.predict_proba(x) for head in heads) / len(heads)
    for row, label in zip(singles, heads[0].classes_[scores.argmax(axis=1)]):
        baseline[row["language"], row["expected"]] += int(row["expected"] == label)
    result = {"previous_sha256": sha(previous), "current_sha256": sha(MODEL),
              "single_results": len(singles), "total": len(rows), "per_group": report["per_group"]}
    for lang in LANGUAGES:
        result[lang] = {c: {"previous": baseline[lang,c], "current": report["results"][lang][c]}
                        for c in CLASSES}
    (folder / "comparison.json").write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    compare(Path(sys.argv[1]), *sys.argv[2:])
