import csv,json,time
import joblib,numpy as np
from sklearn.metrics import f1_score
from threadpoolctl import threadpool_limits
from experiments.retrain_v2.data import BACK,OUT,LANG,TEMP,CLASSES


def rows(split):
    for i,lang in enumerate(LANG):
        with (TEMP/(split+"_"+lang+".csv")).open(encoding="utf8",newline="") as f:
            for y,n,t in csv.reader(f):
                yield int(y),int(n),i,t


def validation():
    y,n,l,t=zip(*rows("validation"))
    assert len(y)==sum(c["purchases"] for key,c in json.loads((OUT/"counts.json").read_text()).items() if key.startswith("validation"))
    return np.array(y),np.array(n),np.array(l),t


def record(stage,name,pred,val):
    y,n,l,_=val
    pred=np.array(pred).reshape(-1)
    assert pred.shape==y.shape and np.isin(pred,np.arange(7)).all()
    ok=pred==y
    scores=dict(accuracy=ok.mean(),singles=ok[n==1].mean(),multi=ok[n>1].mean(),
                macro_f1=f1_score(y,pred,average="macro"),correct=int(ok.sum()),
                **{lang:ok[l==i].mean() for i,lang in enumerate(LANG)})
    scores["f1"]=dict(zip(CLASSES,f1_score(y,pred,average=None)))
    folder=OUT/stage
    folder.mkdir(exist_ok=True)
    np.save(folder/(name+".npy"),pred.astype("uint8"))
    (folder/(name+".json")).write_text(json.dumps(scores,indent=2))
    print(stage,name,round(scores["accuracy"],5),flush=True)


def baseline():
    val=validation()
    features=joblib.load(BACK/"features.joblib")
    models={p.stem:joblib.load(p) for p in BACK.glob("*.joblib") if p.stem!="features"}
    for model in [features,*models.values()]:
        model.set_params(**{k:1 for k in model.get_params() if k.endswith("n_jobs")})
    outputs={name:[] for name in models}
    for start in range(0,len(val[0]),10000):
        x=features.transform(val[-1][start:start+10000])
        for name,model in models.items():
            outputs[name].append(np.asarray(model.predict(x)).reshape(-1))
        print("baseline",start+len(outputs[name][-1]),flush=True)
    for name,parts in outputs.items():
        record("before",name,np.concatenate(parts),val)


if __name__=="__main__":
    with threadpool_limits(3), joblib.parallel_backend("threading", n_jobs=1):
        baseline()


