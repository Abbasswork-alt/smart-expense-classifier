"""Score the local application. Raw text only, ordered amounts and categories."""
import argparse
import json
import re
import time
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from sklearn.metrics import f1_score
from threadpoolctl import threadpool_limits
from src import violet_v3_models as app, violet_plus, plus_parser
from .data import CLASSES, OUT

REPORT = OUT / "plus"
FOLDER = Path("data/benchmark")
CHECK = FOLDER / "complex_20261225.psv"


def language(note):
    if not re.search("[ء-ي]", note):
        return "en"
    return "mixed" if re.search("[a-zA-Z]{2}", note) else "ar"


def notes(name):
    if name == "v4":
        for line in (FOLDER / "purchase_unseen_v4.txt").read_text(encoding="utf-8-sig").splitlines():
            if line.startswith("["):
                label = line.strip("[]")
            elif line.strip():
                for lang, note in zip(("en", "ar"), line.split("|"), strict=True):
                    yield lang, note.strip(), [[label]], "single"
        return
    path = (CHECK if name == "complex" else Path(__file__).with_name("readiness_cases.txt")
            if name == "readiness" else FOLDER / (name + ".txt"))
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        group, labels, note = line.split("|")
        if name == "readiness" and group == "mixed":
            yield group, note, [[labels]], "single"
            continue
        gold = [[c, float(n), unit] for c, n, unit in
                (x.split(":") for x in re.split("[, ]", labels) if x)]
        lang = group if name == "complex" else language(note)
        yield lang, note, gold, ("multi" if len(gold)>1 else "single" if gold else "negative")


def predict(notes, mode, batch=True):
    """Batch scoring only. Replay the same per-purchase scores through application logic."""
    if not batch:
        return [app.analyze(t, mode)["results"] for t in notes]
    module = violet_plus if mode == "plus" else app
    fn = "predictions" if mode == "plus" else "purchase_predictions"
    extract = plus_parser.extract if mode == "plus" else app.extract
    texts = list(dict.fromkeys(p.model_text for note in notes for p in extract(note)))
    scored = {}
    for i in range(0, len(texts), 128):
        part = texts[i:i+128]
        scored.update(zip(part, getattr(module, fn)(part), strict=True))
    with patch.object(module, fn, lambda items: (scored[t] for t in items)):
        return predict(notes, mode, False)


def evaluate(name):
    cases = list(notes(name))
    summary = {}
    records = [dict(lang=l, note=t, gold=g, group=k) for l,t,g,k in cases]
    for mode in ["purchases", "plus"]:
        start = time.perf_counter()
        output = predict([r["note"] for r in records], mode, batch=name!="complex")
        counts = {}
        truth, pred = [], []
        for r, results in zip(records, output, strict=True):
            gold = r["gold"]
            categories_only = bool(gold and len(gold[0])==1)
            actual = [[p["category"], p["amount"], p["currency"]][:1 if categories_only else 3]
                      for p in results]
            r[mode] = actual
            r[mode+"_items"] = [p["model_text"] for p in results]
            for key in ["all",r["lang"],r["group"]]:
                c = counts.setdefault(key, Counter())
                c["n"] += 1
                c["correct"] += int(actual == gold)
                c["ordered_categories"] += int([p[0] for p in actual] == [p[0] for p in gold])
                if gold and not categories_only:
                    c["priced_notes"] += 1
                    c["money"] += int([p[1:] for p in actual] == [p[1:] for p in gold])
            for i in range(max(len(gold),len(actual))):
                truth.append(gold[i][0] if i<len(gold) else "-")
                pred.append((actual[i][0] or "-") if i<len(actual) else "-")
        f1 = f1_score(truth,pred,labels=CLASSES,average=None,zero_division=0)
        summary[mode] = dict(counts=counts,ordered_item_f1=dict(zip(CLASSES, f1.tolist())),
                             seconds=round(time.perf_counter()-start,2))
        print(name,mode,[(key,v["correct"],v["n"]) for key,v in counts.items()], flush=True)
    (REPORT / (name+".json")).write_text(json.dumps(dict(summary=summary,notes=records),
                                                      ensure_ascii=False,indent=2),encoding="utf8")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--complex",action="store_true")
    REPORT.mkdir(exist_ok=True)
    with threadpool_limits(1):
        for name in (["complex"] if args.parse_args().complex else
                     ["v4","phase1_fresh","phase1_followup","readiness"]):
            evaluate(name)
