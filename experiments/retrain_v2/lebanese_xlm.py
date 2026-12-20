"""Train expanded phrase models and Arabic XLM-R specialists and compare context."""
import json
import joblib
import numpy as np
from experiments.retrain_v2 import context as c
from experiments.retrain_v2.xlm_encoder import XLM
from experiments.retrain_v2.context import f,unit,softmax
DEST=f.NEW/"lebanese_xlm"
REPORT=f.OUT/"lebanese_xlm"


def fit(enc,xlm):
    DEST.mkdir(exist_ok=True)
    extra=f.phrases("lebanese.txt")
    reserved={word for phrase in f.read(f.REPORT/"challenge.json") for word in phrase.split()}
    extra={k:[t for t in group if reserved.isdisjoint(f.normalize(t).split())] for k,group in extra.items()}
    print("Retained Lebanese phrases",sum(map(len,extra.values())),flush=True)
    vocab=[sorted(set(v)|{f.normalize(t) for t in extra[k]}) for v,k in zip(f.vocabulary(),f.CLASSES)]
    known,words,y=c.corpus()
    added={w for group in extra.values() for phrase in group for w in f.normalize(phrase).split()}
    challenge=f.read(f.REPORT/"challenge.json")
    assert all((known|added).isdisjoint(t.split()) for t in challenge)
    f.train(enc,DEST)
    # Reuse the current single-word specialist for English.
    import shutil
    shutil.copyfile(c.DEST/"short.joblib",DEST/"short.joblib")
    pairs=[(w,int(label)) for w,label in zip(words,y) if not w.isascii()]
    pairs.extend((t,i) for i,group in enumerate(vocab) for t in group if not t.isascii())
    pairs=sorted(set(pairs))
    texts,y=zip(*pairs)
    y=np.array(y)
    x=unit(np.hstack([c.embed(enc,list(texts)),.45*xlm.encode(list(texts))]))
    center=x.mean(axis=0)
    x=unit(x-center)
    z=np.empty((len(x),3,f.K))
    for a,b in c.StratifiedKFold(5,shuffle=True,random_state=42).split(x,y):
        z[b]=c.similarities(x[b],x[a],y[a])
    train,t,w=f.rotations(z,y,np.ones(len(y)))
    cat=f.CatBoostClassifier(iterations=100,depth=4,verbose=False,thread_count=3,random_seed=42,
        allow_writing_files=False).fit(train,t,sample_weight=w)
    lr=f.LogisticRegression(C=20,class_weight="balanced",max_iter=500).fit(x,y)
    svm=f.LinearSVC(C=1,class_weight="balanced",dual=False).fit(x,y)
    joblib.dump((known|added,center,x,y,cat,lr,svm),DEST/"arabic.joblib",compress=3)


def predict(enc,texts,vectors):
    out,_=c.predict(enc,texts,vectors,DEST)
    known,center,x,y,cat,lr,svm=joblib.load(DEST/"arabic.joblib")
    idx=[i for i,t in enumerate(texts) if not t.isascii() and len(t.split())<=2 and known.isdisjoint(t.split())]
    if idx:
        selected=[texts[i] for i in idx]
        q=unit(unit(np.hstack([c.embed(enc,selected),.45*XLM().encode(selected)]))-center)
        z=c.similarities(q,x,y).reshape(len(idx),-1)
        p=cat.predict_proba(z)
        probs=[p,lr.predict_proba(q),softmax(3*svm.decision_function(q),axis=1)]
        avg=np.mean(probs,axis=0)
        votes=sum(np.eye(f.K)[a.argmax(axis=1)] for a in probs)
        for name,dist in zip(f.NAMES,[p,avg,votes+.1*avg]):
            prior=np.eye(f.K)[out[name][idx]]
            out[name][idx]=(dist+prior*(1.1 if name=="voting_hard" else .32)).argmax(axis=1)
    return out


def classify_notes(notes):
    enc=f.Encoder(f.NEW/"encoder")
    stop=set(f.read(f.NEW/"stop.json"))
    texts=[f.normalize(f.focus(t,stop)) or t for t in notes]
    pred=predict(enc,texts,enc.encode(texts))
    return {k:[f.CLASSES[i] for i in a] for k,a in pred.items()}


def evaluate(enc):
    report={}
    def compare(texts,vec,y,index,masks):
        before,_=c.predict(enc,texts,vec)
        after=predict(enc,texts,vec)
        for group,mask in masks.items():
            report[group]={"n":int(mask.sum())}
            for name in f.NAMES:
                scores={k:f.score(y[mask],pred[name][index[mask]]) for k,pred in
                        [("before",before),("after",after)]}
                report[group][name]=scores
                print(group,name,*[round(s["accuracy"]*100,3) for s in scores.values()],flush=True)
    ch=f.read(f.REPORT/"challenge.json")
    t=list(ch)
    ar=np.array([not s.isascii() for s in t])
    compare(t,enc.encode(t),np.array([f.CLASSES.index(v) for v in ch.values()]),np.arange(len(t)),
            {"arabic_challenge":ar,"challenge":ar|~ar})
    y,_,lang,_=f.validation()
    d=np.load(f.TEMP/"validation.npz")
    np.testing.assert_array_equal(y,d["y"])
    compare(list(map(f.normalize,f.read(f.TEMP/"validation.json"))),np.load(f.TEMP/"validation_opt.npy"),
            y,d["x"],{"validation":np.ones(len(y),bool),"arabic_validation":lang==1})
    REPORT.mkdir(exist_ok=True)
    (REPORT/"metrics.json").write_text(json.dumps(report,indent=2))


if __name__=="__main__":
    with f.threadpool_limits(3):
        enc=f.Encoder(f.NEW/"encoder")
        fit(enc,XLM())
        evaluate(enc)


