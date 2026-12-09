"""Additional scaling, malformed matrix and concurrent-service probes. No final test inference."""
import os,sys,json,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
for n in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):os.environ[n]="1"
import joblib,numpy as np,pandas as pd
from sklearn.base import clone
from sklearn.metrics import f1_score
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
out=Path(sys.argv[1]).resolve()
target=out/"stress.json"
if target.exists():raise FileExistsError(target)
df=pd.read_csv(ROOT/"data/scaled/v1/training_unified.csv",keep_default_na=False)
def subset(split,n):
    return pd.concat([g.sample(min(n,len(g)),random_state=501) for _,g in df[df.split==split].groupby(["source","target_category"])]).sample(frac=1,random_state=501)
v=subset("validation",40)
deployed=joblib.load(ROOT/"models/unified.joblib")
sizes=[]
for n in (28,55,110):
    tr=subset("train",n)
    t=time.perf_counter()
    est=clone(deployed).fit(tr.description,tr.target_category)
    sizes.append(dict(rows=len(tr),seconds=time.perf_counter()-t,train_f1=f1_score(tr.target_category,est.predict(tr.description),average="macro"),validation_f1=f1_score(v.target_category,est.predict(v.description),average="macro")))
malformed={}
for value in (float("nan"),float("inf")):
    x=deployed["features"].transform(["pizza"])
    x.data[0]=value
    try: deployed["classifier"].predict_proba(x);malformed[str(value)]="accepted"
    except ValueError:malformed[str(value)]="rejected ValueError"
q=deployed.predict_proba(v.description)
confidence=q.max(axis=1)
mask=confidence>=.6
correct=deployed.classes_[q.argmax(axis=1)]==v.target_category.to_numpy()
def post(mode):
    text="طلبت pizza للبيت" if mode!="english" else "Lunch at the sandwich shop"
    req=urllib.request.Request("http://127.0.0.1:8543/api/analyze",data=json.dumps(dict(mode=mode,description=text)).encode(),headers={"Content-Type":"application/json"})
    t=time.perf_counter()
    with urllib.request.urlopen(req,timeout=45) as res: item=json.load(res)["results"][0]
    return dict(mode=mode,seconds=time.perf_counter()-t,category=item["category"],confidence=item["score"])
with ThreadPoolExecutor(4) as pool: batched=list(pool.map(post,["unified"]*12))
specialists=[post(m) for m in ("english","arabic","mixed")]
target.write_text(json.dumps(dict(learning_sizes=sizes,invalid=malformed,review=dict(accepted=int(sum(mask)),correct_accepted=int(sum(mask&correct)),flagged=int(sum(~mask)),wrong_flagged=int(sum(~mask&~correct))),concurrent=batched,specialists=specialists),indent=2))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
for metric,label in (("train_f1","Train"),("validation_f1","Validation")):plt.plot([s["rows"] for s in sizes],[s[metric] for s in sizes],marker="o",label=label)
plt.ylim(0,1.02);plt.xlabel("Stratified training examples");plt.ylabel("Macro-F1");plt.legend();plt.tight_layout();plt.savefig(out/"sample_learning_curve.png")
print(target.read_text()[:1200])

