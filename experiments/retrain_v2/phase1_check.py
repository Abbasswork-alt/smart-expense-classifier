"""Evaluate held-out notes through the default Violet API, without specifying a mode."""
from collections import Counter
import json
from pathlib import Path

from starlette.testclient import TestClient
from threadpoolctl import threadpool_limits

from app.violet_v3 import app
from .unseen import OUT, MODEL, key, check, sha

SOURCE=Path("data/benchmark/phase1_fresh.txt")


def run(followup=False):
    source = SOURCE.with_name("phase1_followup.txt") if followup else SOURCE
    dest = OUT / source.stem
    rows=[line.split("|") for line in source.read_text(encoding="utf-8-sig").splitlines()]
    old=set()
    if followup:
        old.update(key(line.split("|")[-1]) for line in SOURCE.read_text(encoding="utf8").splitlines())
    for file in [*SOURCE.parent.glob("purchase_unseen_v*.txt"),Path(__file__).with_name("readiness_cases.txt")]:
        for line in file.read_text(encoding="utf-8-sig").splitlines():
            old.update(key(t) for t in line.split("|"))
    assert not old.intersection(key(r[2]) for r in rows)
    summary=dict(test=sha(source),checkpoint=sha(MODEL),checked=check(rows),groups={})
    details=[]
    with TestClient(app) as client,threadpool_limits(1):
        for group,expected,note in rows:
            gold=[[label,float(n),c] for label,n,c in (part.split(":") for part in expected.split(",") if part)]
            response=client.post("/api/analyze",json={"description":note})
            response.raise_for_status()
            data=response.json()
            assert data["mode"]=="purchases"
            parts=data["results"]
            for part in parts:
                assert note[part["start"]:part["end"]]==part["description"]
                if part["amount_span"]:
                    a,b=part["amount_span"]
                    assert part["start"]<=a<b<=part["end"]
            actual=[[r["category"],r["amount"],r["currency"]] for r in parts]
            stats=summary["groups"].setdefault(group,Counter())
            stats["n"]+=1
            stats["count"]+=len(actual)==len(gold)
            stats["categories"]+=[a[0] for a in actual]==[a[0] for a in gold]
            stats["money"]+=[a[1:] for a in actual]==[a[1:] for a in gold]
            stats["exact"]+=actual==gold
            details.append(dict(group=group,note=note,expected=gold,actual=actual,intent=data.get("intent")))
    assert sha(source)==summary["test"] and sha(MODEL)==summary["checkpoint"]
    if (dest/"summary.json").exists():
        dest=dest/"retest"
    dest.mkdir(parents=True,exist_ok=True)
    for name,obj in [("summary",summary),("predictions",details)]:
        (dest/(name+".json")).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding="utf8")
    print(summary["groups"])


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--followup",action="store_true")
    run(parser.parse_args().followup)
