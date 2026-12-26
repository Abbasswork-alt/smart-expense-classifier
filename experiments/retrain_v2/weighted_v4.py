import csv
from pathlib import Path
from collections import Counter
import numpy as np
from src import violet_v3_models as m

v, heads = m.checkpoint(m.MODELS/'retrain_v2/purchases.joblib')
labels = heads[0].classes_
assert all(np.array_equal(h.classes_,labels) for h in heads)
aliases = m.purchase_aliases()
rows = []
for line in Path('data/benchmark/purchase_unseen_v4.txt').read_text(encoding='utf-8-sig').splitlines():
    if line.startswith('['):
        gold = line.strip('[]')
    elif line.strip():
        for lang,note in zip(('en','ar'),line.split('|'),strict=True):
            note = note.strip()
            part, = m.extract(note)
            rows.append((lang,note,part.model_text,gold))
x = v.transform([aliases.get(t.strip().casefold(),t) for _,_,t,_ in rows])
assert x.getnnz(axis=1).min()>0
probs = [h.predict_proba(x) for h in heads]
def vote(weights):
    return labels[np.argmax(sum(w*p for w,p in zip(weights,probs)),axis=1)]
base = vote([1,1,1])
weighted = vote([40,15,45])
truth = np.array([r[-1] for r in rows])
assert len(rows)==560
individual = [labels[p.argmax(axis=1)] for p in probs]
out = Path('reports/pe_phase1/weighted_v4_parser.csv')
with out.open('w',encoding='utf-8-sig',newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['language','note','model_text','expected','equal','weighted','LR','NB','MLP','votes_for_expected'])
    for i,row in enumerate(rows):
        preds = [p[i] for p in individual]
        writer.writerow([*row,base[i],weighted[i],*preds,preds.count(truth[i])])
for pred in [base,weighted]:
    print(sum(pred==truth),sum(pred[::2]==truth[::2]),sum(pred[1::2]==truth[1::2]))
miss = base!=truth
print('fixed',sum(miss & (weighted==truth)),'lost',sum(~miss & (weighted!=truth)))
print(Counter(truth[miss]),Counter(zip(truth[miss],base[miss])).most_common(6))
print(Counter((np.array(individual)==truth).sum(axis=0)[miss]))
print('unanimous wrong',sum(miss & (individual[0]==individual[1]) & (individual[0]==individual[2])))
# Replay both sets of scores through the app to check postprocessing.
for weights,pred in [([1,1,1],base),([40,15,45],weighted)]:
    scores = sum(w*p for w,p in zip(weights,probs))/sum(weights)
    lookup = {row[2]:dict(zip(labels,s)) for row,s in zip(rows,scores)}
    from unittest.mock import patch
    with patch.object(m,'purchase_predictions',lambda texts: (lookup[t] for t in texts)):
        for row,label in zip(rows,pred):
            assert [r['category'] for r in m.analyze(row[1],'purchases')['results']]==[label]
for c in labels:
    print(c,sum((truth==c)&miss),sum((truth==c)&(weighted!=truth)))
