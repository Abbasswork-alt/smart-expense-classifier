"""Offline Violet Intelligence V1. Only raw note text is passed to each candidate."""
import json, time, sys, subprocess
from functools import lru_cache
from unittest.mock import patch
import numpy as np
import joblib, psutil
from threadpoolctl import threadpool_limits
from .intelligence_data import ROOT, LANG, NEW, hashes
from .plus_eval import predict, language
from src import violet_v3_models as app, violet_plus as plus
from src.plus_features import normalize,transform
from src.text_processing import clean_text

names=["PE","Weighted","Plus","Stack","Route","Deep","Semantic","Hybrid"]

def dataset():
    rows=json.loads((ROOT/"test.json").read_text(encoding="utf8"))
    for line in (ROOT/"priced.psv").read_text(encoding="utf-8-sig").splitlines():
        labels,*notes=line.split("|")
        gold=[[a,int(b),c] for a,b,c in (e.split(":") for e in labels.split())]
        for lang,note in zip(LANG,notes,strict=True):
            rows.append([lang,note,gold,"priced"])
    return rows

@lru_cache(None)
def load(path):
    return joblib.load(path)

def alternate(texts,name):
    v,heads=app.checkpoint(NEW/"purchases.joblib")
    items=[app.purchase_aliases().get(t.strip().casefold(),t) for t in texts]
    x=v.transform(items)
    known=x.getnnz(axis=1)
    if name=="Semantic":
        stop,_,enc,bank,_=plus.resources()
        phrases=[normalize(" ".join(w for w in clean_text(t).split() if w not in stop) or t) for t in items]
        z=transform(bank,phrases,enc.encode(phrases)).reshape(-1,42).astype("float32")
        net=load(NEW/"plus/NN_128_64_32.joblib")
        assert list(net.classes_)==list(range(7))
        p=net.predict_proba(z)
        known=np.ones(len(items))
    elif name=="Deep":
        selection,net=load(ROOT/"deep.joblib")
        assert np.array_equal(net.classes_,heads[0].classes_)
        p=net.predict_proba(selection.transform(x).astype("float32"))
    else:
        signals=[h.predict_proba(x) for h in heads]
        p=np.average(signals,axis=0,weights=[5,2,3])
        if name=="Stack":
            meta=load(ROOT/"stack.joblib")
            assert np.array_equal(meta.classes_,heads[0].classes_)
            p=meta.predict_proba(np.hstack(signals))
        if name=="Hybrid":
            for i,s in enumerate(plus.predictions(texts)):
                if s:
                    b=np.array([s[k] for k in heads[0].classes_])
                    p[i]=.6*b+.4*p[i] if known[i] else b
                    known[i]=1
    return [dict(zip(heads[0].classes_,map(float,row))) if ok else {} for row,ok in zip(p,known)]

def run(name,notes):
    if name=="Route":
        result=[None]*len(notes)
        for ar,mode in [(True,"Weighted"),(False,"Plus")]:
            idx=[i for i,t in enumerate(notes) if (language(t)=="ar")==ar]
            if idx:
                for i,r in zip(idx,run(mode,[notes[i] for i in idx]),strict=True):
                    result[i]=r
        return result
    mode="plus" if name in ("Plus","Hybrid") else "purchases"
    if name in ("PE","Plus"):
        return predict(notes,mode)
    if name=="Hybrid":
        original=plus.predictions
        with patch.object(plus,"predictions",lambda ts: alternate_hybrid(ts,original)):
            return predict(notes,mode)
    with patch.object(app,"purchase_predictions",lambda ts: alternate(ts,name)):
        return predict(notes,mode)

def alternate_hybrid(texts,original):
    with patch.object(plus,"predictions",original):
        return alternate(texts,"Hybrid")

def evaluate(name):
    rows=dataset()
    with threadpool_limits(2):
        start=time.perf_counter()
        output=run(name,[r[1] for r in rows])
        seconds=time.perf_counter()-start
    actual=[[[p[k] for k in ("category","amount","currency")] for p in parts] for parts in output]
    metrics={"seconds":round(seconds,2),"peak_MiB":round(psutil.Process().memory_info().peak_wset/2**20)}
    for key in ["all",*LANG,"multi","priced","money","priced_categories"]:
        hits=[]
        for (lang,_,gold,uid),parts in zip(rows,actual,strict=True):
            if uid=="priced":
                if key=="priced": hits.append(parts==gold)
                if key=="money": hits.append([p[1:] for p in parts]==[p[1:] for p in gold])
                if key=="priced_categories": hits.append([p[0] for p in parts]==[p[0] for p in gold])
            elif key in ("all",lang) or (key=="multi" and len(gold)>1):
                hits.append([p[0] for p in parts]==gold)
        metrics[key]=sum(hits)
    print(name,metrics,flush=True)
    (ROOT/(name+".json")).write_text(json.dumps(dict(metrics=metrics,predictions=actual)),encoding="utf8")

if __name__=="__main__":
    if len(sys.argv)>1:
        evaluate(sys.argv[1])
    else:
        for name in names:
            subprocess.run([sys.executable,"-m",__spec__.name,name],check=True)
        assert hashes()==json.loads((ROOT/"before.json").read_text())
