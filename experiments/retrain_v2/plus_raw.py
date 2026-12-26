"""Stratified raw-note check. Model receives only description. No prices in gold."""
import argparse
import csv
import json
import random
from collections import Counter
from sklearn.metrics import precision_recall_fscore_support, confusion_matrix
from threadpoolctl import threadpool_limits
from .data import LANG, BASE, CLASSES
from .plus_eval import predict, REPORT


def sample(split, second=False, third=False):
    rng = random.Random(1252026)
    additional = random.Random(250012)
    fresh = random.Random(202612257)
    for lang in LANG:
        # Select by row within split and event count, independent of category/prediction.
        wanted = {i: set(rng.sample(range(n), n//100)) for i,n in
                  enumerate((80000,12000,6000,2000), 1)}
        if second or third:
            for i, n in enumerate((80000,12000,6000,2000), 1):
                unused = [pos for pos in range(n) if pos not in wanted[i]]
                previous = set(additional.sample(unused, n//100))
                wanted[i] = (set(fresh.sample([pos for pos in unused if pos not in previous], n//100))
                             if third else previous)
        seen = Counter()
        with (BASE / (lang+".csv")).open(encoding="utf-8-sig",newline="") as source:
            for row in csv.reader(source):
                if row[5] != split:
                    continue
                count = int(row[8])
                pos = seen[count]
                seen[count] += 1
                if pos in wanted[count]:
                    events = json.loads(row[12])
                    assert len(events) == count
                    yield dict(lang=lang, id=row[0], note=row[1],
                               gold=[e[0].split(":")[0].title() for e in events])
                if sum(seen.values()) == 100000:
                    break
        assert list(map(seen.get, range(1,5))) == [80000,12000,6000,2000]


def metrics(rows, mode):
    truth, predicted = [], []
    counts = Counter()
    for r in rows:
        g,p = r["gold"], r[mode]
        counts["notes"] += 1
        counts["exact"] += int(g==p)
        counts["count_correct"] += int(len(g)==len(p))
        size = max(len(g),len(p))
        truth.extend(g + ["-"]*(size-len(g)))
        predicted.extend(p + ["-"]*(size-len(p)))
    pr,rec,f1,support = precision_recall_fscore_support(truth,predicted,labels=CLASSES,zero_division=0)
    return dict(counts, accuracy=counts["exact"]/counts["notes"],
                precision=dict(zip(CLASSES,pr.tolist())),recall=dict(zip(CLASSES,rec.tolist())),
                f1=dict(zip(CLASSES,f1.tolist())), support=dict(zip(CLASSES,support.tolist())),
                macro_f1=float(f1.mean()),confusion=confusion_matrix(truth,predicted,labels=CLASSES+["-"]).tolist())


def run(split):
    rows = list(sample("test" if split in ("test_b","test_c") else split,
                       second=split=="test_b", third=split=="test_c"))
    assert len(rows)==3000 and len({r["id"] for r in rows})==3000
    report = {"split":split, "matrix_labels": CLASSES+["-"], "summary":{}}
    for mode in ("purchases","plus"):
        results = predict([r["note"] for r in rows],mode)
        for r, items in zip(rows, results, strict=True):
            r[mode] = [p["category"] or "-" for p in items]
            r[mode+"_inputs"] = [p["model_text"] for p in items]
        groups = {"all":rows, **{k:[r for r in rows if r["lang"]==k] for k in LANG},
                  "single":[r for r in rows if len(r["gold"])==1],
                  "multi":[r for r in rows if len(r["gold"])>1]}
        for lang in LANG:
            groups[lang+"_multi"] = [r for r in groups[lang] if len(r["gold"])>1]
        report["summary"][mode] = {k:metrics(group,mode) for k,group in groups.items()}
        print(split, mode, [(k,m["exact"],m["count_correct"]) for k,m in
                            report["summary"][mode].items()],flush=True)
    REPORT.mkdir(exist_ok=True)
    (REPORT/("raw_"+split+".json")).write_text(json.dumps(report, indent=2))
    if split == "validation":
        (REPORT/"dev_errors.json").write_text(json.dumps([r for r in rows if r["gold"]!=r["plus"]],
                    ensure_ascii=False,indent=2),encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["validation","test","test_b","test_c"],default="validation")
    with threadpool_limits(1):
        run(parser.parse_args().split)
