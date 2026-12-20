"""Compare saved checkpoints, with the exact same ordered validation purchase labels."""
import json,csv
import joblib,numpy as np
from threadpoolctl import threadpool_limits
from experiments.retrain_v2.train import transform,TREES
from experiments.retrain_v2.data import NEW,BACK,OUT,TEMP,LANG,sha,Path
from experiments.retrain_v2.metrics import validation,record


def compare():
    val=validation()
    d=np.load(TEMP/"validation.npz")
    np.testing.assert_array_equal(d["y"],val[0])
    linear,tree=transform(np.load(TEMP/"validation_semantic.npy"),joblib.load(NEW/"projection.joblib"))
    names=sorted(p.stem for p in BACK.glob("*.joblib") if p.stem!="features")
    assert len(names)==12
    for name in names:
        model=joblib.load(NEW/(name+".joblib"))
        pred=np.asarray(model.predict(tree if name in TREES else linear)).reshape(-1)
        record("after",name,pred[d["x"]],val)
    backup=json.loads((OUT/"backup.json").read_text())
    for filename,digest in backup.items():
        assert sha(BACK/filename)==sha(Path("models/scaled_v1_candidates")/filename)==digest
    results=[]
    for name in names:
        a,b=[json.loads((OUT/s/(name+".json")).read_text()) for s in ("before","after")]
        row={"model":name}
        for k in ("accuracy","singles","multi","macro_f1",*LANG):
            row["before_"+k]=a[k]
            row["after_"+k]=b[k]
            row["delta_"+k]=b[k]-a[k]
        results.append(row)
    results.sort(key=lambda r:-r["after_accuracy"])
    with (OUT/"comparison.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=results[0])
        writer.writeheader()
        writer.writerows(results)
    lines=["# Lebanon v2 / 12-model validation comparison","",
        "Each purchase has one vote. All 300,000 validation descriptions supply 390,000 annotated purchase clauses. Single covers 240,000 single-purchase descriptions. Multi covers 150,000 clauses from 60,000 multi-purchase descriptions. The category boundaries were supplied, so these scores exclude extraction and speech recognition.","",
        "|Model|Before|After|Change (pp)|Before single|After single|After multi|After macro-F1|",
        "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in results:
        lines.append("|{model}|{before_accuracy:.2%}|{after_accuracy:.2%}|{change:+.2f}|{before_singles:.2%}|{after_singles:.2%}|{after_multi:.2%}|{after_macro_f1:.2%}|".format(**r,change=r["delta_accuracy"]*100))
    lines+=["","## Interpretation","",
        "Before uses the backed-up v1 classifiers with their fitted TF-IDF features. After uses Lebanon v2 training only, a training-derived list of common words, and the existing frozen multilingual ONNX encoder. Tree models use a 32-component training PCA. The linear models use positive and negative channels centered on the training mean. The regularization of Logistic Regression and Linear SVM was scaled for frequency weights. The SVM uses three training folds grouped by cleaned phrase. Hard and soft voting reuse the three refitted member models.",
        "", "Every one of 3,120,000 training purchases contributes through a frequency weight over 9,869 distinct cleaned phrases. Weighted training is not identical to fitting expanded rows for all algorithms, particularly bootstrap and tree stopping rules. The gain measures the entire pipeline. Repeated synthetic wording limits generalization. No test data was evaluated. No active deployment was replaced.",
        "", "The CSV includes English, Arabic, mixed and macro-F1 comparisons. Per-class F1 is in the before and after folders. For reproduction run the modules experiments.retrain_v2.data, metrics, features, encode, train and compare in that order using python -m with the project environment."]
    (OUT/"report.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    (OUT/"checkpoints.json").write_text(json.dumps({p.as_posix():sha(p) for p in NEW.rglob("*") if p.is_file()},indent=2))


if __name__=="__main__":
    with threadpool_limits(2), joblib.parallel_backend("threading",n_jobs=1):
        compare()
