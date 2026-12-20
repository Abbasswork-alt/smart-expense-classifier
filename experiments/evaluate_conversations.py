"""Compare splitters on validation only. No training or tuning on test examples."""
import csv
import subprocess
import sys
import json
from collections import Counter, defaultdict
from pathlib import Path

from experiments.legacy_splitter import purchase_segments as old_split
from src.conversation import extract
from src.scenario_generation import LANGUAGES
from src.unified_review import decisions, serving_threshold

BASE = Path("data/scaled")
REPORT = Path("reports/conversation_validation.json")


def check_v2(lang):
    counts = defaultdict(Counter)
    with (BASE/"lebanon_v2"/(lang+".csv")).open(encoding="utf-8-sig",newline="") as f:
        for row in csv.reader(f):
            if row[5]=="test":
                break
            if row[5]!="validation":
                continue
            text=row[1]
            gold=[text[a:b] for _,a,b in json.loads(row[12])]
            stats=counts["single" if len(gold)==1 else "multiple"]
            stats["rows"]+=1
            for name,parts in (("old",old_split(text)),("new",[p.description for p in extract(text)])):
                stats[name+"_count"]+=len(parts)==len(gold)
                stats[name+"_exact"]+=parts==gold
    return counts


def check_v3(lang):
    counts = defaultdict(Counter)
    pending=[]
    threshold=serving_threshold()

    def score():
        if not pending:
            return
        texts=[p.model_text for _,ps,_ in pending for p in ps]
        preds=iter(decisions(texts,threshold))
        for scenario,ps,events in pending:
            labels=[next(preds)[0] for p in ps]
            for name in (scenario,"all"):
                stat=counts[name]
                stat["rows"]+=1
                stat["expenses"]+=len(events)
                stat["new_count"]+=len(ps)==len(events)
                if len(ps)!=len(events):
                    continue
                pairs=list(zip(ps,events))
                aligned=all(p.start<=e["item_span"][0] and p.end>=e["item_span"][1] for p,e in pairs)
                amounts=all(p.price and p.price.value==e["amount"] and p.price.currency==e["currency"]
                            and [p.price.start,p.price.end]==e["amount_span"] for p,e in pairs)
                stat["aligned"]+=aligned
                stat["aligned_amounts"]+=aligned and amounts
                if aligned:
                    stat["correct_labels"]+=sum(y==e["category"] for y,e in zip(labels,events))
                stat["all_fields"]+=aligned and amounts and labels==[e["category"] for e in events]
        pending.clear()

    with (BASE/"conversations_v3"/(lang+".jsonl")).open(encoding="utf8") as f:
        for line in f:
            if '"split":"train"' in line:
                continue
            row=json.loads(line)
            if row["split"]=="test":
                break
            if row["split"]!="validation":
                continue
            text=row["description"]
            kind=row["scenario"]
            old_ok=len(old_split(text))==row["expense_count"]
            counts[kind]["old_count"]+=old_ok
            counts["all"]["old_count"]+=old_ok
            pending.append((kind,extract(text),row["expenses"]))
            if len(pending)>=512:
                score()
    score()
    return counts


if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1] in LANGUAGES:
        lang=sys.argv[1]
        print(json.dumps({"v2":check_v2(lang),"v3":check_v3(lang)}))
        sys.exit()
    jobs={lang:subprocess.Popen([sys.executable,"-m","experiments.evaluate_conversations",lang],
                                stdout=subprocess.PIPE) for lang in LANGUAGES}
    report={}
    for lang,job in jobs.items():
        output,_=job.communicate()
        if job.returncode:
            raise RuntimeError(f"Evaluation failed for {lang}")
        report[lang]=json.loads(output)
        print(lang,report[lang]["v2"],report[lang]["v3"]["all"],flush=True)
    REPORT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
