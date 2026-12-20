import json, random, re, itertools, collections
from experiments.phase6_freeze import DATA, ROOT, sha, verify
verify()
from experiments.lebanese_eval import synthetic
from src.text_processing import clean_text

rng = random.Random(61219)
languages = ["english","lebanese_arabic","arabizi","mixed"]
scenarios = "single shared_verb repeated correction negation cancellation mixed_currency distraction typo simulated_asr".split()
frames = [
    ("I paid "," and "," sorry, I meant ","I skipped {} but paid ","I cancelled my order for ","at the pharmacy I paid "," for "),
    ("دفعت "," و"," قصدي ","ما اشتريت {} بس دفعت ","لغيت طلب ","بالصيدلية دفعت "," حق "),
    ("dafa3et "," w "," 2asde ","ma shtaret {} bas dafa3et ","laghet talab ","bel saydaliye dafa3et "," 3a "),
    ("دفعت "," and "," قصدي ","ما اشتريت {} بس دفعت ","لغيت طلب ","بالصيدلية دفعت "," for ")]
pool = collections.defaultdict(list)
for line in (DATA/"items.txt").read_text(encoding="utf-8-sig").splitlines():
    if line.startswith("# "):
        category=line[2:]
    else:
        terms=line.split("|")
        assert len(terms)==3 and all(terms)
        pool[category].append(terms)
assert len(pool)==7 and all(len(a)==20 for a in pool.values())
known=set()
for lang in languages[:1]+["arabic","mixed"]:
    with open("data/scaled/conversations_v3/"+lang+".jsonl","rb") as f:
        for line in itertools.islice(f,180000):
            r=json.loads(line)
            assert r["split"] in ("train","validation")
            known.update(clean_text(e["item"]) for e in r["expenses"])
phrases={clean_text(x) for items in pool.values() for row in items for x in row}
overlap=phrases & known
print("overlap",overlap)
for k in pool:
    pool[k]=[row for row in pool[k] if all(clean_text(x) not in known for x in row)]
    assert len(pool[k])>=12
labels=list(pool)
seen=set()
rows=[]
def make(lang,scenario,category):
    lead,join,rev,neg,cancel,context,link=frames[lang]
    mode=0 if lang==3 else lang
    def item(cat,i):
        return rng.choice(pool[cat])[1 if lang==3 and i==1 else mode]
    first=item(category,0)
    other=rng.choice([k for k in labels if k!=category])
    if scenario=="cancellation":
        return cancel+first+" "+rng.choice(["$","USD "])+str(rng.randint(2,120)),[]
    if scenario=="negation":
        lead=neg.format(item(other,1))
    if scenario=="distraction":
        lead=context
    if scenario in ("typo","simulated_asr"):
        candidates=[i for i in range(1,len(first)-1) if first[i-1:i+2].isalpha()]
        if not candidates:
            return None
        pos=rng.choice(candidates)
        if scenario=="typo":
            first=first[:pos]+first[pos+1:]
        else:
            first=first.replace(" ","",1) if " " in first else first[:pos]+" "+first[pos:]
    purchases=[(category,first)]
    if scenario in ("shared_verb","repeated","mixed_currency"):
        cat=category if scenario=="repeated" else other
        purchases.append((cat,item(cat,1)))
        if purchases[0][1]==purchases[1][1]:
            return None
        if scenario=="shared_verb":
            purchases.append((rng.choice(labels),None))
            purchases[-1]=(purchases[-1][0],item(purchases[-1][0],2))
    desc=""
    events=[]
    usd=rng.choice([True,False])
    prefix=rng.choice([True,False])
    for i,(cat,word) in enumerate(purchases):
        if i:
            desc+=join
            usd=not usd if scenario=="mixed_currency" else usd
        start=len(desc)
        if not i:
            desc+=lead
        unit="USD" if usd else "LBP"
        scale=1 if usd else 50000
        value=rng.randint(2,96)*scale
        def money(n):
            return (("$"+str(n)) if usd else str(n)+(" ليرة" if lang==1 else " LBP"))
        if not prefix:
            a=len(desc)
            desc+=word+" "
        if scenario=="correction":
            desc+=money(value+scale)+rev
        b=len(desc)
        desc+=money(value)
        price_end=len(desc)
        if prefix:
            desc+=link
            a=len(desc)
            desc+=word
        events.append(dict(category=cat,start=start,end=len(desc),item=word,item_span=[a,a+len(word)],
                           amount=value,currency=unit,amount_span=[b,price_end]))
    return desc,events

for lang,language in enumerate(languages):
    for j,scenario in enumerate(scenarios):
        for i in range(250):
            for attempt in range(1000):
                pair=make(lang,scenario,labels[(i+j+lang)%7])
                if pair and pair[0].casefold() not in seen:
                    break
            else:
                raise RuntimeError(scenario)
            desc,events=pair
            seen.add(desc.casefold())
            for e in events:
                assert desc[slice(*e["item_span"])]==e["item"]
                assert str(e["amount"]) in desc[slice(*e["amount_span"])]
            rows.append(dict(record_id=f"s6-{len(rows)+1:05}",origin="synthetic",language=language,
                             scenario=scenario,description=desc,expenses=events))
assert len(rows)==len(seen)==10000
rng.shuffle(rows)
with (DATA/"stress.jsonl").open("x",encoding="utf8") as f:
    for r in rows:
        print(json.dumps(r,ensure_ascii=False),file=f)
with (ROOT/"benchmark.json").open("x",encoding="utf8") as f:
    json.dump(dict(seed=61219,retained={k:len(v) for k,v in pool.items()},excluded_terms=sorted(overlap),
        files={str(p):sha(p) for p in [ROOT/"model.json",DATA/"stress.jsonl",DATA/"items.txt",
        __import__("pathlib").Path(__file__)]}),f,indent=2,ensure_ascii=False)
print("locked",sha(ROOT/"benchmark.json"))
