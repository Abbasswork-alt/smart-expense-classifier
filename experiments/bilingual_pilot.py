"""Cross-check the rule effect on Phase 5 validation, including v2."""
import json
from pathlib import Path
from sklearn.metrics import f1_score
from experiments.category_compare import candidate, focused
from experiments.phase5.compare import read
from src.category_cues import cue


def main():
    rows = read("validation")
    texts = [focused(str(t)) for t in rows[:,0]]
    before = [p[0] for p in candidate()(texts, 0)]
    after = [cue(t) or p for t,p in zip(texts,before)]
    report = {}
    for source in ("v2","v3"):
        ids = [i for i,r in enumerate(rows) if r[3]==source]
        gold = rows[ids,1]
        def macro(labels):
            return f1_score(gold,[labels[i] for i in ids],average="macro")
        report[source] = dict(n=len(ids), before=macro(before), after=macro(after),
            fixes=sum(int(before[i]!=rows[i,1] and after[i]==rows[i,1]) for i in ids),
            regressions=sum(int(before[i]==rows[i,1] and after[i]!=rows[i,1]) for i in ids))
    print(report)
    Path("reports/bilingual_pilot.json").write_text(json.dumps(report,indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
