"""Replay the 5k conversations with batched category scores and normal parsing."""
import csv
import json
from unittest.mock import patch

import joblib
from threadpoolctl import threadpool_limits

from reports.live_complex_5k.evaluate import sample, root, keys
from .item_data import OUT, violet


def run():
    records = sample()
    with (root/"8543_purchases.csv").open(encoding="utf8") as f:
        previous = list(csv.DictReader(f))
    v, lr = joblib.load(OUT/"supplement.joblib")
    texts = sorted({p.model_text for r in records for p in violet.extract(r["description"])})
    aliases = violet.purchase_aliases()
    scores = {}
    for start in range(0, len(texts), 256):
        batch = texts[start:start+256]
        x = v.transform([aliases.get(t.strip().casefold(), t) for t in batch])
        for t, prior, row, size in zip(batch, violet.purchase_predictions(batch),
                                        lr.predict_proba(x), x.getnnz(axis=1), strict=True):
            scores[t] = ({c:(prior[c]+float(p))/2 for c,p in zip(lr.classes_,row)}
                         if size and prior else prior)
    summary = {}
    with patch.object(violet, "purchase_predictions", lambda inputs: map(scores.__getitem__, inputs)):
        for r, old in zip(records, previous, strict=True):
            assert old["id"] == r["record_id"] and old["status"] == "200"
            pred = [[p.get(k) for k in keys] for p in violet.analyze(r["description"], "purchases")["results"]]
            gold = [[p[k] for k in keys] for p in r["expenses"]]
            before, after = bool(int(old["complete"])), pred == gold
            for group in ("all", old["language"]):
                counts = summary.setdefault(group, dict(n=0, active=0, expanded=0, gains=0, losses=0))
                counts["n"] += 1
                counts["active"] += before
                counts["expanded"] += after
                counts["gains"] += after and not before
                counts["losses"] += before and not after
    (OUT/"conversation_scores.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    with threadpool_limits(2):
        run()
