"""Small fresh fits, calibration/split diagnostics and frozen score reproduction."""
import os
for key in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ[key] = "2"
import json
from pathlib import Path
import sys
import time
import warnings
from collections import Counter

import joblib
import numpy as np
import pandas as pd
from scipy.special import softmax
from sklearn.base import clone
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix, log_loss, roc_auc_score, average_precision_score
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from diagnose import save, digest, capture
from experiments.train_unified import read_dataset, evaluate, SOURCES
from src.text_processing import clean_text
from src.model_comparison import category_scores
from src.violet_v3_models import purchase_segments
from src.unified_review import decisions


def metrics(y, predicted, labels):
    return dict(rows=len(y), correct=int(np.sum(np.asarray(y)==predicted)), accuracy=float(accuracy_score(y,predicted)), macro_f1=float(f1_score(y,predicted,labels=labels,average="macro",zero_division=0)))


def main():
    rows = read_dataset(ROOT / "data/scaled/v1/training_unified.csv")
    legacy = read_dataset()
    deployed = joblib.load(ROOT / "models/unified.joblib")
    labels = list(deployed.classes_)
    def subset(split, n):
        return pd.concat([g.sample(min(n,len(g)),random_state=20261207) for _,g in rows.loc[rows.split.eq(split)].groupby(["source","target_category"])]).sample(frac=1,random_state=20261207).reset_index(drop=True)
    tr, va = subset("train", 70), subset("validation", 30)
    features = clone(deployed["features"])
    t = time.perf_counter()
    x, v = features.fit_transform(tr.description), None
    v = features.transform(va.description)
    feature_seconds = time.perf_counter()-t
    def fit(y, seed=42, cap=500):
        est = clone(deployed["classifier"]).set_params(random_state=seed,max_iter=cap)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            t=time.perf_counter(); est.fit(x,y); elapsed=time.perf_counter()-t
        return est,elapsed,[str(w.message) for w in caught]
    clf,secs,caught = fit(tr.target_category)
    p = clf.predict_proba(v)
    predictions = clf.predict(v)
    record = dict(training_rows=len(tr),validation_rows=len(va),sampling="70 train and 30 validation per source/class, capped at availability; random_state 20261207",shape=list(x.shape),validation_shape=list(v.shape),dtype=str(x.dtype),nnz=x.nnz,zero_val=int((v.getnnz(axis=1)==0).sum()),feature_seconds=feature_seconds,fit_seconds=secs,params=clf.get_params(),n_iter=clf.n_iter_.tolist(),warnings=caught,metrics=metrics(va.target_category,predictions,labels),majority=metrics(va.target_category,np.repeat(tr.target_category.mode()[0],len(va)),labels),naive_bayes=metrics(va.target_category,MultinomialNB().fit(x,tr.target_category).predict(v),labels),deployed=metrics(va.target_category,deployed.predict(va.description),labels))
    record["by_source"] = {s:metrics(g.target_category,predictions[g.index],labels) for s,g in va.groupby("source")}
    report=classification_report(va.target_category,predictions,labels=labels,output_dict=True,zero_division=0)
    record["per_class"]=report
    pd.DataFrame(report).T.to_csv(OUT / "smoke_per_class.csv")
    pd.DataFrame(confusion_matrix(va.target_category,predictions,labels=labels),index=labels,columns=labels).to_csv(OUT / "smoke_confusion.csv")
    # One actual SAGA pass on a tiny seven-class subset; finite-difference one coordinate.
    tiny_idx=tr.groupby("target_category").head(6).index
    xx=x[tiny_idx]; yy=tr.target_category.iloc[tiny_idx]
    tiny=clone(clf).fit(xx,yy)
    with warnings.catch_warnings(record=True) as one_warn:
        warnings.simplefilter("always")
        one=clone(clf).set_params(max_iter=1).fit(xx,yy)
    w=one.coef_.astype(float); b=one.intercept_.astype(float); xx=xx.astype(float)
    ids=np.searchsorted(labels,yy)
    q=softmax(xx@w.T+b,axis=1)
    grad=(xx.T@(q-np.eye(7)[ids])).T/len(yy)+w/(len(yy)*one.C)
    index=np.unravel_index(abs(grad).argmax(),grad.shape)
    def objective(weights):
        pp=softmax(xx@weights.T+b,axis=1)
        return -np.log(pp[np.arange(len(ids)),ids]).mean()+np.square(weights).sum()/(2*len(ids)*one.C)
    delta=np.zeros_like(w);delta[index]=1e-5
    fd=(objective(w+delta)-objective(w-delta))/2e-5
    record["tiny"]=metrics(yy,tiny.predict(xx),labels)
    record["forward_backward_equivalent"]=dict(one_epoch_loss=float(log_loss(yy,one.predict_proba(xx),labels=labels)),uniform_loss=float(np.log(7)),weight_norm=float(np.linalg.norm(w)),analytic_gradient=float(grad[index]),finite_difference=float(fd),absolute_error=float(abs(fd-grad[index])),probability_forward_delta=float(abs(softmax(v@clf.coef_.T+clf.intercept_,axis=1)-p).max()),row_sum_error=float(abs(p.sum(axis=1)-1).max()),all_finite=bool(all(np.isfinite(a).all() for a in [x.data,v.data,p,w,b,grad])),expected_one_epoch_warnings=[str(w.message) for w in one_warn])
    record["seeds"]=[];record["shuffled"]=[]
    for seed in [17,42,91]:
        est,_,warn=fit(tr.target_category,seed)
        record["seeds"].append(dict(seed=seed,**metrics(va.target_category,est.predict(v),labels),coefficient_delta=float(abs(est.coef_-clf.coef_).max()),warnings=warn))
        shuffled,_,_=fit(np.random.default_rng(seed).permutation(tr.target_category),seed)
        record["shuffled"].append(dict(seed=seed,**metrics(va.target_category,shuffled.predict(v),labels)))
    pipeline=Pipeline([("features",features),("classifier",clf)])
    joblib.dump(pipeline,OUT / "diagnostic_smoke.joblib",compress=3)
    loaded=joblib.load(OUT / "diagnostic_smoke.joblib")
    record["round_trip"]=dict(labels_equal=bool(np.array_equal(loaded.predict(va.description),predictions)),probability_delta=float(abs(loaded.predict_proba(va.description)-p).max()))
    record["iteration_curve"]=[]
    for cap in [1,4,16,64]:
        est,seconds,warn=fit(tr.target_category,cap=cap)
        record["iteration_curve"].append(dict(cap=cap,seconds=seconds,train_loss=float(log_loss(tr.target_category,est.predict_proba(x),labels=labels)),validation_loss=float(log_loss(va.target_category,est.predict_proba(v),labels=labels)),**metrics(va.target_category,est.predict(v),labels),warnings=warn))
    save("smoke_training.json",record)
    print("Fresh small training, tiny overfit, gradient and controls finished",flush=True)
    # Use a deliberately disposable evaluation partition split from validation families.
    cli_tr=pd.concat([g.sample(min(20,len(g)),random_state=901) for _,g in legacy.loc[legacy.split.eq("train")].groupby(["source","target_category"])])
    dev=pd.concat([g.sample(min(15,len(g)),random_state=901) for _,g in legacy.loc[legacy.split.eq("validation")].groupby(["source","target_category"])])
    a,bidx=next(GroupShuffleSplit(test_size=.5,random_state=901).split(dev,groups=dev.family))
    cli_va=dev.iloc[a].copy(); disposable=dev.iloc[bidx].copy();disposable["split"]="test"
    fixture=OUT / "cli_fixture.csv"
    pd.concat([cli_tr,cli_va,disposable])[["description","source","target_category","split","family"]].to_csv(fixture,index=False)
    r=capture("cli_smoke",[sys.executable,"-B","-X","utf8",str(ROOT / "experiments/train_unified.py"),"--dataset",str(fixture),"--output-model",str(OUT / "cli_smoke.joblib"),"--output-metrics",str(OUT / "cli_smoke_metrics.json")],timeout=120)
    if r["exit_code"]==0:
        saved=json.loads((OUT / "cli_smoke_metrics.json").read_text())
        cli=joblib.load(OUT / "cli_smoke.joblib")
        r.update(train_rows=len(cli_tr),validation_rows=len(cli_va),disposable_evaluation_rows=len(disposable),independent_evaluation=evaluate(disposable,cli.predict(disposable.description)),dataset_hash_matches=digest(fixture)==saved["dataset_sha256"])
        r["metrics_equal"]=r["independent_evaluation"]==saved["test"]
    save("cli_probe.json",r)
    # Provenance: refit the deployed feature union from the actual legacy training data.
    actual=deployed["features"];fresh=clone(actual).fit(legacy.loc[legacy.split.eq("train"),"description"])
    provenance={name:dict(vocabulary_equal=a.vocabulary_==b.vocabulary_,features=len(a.vocabulary_),max_idf_delta=float(abs(a.idf_-b.idf_).max()) if a.vocabulary_==b.vocabulary_ else None) for (name,a),(_,b) in zip(actual.transformer_list,fresh.transformer_list)}
    save("feature_provenance.json",provenance)
    print("CLI and deployed feature provenance finished",flush=True)
    # Freeze artifacts first, then reproduce saved comparison validation/test metrics.
    bundle=joblib.load(ROOT / "models/comparison_top3.joblib")
    saved=json.loads((ROOT / "reports/scaled_v1_comparison/comparison_metrics.json").read_text())
    records={r["model"]:r for r in saved["validation_leaderboard"]}
    complete={}
    for split in ["validation","test"]:
        frame=rows.loc[rows.split.eq(split)].reset_index(drop=True)
        matrix=bundle["features"].transform(frame.description)
        names=list(bundle["models"]) if split=="test" else list(records)
        checked={}
        for name in names:
            path=ROOT / "models/scaled_v1_candidates" / (name.lower().replace(" ","_").replace("(","").replace(")","")+".joblib")
            model=joblib.load(path) if split=="validation" else bundle["models"][name]
            pred=np.asarray(bundle["classes"])[np.asarray(model.predict(matrix)).astype(int).reshape(-1)]
            m=evaluate(frame,pred)
            reference=records[name]["validation"] if split=="validation" else saved["test"][name]
            checked[name]=dict(metrics=m,exact_report_match=m==reference)
            if split=="test":
                unique=~frame.key.duplicated()
                checked[name]["unique_normalized_metrics"]=evaluate(frame.loc[unique],pred[unique])
            if name in bundle["models"] and split=="validation":
                probabilities,kind=category_scores(model,matrix)
                truth=np.asarray(frame.target_category)
                one_hot=np.array(truth[:,None]==np.asarray(bundle["classes"])[None,:],dtype=int)
                numeric=probabilities.astype(float);numeric/=numeric.sum(axis=1,keepdims=True)
                confidence=numeric.max(axis=1);correct=pred==truth
                bins=[]
                for lo,hi in zip(np.linspace(0,1,11)[:-1],np.linspace(0,1,11)[1:]):
                    mask=(confidence>=lo)&(confidence<=hi if hi==1 else confidence<hi)
                    if mask.any():bins.append(dict(lower=float(lo),upper=float(hi),n=int(mask.sum()),accuracy=float(correct[mask].mean()),confidence=float(confidence[mask].mean())))
                checked[name]["probability_diagnostics"]=dict(kind=kind,log_loss=float(log_loss(truth,numeric,labels=bundle["classes"])),multiclass_brier=float(np.square(numeric-one_hot).sum(axis=1).mean()),roc_auc_macro_ovr=float(roc_auc_score(truth,numeric,labels=bundle["classes"],multi_class="ovr",average="macro")),average_precision_macro_ovr=float(average_precision_score(one_hot,numeric,average="macro")),bins=bins,ece=float(sum(bn["n"]*abs(bn["accuracy"]-bn["confidence"]) for bn in bins)/len(frame)))
            del model
        complete[split]=checked
        save("score_reproduction.json",complete)
        print("Frozen metrics reproduced: "+split,flush=True)


if __name__ == "__main__": main()
