"""Train one offline NB update and compare the served PE paths on paired notes."""
import json
import re
from difflib import SequenceMatcher
from pathlib import Path
from unittest.mock import patch

import joblib
from sklearn.metrics import f1_score
from threadpoolctl import threadpool_limits

from src import violet_v3_models as violet
from src.conversation import extract
from .data import CLASSES, sha
from .unseen import key

DATA = Path("data/pe_item_pilot")
OUT = Path("reports/pe_item_pilot")
ACTIVE = Path("models/retrain_v2/purchases.joblib")
CANDIDATE = Path("models/pe_item_pilot/purchases.joblib")
BENCH = Path("data/benchmark")


def authored(split):
    rows = []
    for line in (DATA / (split + ".txt")).read_text(encoding="utf8").splitlines():
        label, family, *notes = line.split("|")
        assert label in CLASSES
        for language, note in zip(("en", "ar", "mixed"), notes, strict=True):
            rows.append((family, language, note, label))
    return rows


def benchmarks():
    categories = []
    for path in sorted(BENCH.glob("purchase_unseen_v*.txt")):
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line.startswith("["):
                label = line.strip("[]")
            elif line.strip():
                for lang, text in zip(("en", "ar"), line.split("|"), strict=True):
                    categories.append((path.stem, lang, text.strip(), label))
    complete = []
    for path in sorted(BENCH.glob("phase1_*.txt")):
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            group, labels, note = line.split("|")
            gold = [[cat, float(amount), cur] for cat, amount, cur in
                    (item.split(":") for item in labels.split(",") if item)]
            complete.append((group, note, gold))
    return categories, complete


def screen(train, dev, history):
    assert not {r[0] for r in train} & {r[0] for r in dev}
    assert len({key(r[2]) for r in train + dev}) == len(train + dev)
    prior = {key(note) for note in history}
    dev_keys = {key(r[2]) for r in dev}
    near = []
    for row in train + dev:
        note = row[2]
        reference = prior | dev_keys if row in train else prior
        assert key(note) not in reference, note
        # Surface word-overlap candidates for review, then check character similarity.
        words = set(re.findall(r"\w+", note.lower()))
        for other in history + ([r[2] for r in dev] if row in train else []):
            tokens = set(re.findall(r"\w+", other.lower()))
            if len(words & tokens) / len(words | tokens) >= 0.5:
                near.append([note, other, round(SequenceMatcher(None, key(note), key(other)).ratio(), 3)])
    return near


def predict(note):
    return [[r["category"], r["amount"], r["currency"]]
            for r in violet.analyze(note, "purchases")["results"]]


def evaluate(bundle, dev, categories, complete):
    rows = []
    with patch.object(violet, "checkpoint", return_value=bundle):
        for cohort, data in [("development", dev), ("v4", [r for r in categories if r[0] == "purchase_unseen_v4"])]:
            for family, lang, note, label in data:
                actual = [r[0] for r in predict(note)]
                rows.append(dict(cohort=cohort, family=family, language=lang, note=note, expected=label,
                                 prediction=actual, correct=actual == [label]))
        for group, note, gold in complete:
            actual = predict(note)
            rows.append(dict(cohort="complete", family=group, language="", note=note, expected=gold,
                             prediction=actual, correct=actual == gold))
    return rows


def run():
    train, dev = authored("train"), authored("development")
    categories, complete = benchmarks()
    history = [r[2] for r in categories] + [r[1] for r in complete]
    previous = Path("reports/pe_phase2/authored_probes/cases.jsonl")
    history.extend(json.loads(line)["note"] for line in previous.read_text(encoding="utf8").splitlines())
    near = screen(train, dev, history)
    deployed_hash = sha(ACTIVE)
    vector, heads = joblib.load(ACTIVE)
    texts, labels = [], []
    for family, lang, note, label in train:
        parts = extract(note)
        if len(parts) != 1:
            raise ValueError(f"Review training extraction: {family}/{lang}")
        texts.append(parts[0].model_text)
        labels.append(label)
    features = vector.transform(texts)
    assert all(features.getnnz(axis=1))
    # Three copies per example matches the existing recipe for authored contrast notes.
    heads[1].partial_fit(features, labels, sample_weight=[3.] * len(labels))
    CANDIDATE.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump((vector, heads), CANDIDATE, compress=3)
    baseline = evaluate(joblib.load(ACTIVE), dev, categories, complete)
    candidate = evaluate(joblib.load(CANDIDATE), dev, categories, complete)
    paired = []
    for old, new in zip(baseline, candidate, strict=True):
        assert old["note"] == new["note"]
        paired.append(dict(**old, candidate=new["prediction"], candidate_correct=new["correct"]))
    summary = {}
    for group in ["development", "en", "ar", "mixed", *CLASSES, "v4", "complete"]:
        subset = [r for r in paired if r["cohort"] == group or
                  (r["cohort"] == "development" and group in (r["language"], r["expected"]))]
        summary[group] = dict(n=len(subset), baseline=sum(r["correct"] for r in subset),
                              candidate=sum(r["candidate_correct"] for r in subset),
                              gains=sum(r["candidate_correct"] and not r["correct"] for r in subset),
                              losses=sum(r["correct"] and not r["candidate_correct"] for r in subset))
        if group == "development":
            for label, field in [("baseline_f1", "prediction"), ("candidate_f1", "candidate")]:
                summary[group][label] = f1_score([r["expected"] for r in subset],
                    [r[field][0] if len(r[field]) == 1 else "unclassified" for r in subset],
                    labels=CLASSES, average="macro", zero_division=0)
    assert sha(ACTIVE) == deployed_hash
    OUT.mkdir(parents=True, exist_ok=True)
    record = dict(hashes={str(p): sha(p) for p in [ACTIVE, CANDIDATE, DATA/"train.txt", DATA/"development.txt"]},
                  train_notes=len(train), train_families=len(set(r[0] for r in train)), near_matches=near,
                  scores=summary)
    for filename, obj in [("summary.json", record), ("predictions.json", paired)]:
        (OUT/filename).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps(record, ensure_ascii=True))


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
