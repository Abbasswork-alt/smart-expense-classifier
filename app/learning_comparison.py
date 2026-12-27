"""Train a private Purchase Ensemble candidate and compare fixed-benchmark accuracy."""
from collections import defaultdict
from contextlib import closing
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import unicodedata

import joblib
import numpy as np
from sklearn.naive_bayes import ComplementNB

from app.feedback import database, learning_schema
from src import violet_v3_models as models


def key(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def compare_approved(owner):
    with closing(database()) as db, db:
        learning_schema(db)
        rows = db.execute("""SELECT n.text,c.item,c.model_text,c.corrected FROM approved_learning_notes n
            JOIN clarification_labels c USING(owner,id) WHERE n.owner=? ORDER BY n.id""", (owner,)).fetchall()
        folder = Path(db.execute("PRAGMA database_list").fetchone()[2]).parent / "learning_candidates"
    if not rows:
        return {"trained": False, "message": "Approve a low-confidence category answer to train a candidate."}

    aliases = models.purchase_aliases()
    def canonical(text):
        return key(aliases.get(text.strip().casefold(), text))

    labels = defaultdict(set)
    training_keys = set()
    for raw, item, model_text, corrected in rows:
        labels[canonical(model_text)].add(corrected)
        training_keys.update(map(canonical, (raw, item, model_text)))
    # Repeated phrases get one vote. Conflicting approved labels need human resolution.
    examples = [(text, next(iter(values))) for text, values in labels.items() if len(values) == 1]
    if not examples:
        return {"trained": False, "message": "Approved examples have conflicting categories for the same item."}
    vector, original_heads = models.checkpoint(models.MODELS / "retrain_v2/purchases.joblib")
    x_train = vector.transform([text for text, _ in examples])
    usable = x_train.getnnz(axis=1) > 0
    if not usable.any():
        return {"trained": False, "message": "The current vocabulary does not recognize the approved items."}
    heads = list(original_heads)
    index = next(i for i, head in enumerate(heads) if isinstance(head, ComplementNB))
    heads[index] = deepcopy(heads[index])
    heads[index].partial_fit(x_train[usable], np.array([label for _, label in examples])[usable])

    test_inputs, truth = [], []
    benchmark = models.ROOT / "data/benchmark/purchase_unseen_v4.txt"
    for line in benchmark.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("["):
            category = line.strip("[]")
        elif line.strip():
            pair = [note.strip() for note in line.split("|")]
            parts = [models.extract(note) for note in pair]
            if any(len(items) != 1 for items in parts):
                raise ValueError("The benchmark expects one purchase per note.")
            inputs = [items[0].model_text for items in parts]
            if training_keys.isdisjoint(map(canonical, pair + inputs)):
                test_inputs.extend(aliases.get(t.strip().casefold(), t) for t in inputs)
                truth.extend([category] * len(inputs))
    if not truth:
        return {"trained": False, "message": "No disjoint benchmark purchases remain for comparison."}
    x_test = vector.transform(test_inputs)
    def correct(ensemble):
        probabilities = sum(head.predict_proba(x_test) for head in ensemble)
        predictions = ensemble[0].classes_[probabilities.argmax(axis=1)]
        return int(np.sum((predictions == truth) & (x_test.getnnz(axis=1) > 0)))

    baseline, candidate = correct(original_heads), correct(heads)
    folder.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=folder, suffix=".tmp", delete=False) as temp:
        path = Path(temp.name)
    try:
        joblib.dump((vector, heads), path, compress=3)
        snapshot = hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()[:16]
        path.replace(folder / f"{owner}-{snapshot}.joblib")
    finally:
        path.unlink(missing_ok=True)
    return {"trained": True, "approved": len(rows), "used": int(usable.sum()), "tested": len(truth),
            "baseline": baseline, "candidate": candidate}
