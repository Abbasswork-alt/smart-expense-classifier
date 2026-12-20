"""Recompute paired metrics and verify saved artifacts."""
import json,csv
import numpy as np
from pathlib import Path
from sklearn.metrics import f1_score
from experiments.retrain_v2.data import TEMP,OUT,NEW,CLASSES,sha
from experiments.retrain_v2.optimize import NAMES,features,joblib,classify
from experiments.retrain_v2.top3_predict import predict
from experiments.retrain_v2.predict import predict as old_predict

folder=OUT/"balanced"
d=np.load(TEMP/"validation.npz")
y=d["y"]
assert len(y)==390000
for path,digest in json.loads((OUT/"checkpoints.json").read_text()).items():
    assert sha(Path(path))==digest
vectors=np.load(TEMP/"validation_opt.npy")
strings=json.loads((TEMP/"validation.json").read_text(encoding="utf8"))
for name,raw,hybrid in classify(vectors,strings,"balanced"):
    for stage,p in [("balanced",raw),("balanced_cues",hybrid)]:
        np.testing.assert_array_equal(np.load(OUT/stage/(name+".npy")),p[d["x"]])
_,scores=features(vectors,joblib.load(NEW/"balanced/features.joblib"),"balanced")
nearest=scores.argmax(axis=1)[d["x"]]
summary=[]
for stage in ["after","optimized","domain","semantic","balanced","balanced_cues","similarity_only"]:
    for name in (NAMES if stage!="similarity_only" else ["nearest"]):
        p=nearest if stage=="similarity_only" else np.load(OUT/stage/(name+".npy"))
        hit=p==y
        f1=f1_score(y,p,average=None)
        row=dict(stage=stage,model=name,accuracy=hit.mean(),macro_f1=f1.mean(),
                 english=hit[:130000].mean(),arabic=hit[130000:260000].mean(),mixed=hit[260000:].mean(),
                 **dict(zip(CLASSES,f1)))
        if stage!="similarity_only":
            ref=json.loads((OUT/stage/(name+".json")).read_text())
            for k in ["accuracy","macro_f1","english","arabic","mixed"]:
                assert np.isclose(ref[k],row[k])
        summary.append(row)
with (folder/"comparison.csv").open("w",newline="") as f:
    writer=csv.DictWriter(f,fieldnames=summary[0])
    writer.writeheader()
    writer.writerows(summary)
probe=json.loads(Path("reports/phase6/clean_items.json").read_text(encoding="utf8"))
cases=[(lang,t,label) for lang,v in probe.items() for t,label,_ in v["items"]]
texts=[t for _,t,_ in cases]
checks={}
for version,preds in [("before",old_predict(texts,NAMES)),("after",predict(texts))]:
    checks[version]={}
    for name,pred in preds.items():
        checks[version][name]={}
        for lang in [*probe,"all"]:
            mask=[i for i,(l,t,label) in enumerate(cases) if lang in (l,"all")]
            truth=[cases[i][2] for i in mask]
            choices=[pred[i] for i in mask]
            checks[version][name][lang]=dict(n=len(mask),accuracy=float(np.mean(np.equal(truth,choices))),
                macro_f1=f1_score(truth,choices,average="macro"))
(folder/"stress_check.json").write_text(json.dumps(checks,indent=2))
print(checks)
(folder/"checksums.json").write_text(json.dumps({str(p):sha(p) for p in (NEW/"balanced").glob("*.joblib")},indent=2))
