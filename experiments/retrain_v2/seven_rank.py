import csv
from itertools import product
from pathlib import Path
import numpy as np

root=Path('reports/pe_seven')
d=np.load(root/'scores.npz')
names=['LR','NB','MLP','SVM','Cat','XGB','LGB']
p=np.stack([d[n] for n in names])
val=d['version']<4
truth=d['truth']
def grid(n,k):
    if k==1:
        yield (n,)
        return
    for i in range(n+1):
        for tail in grid(n-i,k-1):
            yield (i,*tail)
weights=set(grid(10,7)) | (set(product(range(2),repeat=7))-{(0,)*7})
results=[]
for w in sorted(weights):
    scores=sum(a*b for a,b in zip(w,p) if a)
    hit=scores.argmax(1)==truth
    results.append([*w,int(hit[val].sum()),int(hit[~val].sum())])
results.sort(key=lambda r:(-r[-2],np.count_nonzero(r[:7])))
with (root/'ranking.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(names+['v2_v3_correct','v4_correct'])
    writer.writerows(results)
print(names,val.sum(),(~val).sum(),len(results))
print(results[:5])
print('equal',next(r for r in results if max(r[:7])==1))
for r in results:
    if sum(r[:7])==1 or r[:7]==[1,1,1,0,0,0,0]: print(r)
print('v4 exploratory',max(results,key=lambda r:r[-1]))
