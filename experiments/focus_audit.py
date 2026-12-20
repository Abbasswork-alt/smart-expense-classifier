"""Measure the effect of focusing alone on pilot validation."""
from collections import Counter
import json
from pathlib import Path
from experiments.category_compare import focused
from experiments.phase5.compare import read
from src.unified_review import decisions, serving_threshold


def main():
    rows = read("validation")
    result = {}
    for label in sorted(set(rows[:,1])):
        texts = [str(t) for t,y,*_ in rows if y == label]
        spans = [focused(t) for t in texts]
        raw, focus = [[p[0] for p in decisions(batch, serving_threshold())] for batch in (texts, spans)]
        result[label] = dict(raw=Counter(raw), focused=Counter(focus),
                             fixes=sum(a!=label and b==label for a,b in zip(raw,focus)),
                             regressions=sum(a==label and b!=label for a,b in zip(raw,focus)),
                             changes=[(t,s,a,b) for t,s,a,b in zip(texts,spans,raw,focus) if a!=b])
    Path("reports/focus_audit.json").write_text(json.dumps(result,ensure_ascii=False,indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
