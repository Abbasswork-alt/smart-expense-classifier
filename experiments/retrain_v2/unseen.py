"""Run from the project root with python -m experiments.retrain_v2.unseen."""
import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from starlette.testclient import TestClient
from threadpoolctl import threadpool_limits

from app.violet_v3 import app
from src.conversation import extract
from .data import CLASSES, LANG, NEW, OUT, TEMP, sha
from .purchases import HERE, examples

NOTES = Path("data/benchmark/purchase_unseen_v1.txt")
MODEL = NEW / "purchases.joblib"
RESULT = OUT / "unseen_v1"
N = 40
LANGUAGES = ("english", "arabic")
STRIP = re.compile(r"[\W\d_\u0640]+")
FOLD = str.maketrans("أإآٱى", "ااااي")


def key(note):
    return STRIP.sub("", unicodedata.normalize("NFKC", note).lower()).translate(FOLD)


def load_notes():
    rows = []
    category = None
    for line in NOTES.read_text(encoding="utf-8-sig").splitlines():
        if not line:
            continue
        if line.startswith("["):
            category = line[1:-1]
            continue
        english, arabic = line.split("|")
        for lang, note in zip(LANGUAGES, (english, arabic)):
            rows.append((lang, category, note))
    expected = {(lang, c): N for lang in LANGUAGES for c in CLASSES}
    if Counter((lang, c) for lang, c, _ in rows) != expected:
        raise ValueError("Incomplete category or language")
    return rows


def sources():
    # Include the entire pool, including clauses outside the sampled training rows.
    for lang in LANG:
        for split in ("train", "validation"):
            path = TEMP / f"{split}_{lang}.csv"
            with path.open(encoding="utf8", newline="") as stream:
                yield path.name, (row[2] for row in csv.reader(stream))
    yield "generated purchases", (t for t, _ in examples())
    for name in ("domain.json", "descriptions.json"):
        groups = json.loads((HERE / name).read_text(encoding="utf8"))
        yield name, (t for group in groups.values() for t in group)
    for name in ("contrast.txt", "lebanese.txt", "novel.txt"):
        lines = (HERE / name).read_text(encoding="utf8").splitlines()
        yield name, (t for line in lines for t in line.split("|")[1:])


def check(rows):
    unique = set()
    keys = {}
    for _, _, note in rows:
        if not key(note) or key(note) in unique:
            raise ValueError(f"Duplicate or empty note: {note}")
        unique.add(key(note))
        keys[key(note)] = note
        for part in extract(note):
            if key(part.model_text):
                keys[key(part.model_text)] = note
    overlaps = {}
    counts = {}
    for name, texts in sources():
        count = 0
        for text in texts:
            count += 1
            k = key(text)
            if k in keys:
                overlaps[keys[k]] = (name, text)
        counts[name] = count
        print(name, count, flush=True)
    if overlaps:
        raise ValueError(f"Overlapping notes or extracted inputs: {overlaps}")
    return counts


def run():
    notes = load_notes()
    report = {"mode": "purchases", "notes_sha256": sha(NOTES), "model_sha256": sha(MODEL),
              "checked_rows": check(notes), "normalized_matches": 0,
              "per_group": N, "minimum_correct": (85*N+99)//100, "results": {}}
    responses = []
    hits = Counter()
    with TestClient(app) as client, threadpool_limits(1):
        for lang, label, text in notes:
            response = client.post("/api/analyze", json={"mode": "purchases", "description": text})
            response.raise_for_status()
            predictions = response.json()["results"]
            labels = [p["category"] for p in predictions]
            correct = labels == [label]
            hits[lang, label] += correct
            responses.append([lang, label, text, " | ".join(labels), int(correct), len(labels),
                              " | ".join(p["model_text"] for p in predictions)])
    if sha(NOTES) != report["notes_sha256"] or sha(MODEL) != report["model_sha256"]:
        raise ValueError("Notes or model changed during evaluation")
    for lang in LANGUAGES:
        report["results"][lang] = {c: hits[lang, c] for c in CLASSES}
    RESULT.mkdir(parents=True, exist_ok=True)
    with (RESULT / "predictions.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["language", "expected", "note", "predicted", "correct", "count", "model_text"])
        writer.writerows(responses)
    (RESULT / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(report["results"])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", choices=["v1", "v2", "v3", "v4", "regression"], default="v1")
    version = parser.parse_args().version
    if version in ("v2", "v3", "v4"):
        previous = set()
        for number in range(1, int(version[1:]) + 1):
            NOTES = NOTES.with_name(f"purchase_unseen_v{number}.txt")
            N = 40 if number in (1, 4) else 20
            keys = {key(t) for _, _, t in load_notes()}
            if previous.intersection(keys):
                raise ValueError(f"Repeated earlier benchmark sentence in v{number}")
            previous.update(keys)
        RESULT = OUT / f"unseen_{version}"
    elif version == "regression":
        RESULT = OUT / "unseen_v1_retest"
    run()
