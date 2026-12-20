"""Probe retained item translations without conversation framing."""
from experiments.phase6_score import label, ROOT, DATA, lock
import json
from sklearn.metrics import f1_score
from threadpoolctl import threadpool_limits
from src.text_processing import clean_text

meta=json.loads(lock.read_text(encoding="utf8"))
excluded=set(meta["excluded_terms"])
out={}
with threadpool_limits(2):
    for i,name in enumerate(["english","lebanese_arabic","arabizi"]):
        examples=[]
        for line in (DATA/"items.txt").read_text(encoding="utf-8-sig").splitlines():
            if line.startswith("# "):
                category=line[2:]
                continue
            terms=line.split("|")
            if any(clean_text(t) in excluded for t in terms):
                continue
            examples.append([terms[i],category,label(terms[i])])
        assert len(examples)==sum(meta["retained"].values())
        score=f1_score([y for _,y,_ in examples],[p for _,_,p in examples],
                       labels=sorted(meta["retained"]),average="macro")
        print(name,score)
        out[name]=dict(macro_f1=score,items=examples)
(ROOT/"clean_items.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf8")
