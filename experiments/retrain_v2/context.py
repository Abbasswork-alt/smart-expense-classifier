"""Pure ML short-note specialists. Run python -m experiments.retrain_v2.context."""
from collections import Counter, defaultdict
import json
import joblib
import numpy as np
from scipy.special import softmax
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import normalize as unit
from experiments.retrain_v2 import fusion as f

DEST = f.NEW/"context"
REPORT = f.OUT/"context"


def corpus():
    labels = defaultdict(Counter)
    for i, phrases in enumerate(f.vocabulary()):
        for phrase in phrases:
            for word in phrase.split():
                labels[word][i] += 5
    train = f.read(f.TEMP/"train.json")
    data = np.load(f.TEMP/"train.npz")
    for key in np.unique(data["x"]*f.K+data["y"]):
        idx,i = divmod(key,f.K)
        for word in f.normalize(train[idx]).split():
            labels[word][i] += 1
    # Ignore tokens shared across categories and rare spelling noise.
    samples = [(w,next(iter(c))) for w,c in sorted(labels.items())
               if len(c)==1 and sum(c.values())>=5 and len(w)>=3]
    words,y = zip(*samples)
    return set(labels),list(words),np.array(y)


def embed(enc,words):
    contexts = [("I paid for " if w.isascii() else "دفعت ثمن ")+w for w in words]
    definite = [("the "+w if w.isascii() else "ال"+w.removeprefix("ال")) for w in words]
    a,b,c = np.split(enc.encode(words+contexts+definite),3)
    return unit(a+.4*b+.8*c)


def similarities(x,ref,y):
    cos = x@ref.T
    channels = []
    for i in range(f.K):
        block = cos[:,y==i]
        top = np.sort(block,axis=1)[:,-5:]
        channels.append([top[:,-1],top.mean(axis=1),block.mean(axis=1)])
    s = np.array(channels).transpose(2,1,0)
    return (s-s.mean(axis=2,keepdims=True))/np.maximum(.01,s.std(axis=2,keepdims=True))


def fit(enc):
    known,words,y = corpus()
    x = embed(enc,words)
    center = x.mean(axis=0)
    x = unit(x-center)
    z = np.empty((len(y),3,f.K))
    for a,b in StratifiedKFold(5,shuffle=True,random_state=42).split(x,y):
        z[b] = similarities(x[b],x[a],y[a])
    train,t,w = f.rotations(z,y,np.ones(len(y)))
    cat = f.CatBoostClassifier(iterations=100,depth=4,learning_rate=.12,thread_count=3,
        random_seed=42,verbose=False,allow_writing_files=False).fit(train,t,sample_weight=w)
    lr = f.LogisticRegression(C=15,class_weight="balanced",max_iter=500).fit(x,y)
    svm = f.LinearSVC(C=1,class_weight="balanced",dual=False).fit(x,y)
    joblib.dump((known,center,x,y,cat,lr,svm),DEST/"short.joblib",compress=3)
    print("Training words",len(y),np.bincount(y),flush=True)


def predict(enc,texts,vectors,destination=DEST):
    bank,models = joblib.load(destination/"ensemble.joblib")
    out = f.predict((bank,models),texts,vectors)
    known,center,x,y,cat,lr,svm = joblib.load(destination/"short.joblib")
    idx = [i for i,t in enumerate(texts) if len(t.split())==1 and known.isdisjoint(t.split())]
    if idx:
        q = unit(embed(enc,[texts[i] for i in idx])-center)
        z = similarities(q,x,y).reshape(len(idx),-1)
        p = cat.predict_proba(z)
        probs = [p,lr.predict_proba(q),softmax(3*svm.decision_function(q),axis=1)]
        avg = np.mean(probs,axis=0)
        votes = sum(np.eye(f.K)[a.argmax(axis=1)] for a in probs)
        inputs = f.transform(bank,[texts[i] for i in idx],vectors[idx]).reshape(len(idx),-1)
        base = [m.predict_proba(inputs if i==0 else f.linear(inputs)) for i,m in enumerate(models)]
        avg = .7*avg+.3*np.average(base[1:],axis=0,weights=[1,2,2])
        votes += sum(np.eye(f.K)[a.argmax(axis=1)] for a in base[1:])
        for name,dist in zip(f.NAMES,[.7*p+.3*base[0],avg,votes+.1*avg]):
            out[name][idx] = dist.argmax(axis=1)
    return out,np.isin(np.arange(len(texts)),idx)


def classify_notes(notes):
    stop = set(f.read(f.NEW/"stop.json"))
    texts = [f.normalize(f.focus(t,stop)) or t for t in notes]
    enc = f.Encoder(f.NEW/"encoder")
    result,_ = predict(enc,texts,enc.encode(texts))
    return {name:[f.CLASSES[j] for j in pred] for name,pred in result.items()}


def evaluate(enc):
    report = {}
    old = joblib.load(f.DEST/"ensemble.joblib")
    def compare(texts,vectors,y,index,masks):
        before = f.predict(old,texts,vectors)
        after,used = predict(enc,texts,vectors)
        for group,mask in masks.items():
            ix = index[mask]
            result = report[group] = dict(n=len(ix),short=int(used[ix].sum()))
            for name in f.NAMES:
                a,b = [f.score(y[mask],pred[name][ix]) for pred in (before,after)]
                result[name] = dict(before=a,after=b)
                print(group,len(ix),result["short"],name,round(a["accuracy"]*100,3),round(b["accuracy"]*100,3))
    challenge = f.read(f.REPORT/"challenge.json")
    texts = list(challenge)
    corpus_words = corpus()[0]
    assert all(corpus_words.isdisjoint(t.split()) for t in texts)
    ar = np.array([not t.isascii() for t in texts])
    compare(texts,enc.encode(texts),np.array([f.CLASSES.index(c) for c in challenge.values()]),
            np.arange(len(ar)),dict(challenge=ar|~ar,arabic_challenge=ar,english_challenge=~ar))
    y,_,lang,_ = f.validation()
    d = np.load(f.TEMP/"validation.npz")
    np.testing.assert_array_equal(y,d["y"])
    texts = list(map(f.normalize,f.read(f.TEMP/"validation.json")))
    masks = {name:lang==i for i,name in enumerate(f.LANG)}
    masks["all"] = np.ones(len(y),bool)
    known = set(sum(f.vocabulary(),[])+list(map(f.normalize,f.read(f.TEMP/"train.json"))))
    masks["unseen_phrase"] = np.array([t not in known for t in texts])[d["x"]]
    compare(texts,np.load(f.TEMP/"validation_opt.npy"),y,d["x"],masks)
    REPORT.mkdir(exist_ok=True)
    (REPORT/"metrics.json").write_text(json.dumps(report,indent=2))


if __name__=="__main__":
    with f.threadpool_limits(2):
        DEST.mkdir(exist_ok=True)
        encoder = f.Encoder(f.NEW/"encoder")
        f.train(encoder,DEST)
        fit(encoder)
        evaluate(encoder)



