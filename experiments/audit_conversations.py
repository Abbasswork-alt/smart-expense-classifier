"""Read and validate the saved JSONL, separately from rendering and extraction."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from experiments.build_conversations import OUT, QUOTAS, existing, file_hash, lexicon
from src.scenario_generation import LANGUAGES, SPLITS, digest
from src.text_processing import clean_text


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def audit(root):
    m=json.loads((root/"manifest.json").read_text())
    for path,sha in m["source_hashes"].items():
        check(file_hash(Path(path))==sha,path)
    catalog={v["id"]:v for v in lexicon().values()}
    report={}
    global_keys=set()
    for lang in LANGUAGES:
        path=root/(lang+".jsonl")
        check(file_hash(path)==m["files"][lang]["sha256"],lang)
        prior=existing(lang)
        counts,labels,sizes,reasons,units=Counter(),Counter(),Counter(),Counter(),Counter()
        concepts=set()
        maximum=long_notes=0
        with path.open(encoding="utf8") as rows:
            for line in rows:
                row=json.loads(line)
                text=row["description"]
                uid=row["record_id"]
                key=digest(clean_text(text),32)
                check(uid=="cv3-"+key and key not in global_keys and key.encode() not in prior,uid)
                global_keys.add(key)
                check(row["origin"]=="synthetic" and row["language"]==lang and len(text)<=1000,uid)
                check(bool(re.search("[A-Za-z]",text))==(lang!="arabic"),uid)
                check(bool(re.search("[ء-ي]",text))==(lang!="english"),uid)
                split=row["split"]
                kind=row["scenario"]
                ev=row["expenses"]
                ignored=row["ignored_mentions"]
                counts[split+"/"+kind]+=1
                sizes[len(ev)]+=1
                n=len(text.split())
                maximum=max(n,maximum)
                long_notes+=n>=30
                check(kind!="long_context" or n>=30,uid)
                check(len(ev)==row["expense_count"] and (not ev)==(kind=="no_expense"),uid)
                check(len(ev)>=2 if kind in {"code_switch","shared_verb","same_category"} else len(ev)<=1,uid)
                if kind=="same_category":
                    check(len({e["category"] for e in ev})==1,uid)
                end=0
                for e in ev:
                    c=catalog[e["concept_id"]]
                    concepts.add(e["concept_id"])
                    check(c["split"]==split and c["category"]==e["category"],uid)
                    check(end<=e["start"]<e["end"]<=len(text),uid)
                    end=e["end"]
                    for field,span in (("item","item_span"),("amount_text","amount_span")):
                        a,b=e[span]
                        check(e["start"]<=a<b<=end and text[a:b]==e[field],uid)
                    check(e["amount"]>0 and e["currency"] in {"USD","LBP",None},uid)
                    if e["currency"] is None:
                        check(kind=="shared_verb",uid)
                    if kind=="simulated_asr":
                        a,b=e["item_span"]
                        check(row["clean_transcript"]==text[:a]+e["canonical_item"]+text[b:]!=text,uid)
                    else:
                        check(e["item"]==e["canonical_item"] and e["item"] in sum(c["forms"],[]),uid)
                    labels[e["category"]]+=1
                    units[e["currency"] or "unstated"]+=1
                check(len(ignored)==int(kind in ("no_expense","negation","personal_share","correction")),uid)
                for x in ignored:
                    reasons[x["reason"]]+=1
                    check(text[x["start"]:x["end"]]==x.get("item",x.get("text")),uid)
                    if "concept_id" in x:
                        check(catalog[x["concept_id"]]["split"]==split and (not ev or x["end"]<=ev[0]["start"]),uid)
                    else:
                        check(x["currency"]==ev[0]["currency"] and ev[0]["amount"]!=x["amount"],uid)
                        check(x["end"]<=ev[0]["amount_span"][0],uid)
                        if kind=="personal_share":
                            check(x["amount"]>ev[0]["amount"],uid)
        for kind,quota in QUOTAS.items():
            for split,pct in zip(SPLITS,[80,10,10]):
                check(counts[split+"/"+kind]==quota[lang=="mixed"]*pct//100,(lang,split,kind))
        check(sum(counts.values())==200000 and len(concepts)==len(catalog),lang)
        report[lang]=dict(rows=sum(counts.values()),expense_counts=sizes,labels=labels,units=units,
                          max_words=maximum,at_least_30_words=long_notes,concepts=len(concepts),ignored=reasons)
        print(lang,report[lang],flush=True)
        del prior
    (root/"audit.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,default=OUT)
    audit(p.parse_args().output)
