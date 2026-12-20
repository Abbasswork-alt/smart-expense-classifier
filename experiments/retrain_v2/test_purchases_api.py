import json
import random
from starlette.testclient import TestClient
from threadpoolctl import threadpool_limits
from app.violet_v3 import app
from .purchases import CLASSES, OUT, rows, examples

def evaluate(fresh=False, independent=False, audit=False):
    independent = independent or audit
    rng = random.Random(71)
    report = {}
    original = {t for t,_ in list(examples())[:440]}
    previous = {t for t,_ in list(examples())[:1344]}
    added = {t for t,_ in examples()}
    with TestClient(app) as client, threadpool_limits(1):
        for lang in ('english','arabic'):
            groups = {c:[] for c in CLASSES}
            diagnostic = set()
            for t,c in rows(lang,'validation'):
                if c == "Other":
                    diagnostic.add(t)
                if t not in original:
                    groups[c].append(t)
            diagnostic = set(random.Random(1).sample(sorted(diagnostic),1000))
            report[lang] = {}
            for c,notes in groups.items():
                hits = 0
                sample = rng.sample(sorted(set(notes)),100)
                exclude = previous if fresh or independent else added
                overlap = exclude.intersection(sample)
                if overlap:
                    print("Replacing overlapping notes",lang,c,len(overlap))
                    sample = [s for s in sample if s not in overlap]
                    sample.extend(random.Random(72).sample(sorted(set(notes)-exclude-set(sample)),len(overlap)))
                if fresh or independent:
                    pool = sorted(set(notes)-previous-set(sample))
                    sample = random.Random(812).sample(pool,300)
                    duplicates = added.intersection(sample)
                    if duplicates:
                        print("Replacing exact duplicates",lang,c,len(duplicates))
                        sample = [s for s in sample if s not in duplicates]
                        sample.extend(random.Random(73).sample(sorted(set(pool)-added-set(sample)),len(duplicates)))
                    if independent:
                        pool = sorted(set(pool)-set(sample)-added-diagnostic)
                        sample = random.Random(916).sample(pool,300)
                        if audit:
                            eligible = set(pool)-set(sample)
                            all_notes = sorted({t for t,k in rows(lang,"validation") if k == c})
                            eligible.difference_update(random.Random(31).sample(all_notes,400))
                            if lang == "english":
                                eligible.difference_update(random.Random(1).sample(all_notes,800))
                            sample = random.Random(1013).sample(sorted(eligible),300)
                assert not added.intersection(sample)
                for note in sample:
                    response = client.post('/api/analyze',json=dict(mode='purchases',description=note))
                    response.raise_for_status()
                    results = response.json()['results']
                    hits += len(results)==1 and results[0]['category']==c
                report[lang][c] = hits
                print(lang,c,hits,flush=True)
    filename = 'purchase_fresh_hits_per_300.json' if fresh else 'purchase_recall_per_100.json'
    if independent:
        filename = "purchase_independent_per_300.json"
    if audit:
        filename = "purchase_audit_per_300.json"
    (OUT/filename).write_text(json.dumps(report,indent=2))

if __name__=='__main__':
    evaluate()
