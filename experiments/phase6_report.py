"""Validate generated gold and decompose Phase 6 failures."""
from collections import Counter, defaultdict
import json
from experiments.phase6_freeze import DATA, ROOT, sha


def records(path):
    with path.open(encoding="utf8") as stream:
        for line in stream:
            yield json.loads(line)


def check():
    rows=list(records(DATA/"stress.jsonl"))
    assert len({r["description"].casefold() for r in rows})==len({r["record_id"] for r in rows})==len(rows)==10000
    cells=Counter((r["language"],r["scenario"]) for r in rows)
    assert len(cells)==40 and set(cells.values())=={250}
    counts=Counter()
    for r in rows:
        t=r["description"]
        expected={"shared_verb":3,"repeated":2,"mixed_currency":2,"cancellation":0}.get(r["scenario"],1)
        assert len(r["expenses"])==expected and len(t)<=1000
        end=0
        for e in r["expenses"]:
            a,b=e["item_span"]
            i,j=e["amount_span"]
            assert end<=e["start"]<=min(a,i) and max(b,j)<=e["end"]<=len(t)
            assert b<=i or j<=a
            assert t[a:b]==e["item"]
            assert t[i:j] in (["$"+str(e["amount"])] if e["currency"]=="USD" else
                              [str(e["amount"])+suffix for suffix in [" LBP"," ليرة"]])
            end=e["end"]
            counts[e["category"]]+=1
    assert len(counts)==7 and sum(counts.values())==13000
    print(counts)
    return rows


def summarize(rows):
    report=json.loads((ROOT/"scores.json").read_text())
    scores=report["scores"]
    issues={r["record_id"]:r["issues"] for r in records(ROOT/"scores.jsonl")}
    summary=defaultdict(Counter)
    examples=defaultdict(list)
    for r,p in zip(rows,records(ROOT/"predictions.jsonl"),strict=True):
        key=r["record_id"]
        assert key==p["record_id"]
        errors=issues.get(key,[])
        kinds={x[0] for x in errors}
        events=r["expenses"]
        assert len(events)==len(p["fixed"])
        aligned=0
        for e,part in zip(events,p["parts"]):
            price=part["price"]
            if (price and part["start"]<=e["item_span"][0] and part["end"]>=e["item_span"][1]
                and [price["start"],price["end"]]==e["amount_span"]
                and price["value"]==e["amount"] and price["currency"]==e["currency"]):
                aligned+=1
        bucket=("separation" if kinds & {"extra_purchase","missed_purchase"} else
                "price" if kinds & {"wrong_currency","wrong_amount"} else
                "category" if kinds else "correct")
        for group in ("overall","language/"+r["language"],"scenario/"+r["scenario"]):
            c=summary[group]
            c[bucket]+=1
            c["attached"]+=aligned
            c["strict"]+=not errors and aligned==len(events)
        if errors and len(examples[bucket])<8:
            examples[bucket].append(dict(row=r,prediction=p,issues=errors))
    lines=["# Phase 6 · Frozen bilingual pilot", "",
        "10,000 synthetic conversations, 13,000 purchases, 1,000 cancellations. Each language and scenario combination has 250 unique texts. The 134 retained concepts have English, Lebanese Arabic and Arabizi forms. Mixed examples switch scripts. Prices are illustrative.",
        "", "## What failed first", "",
        "Each conversation counts once. Separation takes precedence over price, then category. Category-only failures have correct item coverage, amounts and currencies. Attached requires the ordered purchase and exact effective price offsets. Fixed-span F1 uses the original annotated clause with app focusing. Exact match uses extracted purchases, values, currencies and categories. Strict match also checks price offsets.",
        "", "|Slice|Macro-F1|Exact|Strict|Separation|Price|Category only|Attached|",
        "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for group in sorted(summary,key=lambda k:(k!="overall",k)):
        c=summary[group]
        s=scores[group]
        n=s["conversations"]
        assert c["correct"]==round(s["exact_match"]*n)
        assert c["attached"]==(s["attached"] or 0)
        f1="—" if s["macro_f1"] is None else f'{s["macro_f1"]:.2%}'
        lines.append(f'|{group}|{f1}|{s["exact_match"]:.2%}|{c["strict"]/n:.2%}|{c["separation"]}|{c["price"]}|{c["category"]}|{c["attached"]}/{s["spans"]}|')
    lines+=["","## Fixed purchase clauses","","|Gold|Support|Recall|F1|Largest confusion|","|---|---:|---:|---:|---|"]
    for y,row in sorted(report["confusion"].items(),key=lambda x:scores["overall"]["f1"][x[0]]):
        n=sum(row.values())
        count,pred=max((v,k) for k,v in row.items() if k!=y)
        lines.append(f'|{y}|{n}|{row.get(y,0)/n:.2%}|{scores["overall"]["f1"][y]:.2%}|{pred or "unclassified"} ({count})|')
    probe=json.loads((ROOT/"clean_items.json").read_text(encoding="utf8"))
    lines+=["","## Clean item names", "",
            "These are the same 134 retained concepts per language without surrounding context, simulated errors or prices. Mixed conversations have no separate translation. Scores are concept-balanced within language, so the difference from conversation scores is descriptive.", ""]
    for language, result in probe.items():
        lines.append(f'- {language} — {result["macro_f1"]:.2%} macro-F1')
    lines+=["","## Limits and reproduction","",
        "The benchmark is authored, templated and unreviewed. Some phrases are artificial. Simulated ASR changes spacing only. Distraction uses a pharmacy location. Exact normalized overlap screening covers v3 train and validation item strings only. It cannot establish novel meanings or exclude prior exposure through pretraining. No original test rows were loaded. Retain this run as a development baseline once errors have been inspected.",
        "", "From the project root run the following commands with the original local snapshot and environment. The freeze and build commands are intentionally one-time. The model and benchmark manifests record the input hashes. scores.jsonl contains all failures by ID and predictions.jsonl contains all outputs.",
        "", "~~~","python -m experiments.phase6_score","python -m experiments.phase6_probe","python -m experiments.phase6_report","~~~"]
    (ROOT/"report.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    (ROOT/"examples.json").write_text(json.dumps(examples,ensure_ascii=False,indent=2),encoding="utf8")
    (ROOT/"results.sha256").write_text("".join(sha(ROOT/name)+"  "+name+"\n" for name in
        ["model.json","benchmark.json","scores.json","scores.jsonl","predictions.jsonl","report.md","examples.json","clean_items.json"]))


if __name__=="__main__":
    summarize(check())
