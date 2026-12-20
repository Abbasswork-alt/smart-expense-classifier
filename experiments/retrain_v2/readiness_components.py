"""Frozen checkpoint diagnostics. Run after readiness.py."""
import csv
import json
from pathlib import Path

import joblib
import numpy as np
from threadpoolctl import threadpool_limits
from src.conversation import extract
from .readiness import DEST, V4, MODEL, sha, CLASSES

PRODUCTS = [
    ("electricity invoice", "movie night tickets", "grilled halloumi sandwich",
     "antibiotic syrup", "apartment lease payment", "wireless keyboard", "private taxi"),
    ("فاتورة خط التلفون", "بطاقة حفلة غنائية", "سندويشة فلافل",
     "فحص طبي", "أجرة الحلاق", "جاكيت جلد", "أجرة السرفيس")
]
CONTEXT = [
    ("before paying the power bill", "after a concert", "near the bakery",
     "outside the hospital", "at the hotel", "near the clothing shop", "at the bus station"),
    ("قبل دفع فاتورة الكهربا", "بعد حفلة غنا", "حد الفرن",
     "جنب المستشفى", "بالفندق", "حد محل التياب", "عند موقف الباص")
]


def run():
    assert CLASSES == ["Bills","Entertainment","Food","Health","Other","Shopping","Transport"]
    vector, heads = joblib.load(MODEL)
    with (V4/"predictions.csv").open(encoding="utf-8-sig",newline="") as f:
        rows = list(csv.DictReader(f))
    clean = [r for r in rows if r["count"]=="1"]
    gold = np.array([r["expected"] for r in clean])
    scores = {}
    for name, texts in [("raw", [r["note"] for r in clean]),
                        ("focused", [r["model_text"] for r in clean])]:
        x = vector.transform(texts)
        probs = [head.predict_proba(x) for head in heads]
        scores[name] = {}
        for tag, p in list(zip(["lr","nb","nn"],probs))+[
            ("lr_nb",probs[0]+probs[1]), ("lr_nn",probs[0]+probs[2]), ("ensemble",sum(probs))]:
            labels = heads[0].classes_[p.argmax(axis=1)]
            scores[name][tag] = int(sum(labels==gold))
            if name=="focused" and tag=="ensemble":
                assert labels.tolist()==[r["predicted"] for r in clean]
    probes = []
    for lang,items,contexts in zip(["english","arabic"],PRODUCTS,CONTEXT):
        for label,item in zip(CLASSES,items):
            for other,context in [("", "")]+list(zip(CLASSES,contexts)):
                if other!=label:
                    probes.append(dict(language=lang,expected=label,item=item,
                                       distractor=other,note=(item+" "+context).strip()))
    features = vector.transform([extract(p["note"])[0].model_text for p in probes])
    labels = heads[0].classes_[sum(h.predict_proba(features) for h in heads).argmax(axis=1)]
    for p, label in zip(probes,labels):
        p["result"] = str(label)
    summary = dict(checkpoint=sha(MODEL), n=len(clean), scores=scores)
    for key, present in [("plain",False),("context",True)]:
        group = [p for p in probes if bool(p["distractor"])==present]
        summary[key] = [sum(p["expected"]==p["result"] for p in group),len(group)]
    print(summary)
    (DEST/"components.json").write_text(json.dumps(dict(summary, probes=probes),ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    with threadpool_limits(1):
        run()
