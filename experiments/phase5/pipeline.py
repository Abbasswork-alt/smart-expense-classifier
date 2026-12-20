"""Seeded smoke sample of full conversations. Score *all* expense fields per note."""
from pathlib import Path
import csv,json,random,time
from src.violet_v3_models import analyze
from experiments.phase5.compare import OUT

def assess():
    sample=[]
    rng=random.Random(525)
    for lang in ('arabic','english','mixed'):
        with Path('data/scaled/conversations_v3',lang+'.jsonl').open(encoding='utf8') as f:
            rows=[s for s in f if '"split":"validation"' in s]
        sample.extend(map(json.loads,rng.sample(rows,100)))
    result={}
    for mode in ('multiple','phase5'):
        correct=0
        mistakes=[]
        elapsed=[]
        for row in sample:
            start=time.perf_counter()
            pred=analyze(row['description'],mode)['results']
            elapsed.append(time.perf_counter()-start)
            fields=lambda group:[[x[k] for k in ('category','amount','currency')] for x in group]
            gold=fields(row['expenses'])
            actual=fields(pred)
            if gold==actual:
                correct+=1
            else:
                mistakes.append([row['record_id'],row['language'],gold,actual])
        result[mode]=dict(exact=correct,notes=len(sample),median_ms=1000*sorted(elapsed)[150],
                          p95_ms=1000*sorted(elapsed)[284],errors=mistakes)
        print(mode,correct,len(sample),flush=True)
    (OUT/'pipeline.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':
    assess()
