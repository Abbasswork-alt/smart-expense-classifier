"""Exercise the repository training CLI on diagnostic-only partitions."""
import hashlib, json, os, subprocess, sys, time
from pathlib import Path
import pandas as pd
import joblib
import numpy as np
from sklearn.metrics import accuracy_score
from sklearn.model_selection import GroupShuffleSplit
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from experiments.train_unified import read_dataset
from src.text_processing import clean_text
OUT=Path(sys.argv[1]).resolve()/"cli"
OUT.mkdir(exist_ok=False)
rows=read_dataset()
# Never give the trainer the project's final test examples. The CLI requires a test partition.
train=pd.concat([g.sample(min(35,len(g)),random_state=42) for _,g in rows[rows.split=="train"].groupby(["source","target_category"])])
dev=pd.concat([g.sample(min(28,len(g)),random_state=42) for _,g in rows[rows.split=="validation"].groupby(["source","target_category"])])
left,right=next(GroupShuffleSplit(n_splits=1,test_size=.5,random_state=42).split(dev,groups=dev.family))
val=dev.iloc[left].copy()
probe=dev.iloc[right].copy()
probe["split"]="test"
csv=OUT/"diagnostic_only.csv"
pd.concat([train,val,probe])[["description","source","target_category","split","family"]].to_csv(csv,index=False)
t=time.perf_counter()
r=subprocess.run([sys.executable,"-B","-X","utf8",str(ROOT/"experiments/train_unified.py"),"--dataset",str(csv),"--output-model",str(OUT/"pipeline.joblib"),"--output-metrics",str(OUT/"cli_metrics.json")],capture_output=True,text=True,encoding="utf8",env={**os.environ,"OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","PYTHONDONTWRITEBYTECODE":"1"})
(OUT/"log.txt").write_text(r.stdout+r.stderr,encoding="utf8")
if r.returncode:raise RuntimeError(r.stderr)
metrics=json.loads((OUT/"cli_metrics.json").read_text())
m=joblib.load(OUT/"pipeline.joblib")
observed=accuracy_score(probe.target_category,m.predict(probe.description))
data=dict(exit_code=r.returncode,seconds=time.perf_counter()-t,train=len(train),validation=len(val),diagnostic_only_test=len(probe),selected_C=m["classifier"].C,recorded=metrics["test"]["overall"]["accuracy"],independent=observed,match=abs(observed-metrics["test"]["overall"]["accuracy"])<1e-12,hash_matches=hashlib.sha256(csv.read_bytes()).hexdigest()==metrics["dataset_sha256"])
(OUT/"check.json").write_text(json.dumps(data,indent=2),encoding="utf8")
print(data)

