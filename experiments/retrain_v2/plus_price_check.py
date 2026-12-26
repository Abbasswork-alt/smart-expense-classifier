"""Evaluate Arabic and mixed priced notes using a fixed sample per scenario."""
import json
import random
from collections import defaultdict, Counter
from pathlib import Path
from threadpoolctl import threadpool_limits
from .plus_eval import predict, REPORT


def run():
    groups = defaultdict(list)
    source = Path("data/phase6/stress.jsonl")
    for line in source.read_text(encoding="utf8").splitlines():
        row = json.loads(line)
        if row["language"] in ("lebanese_arabic", "mixed"):
            groups[row["language"], row["scenario"]].append(row)
    rng = random.Random(987405)
    rows = [r for key in sorted(groups) for r in rng.sample(groups[key], 30)]
    output = {}
    for mode in ("purchases", "plus"):
        scores = defaultdict(Counter)
        results = predict([r["description"] for r in rows], mode)
        for r, parts in zip(rows, results, strict=True):
            fields = ("category", "amount", "currency")
            expected = [tuple(e[f] for f in fields) for e in r["expenses"]]
            actual = [tuple(e[f] for f in fields) for e in parts]
            for group in ("all", r["language"], r["scenario"]):
                scores[group]["notes"] += 1
                scores[group]["exact"] += expected == actual
        output[mode] = scores
        print(mode, dict(scores), flush=True)
    (REPORT/"phase6_price_sample.json").write_text(json.dumps(output,indent=2))


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
