"""Local audit. Run python -m experiments.retrain_v2.readiness from the repository root."""
import csv
import json
import random
import statistics
import time
from collections import Counter
from pathlib import Path

from sklearn.metrics import classification_report
from starlette.testclient import TestClient
from threadpoolctl import threadpool_limits

from app.violet_v3 import app
from .unseen import CLASSES, MODEL, OUT, sha

DEST = OUT / "readiness"
V4 = OUT / "unseen_v4"
MODES = ("purchases", "multiple", "unified")


def cases():
    with (V4 / "predictions.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            yield row["language"], row["expected"], row["note"]
    for line in Path(__file__).with_name("readiness_cases.txt").read_text(encoding="utf8").splitlines():
        yield tuple(line.split("|"))


def noisy(text, rng):
    # One adjacent character swap within an alphabetic word.
    indices = [i for i in range(1, len(text)-2) if text[i-1:i+3].isalpha() and text[i]!=text[i+1]]
    if not indices:
        return text
    i = rng.choice(indices)
    return text[:i]+text[i+1]+text[i]+text[i+2:]


def predict(client, mode, group, expected, note):
    start = time.perf_counter()
    response = client.post("/api/analyze", json={"mode":mode, "description":note})
    ms = (time.perf_counter()-start)*1000
    parts = response.json()["results"] if response.status_code == 200 else []
    actual = [[r["category"], r.get("amount"), r.get("currency")] for r in parts]
    labels = [r[0] for r in actual]
    gold = [item.split(":") for item in expected.split(",")] if expected else []
    category_ok = labels == [item[0] for item in gold]
    price_ok = None
    if group in ("multi", "price"):
        price_ok = [r[1:] for r in actual] == [[float(p),c] for _,p,c in gold]
    return dict(mode=mode,group=group,note=note,expected=expected,actual=actual,
                status=response.status_code,ms=round(ms,2),count_ok=len(parts)==len(gold),
                category_ok=category_ok,price_ok=price_ok,
                ok=response.status_code==200 and category_ok and price_ok is not False,
                review=[r["review"]["status"] for r in parts],
                score=parts[0].get("score") if len(parts)==1 else None)


def summarize(rows):
    out = {}
    for group in sorted({r["group"] for r in rows} | {"v4"}):
        subset = [r for r in rows if r["group"] in (("english","arabic") if group=="v4" else (group,))]
        s = out[group] = dict(n=len(subset),correct=sum(r["ok"] for r in subset),
                              count_ok=sum(r["count_ok"] for r in subset),
                              status=Counter(r["status"] for r in subset))
        if group in ("price", "multi"):
            s["price_ok"] = sum(r["price_ok"] for r in subset)
            s["category_ok"] = sum(r["category_ok"] for r in subset)
        if group=="v4":
            s["review"] = Counter(k for r in subset for k in r["review"])
            s["metrics"] = classification_report([r["expected"] for r in subset],
                [r["actual"][0][0] if len(r["actual"])==1 else "invalid" for r in subset],
                labels=CLASSES,output_dict=True,zero_division=0)
            s["warm_p95_ms"] = statistics.quantiles([r["ms"] for r in subset[1:]], n=100)[94]
            hi = [r for r in subset if (r["score"] or 0)>=.9]
            s["score_ge_90"] = [len(hi),sum(not r["ok"] for r in hi)]
    return out


def contracts(client):
    checks = {}
    for name, path, args, code in [
        ("home","/",{},200), ("catalog","/api/models",{},200),
        ("invalid_json","/api/analyze",dict(content=b"{"),400),
        ("empty","/api/analyze",dict(json={"description":"  ","mode":"purchases"}),422),
        ("bad_mode","/api/analyze",dict(json={"description":"test","mode":"invalid"}),422),
        ("wrong_type","/api/analyze",dict(json={"description":123}),422),
        ("too_long","/api/analyze",dict(json={"description":"a"*1001}),422),
        ("oversized","/api/analyze",dict(content=b"x"*33000),413),
        ("preview","/api/batch/preview",dict(content="note\nقهوة\ntaxi\n"),200),
        ("batch","/api/batch?column=0",dict(content="note\nقهوة\ntaxi\n"),200),
        ("column","/api/batch?column=2",dict(content="note\ntea\n"),422),
        ("encoding","/api/batch/preview",dict(content=b"note\n\xff"),422)]:
        res = client.post(path,**args) if args else client.get(path)
        checks[name] = [res.status_code, res.status_code==code and
                        (name not in ("preview","batch") or res.json()["row_count"]==2)]
    return checks


def run():
    DEST.mkdir(parents=True,exist_ok=True)
    v4 = json.loads((V4/"summary.json").read_text())
    assert sha(MODEL)==v4["model_sha256"]
    assert sha(Path("data/benchmark/purchase_unseen_v4.txt"))==v4["notes_sha256"]
    report = {"model":sha(MODEL)}
    notes = list(cases())
    rng = random.Random(2026)
    variants = [("typo_"+g,e,noisy(t,rng)) for g,e,t in notes if g in ("english","arabic")]
    with TestClient(app,raise_server_exceptions=False) as client, threadpool_limits(1):
        report["contracts"] = contracts(client)
        for mode in MODES:
            inputs = notes+variants if mode=="purchases" else notes
            rows = [predict(client,mode,g,e,t) for g,e,t in inputs
                    if mode!="unified" or g in ("english","arabic","mixed")]
            report[mode] = summarize(rows)
            (DEST/(mode+".json")).write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding="utf8")
            (DEST/"summary.json").write_text(json.dumps(report,indent=2),encoding="utf8")
            print(mode,{k:v["correct"] for k,v in report[mode].items()},flush=True)


if __name__ == "__main__":
    run()
