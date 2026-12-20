"""Score only the locked stress file with the local snapshot."""
import json
from pathlib import Path
from functools import lru_cache
from experiments.phase6_freeze import ROOT, DATA, MODEL, verify, sha
verify()
lock=ROOT/"benchmark.json"
if sha(lock)!="65759420fc7803bf0c7718bcc3210cdeb945e90de49853acf7df9d129a4fcf1f":
    raise ValueError("Benchmark lock changed")
for path,digest in json.loads(lock.read_text(encoding="utf8"))["files"].items():
    if sha(Path(path))!=digest:
        raise ValueError(path)
from experiments.lebanese_eval import evaluate, read
from src import violet_v3_models as serving
from src.conversation import extract
from threadpoolctl import threadpool_limits
assert serving.ROOT==MODEL.resolve()


def focus(text):
    parts=extract(text)
    return parts[0].model_text if len(parts)==1 else text


@lru_cache(None)
def label(text):
    return serving.bilingual_result(text)["category"] or ""


def predict(texts,threshold):
    return ((label(t),) for t in texts)


if __name__=="__main__":
    with threadpool_limits(2):
        evaluate(read(DATA/"stress.jsonl"), ROOT/"scores", "synthetic Phase 6 stress",predict,focus)
        with (ROOT/"predictions.jsonl").open("w",encoding="utf8") as f:
            for r in read(DATA/"stress.jsonl"):
                text=r["description"]
                fixed=[label(focus(text[e["start"]:e["end"]])) for e in r["expenses"]]
                parts=[dict(start=p.start,end=p.end,category=label(p.model_text),
                            price=vars(p.price) if p.price else None) for p in extract(text)]
                print(json.dumps(dict(record_id=r["record_id"],fixed=fixed,parts=parts)),file=f)
        print(label.cache_info())
