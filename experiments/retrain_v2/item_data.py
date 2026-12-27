"""Offline data ablation. Run python -m experiments.retrain_v2.item_data."""
import csv
import json
from pathlib import Path
from unittest.mock import patch

import joblib
import numpy as np
from sklearn.base import clone
from sklearn.metrics import f1_score
from threadpoolctl import threadpool_limits

from .pe_item_pilot import ACTIVE, DATA, authored, benchmarks, evaluate, key, violet
from .purchases import CLASSES, examples

OUT = Path("reports/item_data")


def additions():
    paths = [Path(f"data/violet_{name}.psv") for name in ("terms", "plus", "purpose", "services")]
    for path in paths + [DATA / "contrasts.psv"]:
        for line in path.read_text(encoding="utf8").splitlines():
            label, *items = line.split("|")
            assert label in CLASSES and all(x.strip() for x in items)
            for item in items:
                yield item.strip(), label, path.name
    for _, _, note, label in authored("train"):
        yield note, label, "train.txt"


def clean(rows, reserved):
    unique, conflicts = {}, set()
    for note, label, source in rows:
        k = key(note)
        if not k or k in reserved:
            continue
        if k in unique and unique[k][1] != label:
            conflicts.add(k)
        unique.setdefault(k, (note, label, source))
    return [v for k, v in unique.items() if k not in conflicts], sorted(conflicts)


def score(rows, baseline):
    result = {}
    for name in ("development", "v4", "v4/en", "v4/ar", "complete"):
        pairs = [(a,b) for a,b in zip(baseline, rows, strict=True)
                 if b["cohort"] == name or b["cohort"]+"/"+b["language"] == name]
        result[name] = dict(n=len(pairs), correct=sum(b["correct"] for a,b in pairs),
                            gains=sum(b["correct"] and not a["correct"] for a,b in pairs),
                            losses=sum(a["correct"] and not b["correct"] for a,b in pairs))
        if name != "complete":
            result[name]["macro_f1"] = round(f1_score(
                [b["expected"] for a,b in pairs],
                [b["prediction"][0] if len(b["prediction"]) == 1 else "" for a,b in pairs],
                labels=CLASSES, average="macro", zero_division=0), 4)
    return result


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    dev = authored("development")
    cats, complete = benchmarks()
    notes = [r[2] for r in dev + cats] + [r[1] for r in complete]
    reserved = {key(n) for n in notes}
    reserved.update(key(p.model_text) for n in notes for p in violet.extract(n))
    base = [(n,l,"examples") for n,l in examples()]
    vector, heads = joblib.load(ACTIVE)
    active = (vector, heads)
    baseline = evaluate(active, dev, cats, complete)
    report = {"active": score(baseline, baseline)}
    original = violet.purchase_predictions
    for name, rows in [("control", base), ("expanded", base + list(additions()))]:
        train, conflicts = clean(rows, reserved)
        texts, labels, _ = zip(*train)
        v = clone(vector)
        lr = clone(heads[0]).fit(v.fit_transform(texts), labels)
        assert np.array_equal(lr.classes_, heads[0].classes_)

        def blended(inputs):
            aliases = violet.purchase_aliases()
            x = v.transform([aliases.get(t.strip().casefold(), t) for t in inputs])
            for prior, row, size in zip(original(inputs), lr.predict_proba(x), x.getnnz(axis=1)):
                if not size or not prior:
                    yield prior
                else:
                    yield {c: (prior[c]+float(p))/2 for c,p in zip(lr.classes_, row)}

        with patch.object(violet, "purchase_predictions", blended):
            predictions = evaluate(active, dev, cats, complete)
        report[name] = dict(training_rows=len(train), conflicts=conflicts,
                            scores=score(predictions, baseline))
        if name == "expanded":
            with (DATA/"expanded.csv").open("w", newline="", encoding="utf8") as f:
                writer = csv.writer(f)
                writer.writerow(["text","category","source"])
                writer.writerows(train)
            joblib.dump((v, lr), OUT/"supplement.joblib", compress=3)
    (OUT/"scores.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    with threadpool_limits(2):
        run()
