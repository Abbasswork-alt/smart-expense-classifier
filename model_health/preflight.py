"""Read-only preflight for Violet. Run with project Python -B from any directory."""
import os
import sys
sys.dont_write_bytecode = True
for name in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[name]="1"
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib, json, platform, subprocess, threading, time, warnings
import joblib, numpy as np, pandas as pd, psutil, sklearn
from scipy.special import softmax
from sklearn.base import clone
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, log_loss
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.exceptions import ConvergenceWarning
from sklearn.neighbors import NearestNeighbors
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from src.text_processing import clean_text
from src.dataset import CATEGORIES
from src.violet_v3_models import purchase_segments, analyze
from src.unified_review import decisions, serving_threshold
from experiments.train_unified import read_dataset

OUT=HERE/datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%S%fZ")
OUT.mkdir()
D=ROOT/"data/scaled/v1"
M=ROOT/"models/unified.joblib"
labels=sorted(CATEGORIES)
now=time.perf_counter
def dump(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,default=lambda x:x.item()),encoding="utf8")
def digest(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def score(y,p):
    return dict(acc=accuracy_score(y,p),f1=f1_score(y,p,labels=labels,average="macro",zero_division=0))
def gpu():
    try:
        return subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.total,memory.used,utilization.gpu","--format=csv,noheader"],text=True,timeout=8).strip()
    except (OSError,subprocess.SubprocessError): return "unavailable"
# Predeclared gates: zero structural violations/known split overlaps; finite normalized
# logits/probabilities; gradient error <1e-6, checkpoint delta <=1e-7; tiny fit >=.99;
# shuffled macro-F1 <.25 and real > shuffled+.15; all 7 predicted; smoke macro-F1
# > majority+.15, per-class recall >=.50; fixed-data seed F1 range <=.02; >=.90
# exact ordered multi labels on synthetic validation and >=.90 on an authentic holdout
# for a generalization claim. Optimizer must converge within production iteration cap.
print(OUT,flush=True)
proc=psutil.Process()
start=now()
initial_cpu=sum(proc.cpu_times()[:2])
peaks={}
phase="integrity"
stop=threading.Event()
def sample():
    while not stop.is_set():
        key=phase
        peaks[key]=max(peaks.get(key,0),proc.memory_info().rss)
        stop.wait(.05)
threading.Thread(target=sample,daemon=True).start()
files=[M,ROOT/"data/unified_expenses.csv",D/"training_unified.csv",D/"expenses.jsonl",ROOT/"reports/expense_audit/review_policy.json"]
hashes={p.name:digest(p) for p in files}
manifest=json.loads((D/"manifest.json").read_text())
t=now()
legacy=read_dataset()
raw=pd.read_csv(D/"training_unified.csv",keep_default_na=False)
load_s=now()-t
t=now()
df=read_dataset(D/"training_unified.csv")
normalize_s=now()-t
df["record_id"]=raw.record_id
del raw
def cross(k):return int((df.groupby(k).split.nunique()>1).sum())
by_id=df.set_index("record_id")
bad=Counter()
known={}
concept_label={}
multi=[]
rng=np.random.default_rng(42)
seen=Counter()
ids=set()
canonical=Counter()
for line in (D/"expenses.jsonl").open(encoding="utf8"):
    r=json.loads(line); ev=r["events"]; rid=r["record_id"]; text=r["description"]; split=r["split"]; n=len(ev)
    bad["duplicate_id"]+=rid in ids;ids.add(rid)
    canonical[(r["language"],split,n)]+=1
    cats=[e["category"] for e in ev]
    bad["labels"]+=not (1<=n<=4 and r["event_count"]==n and set(cats)<=CATEGORIES and sorted(set(cats))==sorted(r["categories"]) and len(set(cats))==n and r["target_category"]==(cats[0] if n==1 else None))
    end=0
    for e in ev:
        bad["span"]+=not(end<=e["start"]<e["end"]<=len(text) and text[e["start"]:e["end"]]==e["text"])
        end=e["end"]
        bad["concept_label"]+=concept_label.setdefault(e["concept_id"],e["category"])!=e["category"]
    for key in [("family",r["family"]),("parallel",r["parallel_id"]),*(("concept",e["concept_id"]) for e in ev),*(("frame",f) for f in r["frame_ids"])]:
        bad["cross_"+key[0]]+=known.setdefault(key,split)!=split
    if n==1:
        if rid not in by_id.index:bad["missing_export"]+=1
        else:
            # Scalar column accesses avoid creating a Series for each row.
            for col,val in [("description",text),("split",split),("target_category",cats[0])]:
                bad["export_"+col]+=by_id.at[rid,col]!=val
    if n>1 and split=="validation":
        lang=r["language"];seen[lang]+=1
        k=int(rng.integers(seen[lang]))
        if seen[lang]<=100:multi.append(r)
        elif k<100:
            # Replace a sample within this language's reservoir.
            pos=[i for i,v in enumerate(multi) if v["language"]==lang][k]
            multi[pos]=r
issues={k:int(v) for k,v in bad.items() if v}
manifest_ok={k:hashes[k]==manifest["files"][k]["sha256"] for k in ["training_unified.csv","expenses.jsonl"]}
base=dict(hashes=hashes,manifest_match=manifest_ok,canonical_rows=len(ids),canonical_counts={":".join(map(str,k)):v for k,v in canonical.items()},legacy_rows=len(legacy),export_rows=len(df),structural_issues=issues,duplicate_export_ids=int(df.record_id.duplicated().sum()),normalized_cross=cross("key"),family_cross=cross("family"),normalized_duplicates=int(df.key.duplicated().sum()),label_conflicts=int((df.groupby("key").target_category.nunique()>1).sum()),splits=df.split.value_counts().to_dict(),raw_train_counts=df[df.split=="train"].target_category.value_counts().to_dict(),legacy_train_counts=legacy[legacy.split=="train"].target_category.value_counts().to_dict(),load_s=load_s,load_and_normalize_s=normalize_s)
dump("integrity.json",base)
print("Integrity finished",flush=True)
phase="features"
model=joblib.load(M)
def subset(split,n):
    parts=[]
    for _,g in df[df.split==split].groupby(["source","target_category"]):
        parts.append(g.sample(min(len(g),n),random_state=501))
    return pd.concat(parts).sample(frac=1,random_state=501).reset_index(drop=True)
train=subset("train",110);valid=subset("validation",40)
feat=clone(model["features"])
t=now();x=feat.fit_transform(train.description);ft=now()-t
t=now();v=feat.transform(valid.description);vt=now()-t
y=train.target_category;z=valid.target_category
def fit(x,y,seed=42,iters=500):
    est=clone(model["classifier"]).set_params(random_state=seed,max_iter=iters)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always",ConvergenceWarning)
        t=now();est.fit(x,y);duration=now()-t
    return est,duration,[str(a.message) for a in w]
phase="solver"
gpu_before=gpu(); cpu0=sum(proc.cpu_times()[:2])
clf,secs,warn=fit(x,y)
cpu_fit=sum(proc.cpu_times()[:2])-cpu0
pred=clf.predict(v)
p=clf.predict_proba(v)
loss=lambda est,xx,yy:log_loss(yy,est.predict_proba(xx).astype(float),labels=labels)
curve=[]
for it in (1,4,16,64):
    e,_,_=fit(x,y,iters=it)
    curve.append(dict(budget=it,actual=int(e.n_iter_[0]),train_loss=loss(e,x,y),val_loss=loss(e,v,z),**score(z,e.predict(v))))
curve.append(dict(budget=500,actual=int(clf.n_iter_[0]),train_loss=loss(clf,x,y),val_loss=loss(clf,v,z),**score(z,pred)))
pd.DataFrame(curve).to_csv(OUT/"curve.csv",index=False)
ii=train.groupby("target_category").head(8).index
tiny=fit(x[ii],y.iloc[ii])[0]
one=fit(x[ii],y.iloc[ii],iters=1)[0]
logits=np.asarray(v@clf.coef_.T+clf.intercept_)
# Independent finite difference of one batch cross-entropy plus the SAGA L2 penalty.
xb=x[ii].astype(float); yi=np.searchsorted(labels,y.iloc[ii]); w=one.coef_.astype(float); b=one.intercept_.astype(float)
def objective(w):
    q=softmax(xb@w.T+b,axis=1)
    return -np.log(q[np.arange(len(yi)),yi]).mean()+np.sum(w*w)/(2*len(yi)*one.C)
delta=softmax(xb@w.T+b,axis=1)-np.eye(7)[yi]
grad=(xb.T@delta).T/len(yi)+w/(len(yi)*one.C)
idx=np.unravel_index(np.argmax(abs(grad)),grad.shape);d=np.zeros_like(w);d[idx]=1e-5
fd=(objective(w+d)-objective(w-d))/2e-5
phase="controls"
shuffles=[]; seeds=[]
for seed in (17,42,91):
    yy=np.random.default_rng(seed).permutation(y)
    shuffled,_,_=fit(x,yy,seed)
    shuffles.append(score(z,shuffled.predict(v)))
    e=fit(x,y,seed)[0];seeds.append(dict(seed=seed,**score(z,e.predict(v)),param_delta=float(np.max(abs(e.coef_-clf.coef_)))))
maj=score(z,np.repeat(y.mode()[0],len(z))); nb=score(z,MultinomialNB().fit(x,y).predict(v))
ck=OUT/"smoke.joblib";joblib.dump(Pipeline([("features",feat),("classifier",clf)]),ck,compress=3)
reload=joblib.load(ck)
report=classification_report(z,pred,labels=labels,output_dict=True,zero_division=0)
cm=confusion_matrix(z,pred,labels=labels)
pd.DataFrame(cm,index=labels,columns=labels).to_csv(OUT/"confusion.csv")
pd.DataFrame(report).T.to_csv(OUT/"classes.csv")
proba_delta=float(np.max(abs(reload.predict_proba(valid.description)-p)))
nn=NearestNeighbors(metric="cosine",n_neighbors=1).fit(x)
sim=1-nn.kneighbors(v,return_distance=True)[0].ravel()
smoke=dict(train=len(y),validation=len(z),sampling="capped by source and class, fixed seed 501",shape=x.shape,validation_shape=v.shape,dtype=str(x.dtype),sparse_type=type(x).__name__,labels=labels,nnz=x.nnz,zero_val=int(sum(v.getnnz(axis=1)==0)),feature_fit_s=ft,transform_s=vt,fit_s=secs,cpu_fit_s=cpu_fit,n_iter=int(clf.n_iter_[0]),warnings=warn,params=clf.get_params(),metrics=score(z,pred),deployed_same_validation=score(z,model.predict(valid.description)),by_source={s:score(z[g.index],pred[g.index]) for s,g in valid.groupby("source")},majority=maj,nb=nb,reload_delta=proba_delta,reload_labels_equal=bool(np.array_equal(reload.predict(valid.description),pred)),tiny=score(y.iloc[ii],tiny.predict(x[ii])),one_step_norm=float(np.linalg.norm(one.coef_)),one_step_loss=loss(one,x[ii],y.iloc[ii]),zero_loss=np.log(7),analytic_gradient=grad[idx],fd_gradient=fd,fd_error=abs(fd-grad[idx]),forward_error=float(np.max(abs(softmax(logits,axis=1)-p))),row_sum_error=float(np.max(abs(p.sum(1)-1))),finite=all(np.isfinite(a).all() for a in (x.data,v.data,p,clf.coef_,clf.intercept_,logits,grad)),per_class=report,pred_counts=dict(Counter(pred)),seeds=seeds,shuffled=shuffles,curve=curve,train_val_nearest_cosine_p95=float(np.quantile(sim,.95)),nearest_ge_98=int(sum(sim>=.98)))
dump("training.json",smoke)
print("Training controls finished",flush=True)
phase="inference"
def summarize(rows):
    return dict(n=len(rows),correct=sum(rows))
multi_stats={}
for lang in sorted(seen):
    items=[r for r in multi if r["language"]==lang]
    chunks=[purchase_segments(r["description"]) for r in items]
    flat=[t for ch in chunks for t in ch]
    predictions=iter(decisions(flat,serving_threshold()))
    counts=[];ordered=[];exact=[];oracle_text=[];oracle_y=[]
    for r,ch in zip(items,chunks):
        es=r["events"]; truth=[e["category"] for e in es]; ref=[e["text"] for e in es]
        output=[next(predictions)[0] for t in ch]
        counts.append(len(ch)==len(es));ordered.append(output==truth);exact.append(ch==ref and output==truth)
        oracle_text.extend(ref);oracle_y.extend(truth)
    oracle=[r[0] for r in decisions(oracle_text,serving_threshold())]
    multi_stats[lang]=dict(count=summarize(counts),ordered=summarize(ordered),exact_text_and_label=summarize(exact),gold_segment_classification=score(oracle_y,oracle))
import urllib.request, urllib.error
def post(payload):
    req=urllib.request.Request("http://127.0.0.1:8543/api/analyze",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=20) as response: return response.status,json.load(response)
    except urllib.error.HTTPError as exc:return exc.code,json.load(exc)
    except OSError as exc:return 0,{"error":str(exc)}
cases=[("pizza","unified"),("دفعت اشتراك نتفلكس","unified"),("طلبت pizza للبيت","unified"),("","unified"),("!!!","unified"),("12345","unified"),("🍕","unified"),("a"*1000,"unified"),("a"*1001,"unified"),(None,"unified"),("Bought groceries, took a taxi, and purchased headphones","multiple"),("Coffee before work, and payed for netflix","multiple"),("paid for Netflix and coffee","multiple"),("coffee before work","top3"),("طلبت pizza للبيت","all")]
cases_out=[]
for text,mode in cases:
    t=now();status,body=post(dict(description=text,mode=mode));lat=now()-t
    rows=body.get("results",[])
    direct=analyze(text,mode)["results"] if rows else []
    entry=dict(input=text,mode=mode,http=status,seconds=lat,labels=[r["category"] for r in rows],review=[r["review"] for r in rows],http_matches_direct=direct==rows if rows else None)
    if mode=="unified" and rows and rows[0]["category"]:
        entry["checkpoint_probability_error"]=float(np.max(abs(model.predict_proba([text])[0]-[rows[0]["scores"][c] for c in model.classes_])))
    cases_out.append(entry)
t=now(); batch= model.predict_proba(["Coffee before work"]*1024);bt=now()-t
gpu_after=gpu()
stop.set()
hardware=dict(python=sys.version,platform=platform.platform(),sklearn=sklearn.__version__,cpu=platform.processor(),logical_cores=psutil.cpu_count(),ram_bytes=psutil.virtual_memory().total,phase_rss_peaks=peaks,peak_working_set=proc.memory_info()._asdict().get("peak_wset"),gpu_before=gpu_before,gpu_after=gpu_after,elapsed_s=now()-start,process_cpu_s=sum(proc.cpu_times()[:2])-initial_cpu,threads_limited_to=1,batch1024_seconds=bt,batch1024_finite=bool(np.isfinite(batch).all()),hashes_unchanged=all(digest(p)==hashes[p.name] for p in files))
dump("inference.json",dict(multi=multi_stats,cases=cases_out));dump("profile.json",hardware)
fig,ax=plt.subplots(1,2,figsize=(12,5),layout="constrained")
for key,title in [("train_loss","Train"),("val_loss","Validation")]:
    ax[0].plot([r["budget"] for r in curve],[r[key] for r in curve],marker="o",label=title)
ax[0].set(xscale="log",xlabel="Maximum iterations (independent fits)",ylabel="Cross-entropy",title="SAGA convergence");ax[0].legend()
ax[1].imshow(cm,cmap="Purples");ax[1].set(xticks=range(7),yticks=range(7),xticklabels=labels,yticklabels=labels,xlabel="Predicted",ylabel="Expected",title="Smoke model · validation")
ax[1].tick_params(axis="x",rotation=45)
for i in range(7):
    for j in range(7): ax[1].text(j,i,str(cm[i,j]),ha="center",va="center",color="white" if cm[i,j]>cm.max()/2 else "black")
fig.savefig(OUT/"diagnostics.png",dpi=145);print("Complete",flush=True)

