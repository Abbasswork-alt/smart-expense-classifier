"""Pure ML comparison. Run with python -m experiments.retrain_v2.fusion."""
import json
from pathlib import Path
import joblib
import numpy as np
from catboost import CatBoostClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits
from experiments.retrain_v2.data import NEW, OUT, TEMP, LANG, CLASSES
from experiments.retrain_v2.metrics import validation, rows
from experiments.retrain_v2.optimize import features, EXTRA, NAMES
from experiments.retrain_v2.optimized_features import normalize, Encoder
from experiments.retrain_v2.features import focus

HERE = Path(__file__).parent
DEST = NEW / "fusion"
REPORT = OUT / "fusion"
K = len(CLASSES)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def phrases(file):
    return {c: items for c,*items in (line.split("|") for line in
            (HERE/file).read_text(encoding="utf-8-sig").splitlines())}


def vocabulary():
    sources = [read(HERE/"descriptions.json"), read(HERE/"domain.json"), EXTRA,
               {c:s.split("|") for c,s in read(HERE/"diverse.json").items()},
               phrases("contrast.txt")]
    return [sorted({normalize(t) for src in sources for t in src.get(c,[])}) for c in CLASSES]


def build(encoder, vocab):
    texts = sum(vocab, [])
    word = TfidfVectorizer(ngram_range=(1,2), dtype=np.float32)
    char = TfidfVectorizer(analyzer="char_wb", ngram_range=(2,5), dtype=np.float32)
    return dict(bounds=np.cumsum([0]+list(map(len,vocab))), word=word, char=char,
                banks=[encoder.encode(texts), word.fit_transform(texts), char.fit_transform(texts)])


def transform(bank, texts, vectors):
    channels = []
    for matrix, anchors in zip([vectors,bank["word"].transform(texts),
                                bank["char"].transform(texts)], bank["banks"]):
        sims = matrix @ anchors.T
        if hasattr(sims,"toarray"):
            sims = sims.toarray()
        bounds = bank["bounds"]
        best = np.stack([np.sort(sims[:,a:b])[:,-3:] for a,b in zip(bounds,bounds[1:])],axis=1)
        for channel in (best[:,:,-1],best.mean(axis=2)):
            diff = channel-channel.mean(axis=1,keepdims=True)
            channels.append(diff/np.maximum(diff.std(axis=1,keepdims=True),.035))
    return np.stack(channels,axis=1)


def rotations(z,y,w):
    return (np.concatenate([np.roll(z,i,axis=2) for i in range(K)]).reshape(-1,z.shape[1]*K),
            np.concatenate([(y+i)%K for i in range(K)]),np.tile(w/K,K))


def linear(x):
    return np.maximum(np.hstack([x,-x]),0)


def train(encoder, destination=DEST, vocab=None):
    vocab = vocabulary() if vocab is None else vocab
    bank = build(encoder,vocab)
    texts = list(map(normalize,read(TEMP/"train.json")))
    data = np.load(TEMP/"train.npz")
    keys,counts = np.unique(data["x"]*K+data["y"],return_counts=True)
    idx,y = divmod(keys,K)
    w = np.sqrt(counts)
    w /= w.mean()
    z = transform(bank,texts,np.load(TEMP/"train_opt.npy"))[idx]
    # Rotate only after splitting, keeping repeated phrases together.
    fit,cal = next(GroupShuffleSplit(1,test_size=.2,random_state=42).split(z,y,np.array(texts)[idx]))
    x,t,weights = rotations(z[fit],y[fit],w[fit])
    v,u,cw = rotations(z[cal],y[cal],w[cal])
    folds = [(np.arange(len(t)),len(t)+np.arange(len(u)))]
    xx,yy,ww = np.vstack([x,v]),np.r_[t,u],np.r_[weights,cw]
    models = []
    for m in [CatBoostClassifier(iterations=120,depth=4,learning_rate=.1,verbose=False,
                                 random_seed=42,thread_count=3,allow_writing_files=False),
              MultinomialNB(alpha=.2),LogisticRegression(C=2,max_iter=500),
              LinearSVC(C=.1,dual=False)]:
        calibrated = CalibratedClassifierCV(m,cv=folds,method="sigmoid",ensemble=True)
        calibrated.fit(xx if not models else linear(xx),yy,sample_weight=ww)
        models.append(calibrated)
    joblib.dump((bank,models),destination/"ensemble.joblib",compress=3)


def predict(bundle,texts,vectors):
    bank,models = bundle
    x = transform(bank,texts,vectors).reshape(len(texts),-1)
    probs = [m.predict_proba(x if i==0 else linear(x)) for i,m in enumerate(models)]
    soft = np.average(probs[1:],axis=0,weights=[1,2,2])
    votes = sum(np.eye(K)[p.argmax(axis=1)] for p in probs[1:])
    return dict(zip(NAMES,[probs[0].argmax(axis=1),soft.argmax(axis=1),
                           (votes+.1*soft).argmax(axis=1)]))


def baseline(vectors):
    base = NEW/"diverse"
    a,b = features(vectors,joblib.load(base/"features.joblib"),"diverse")
    return {name:joblib.load(base/(name+".joblib")).predict(b if i==0 else a).ravel().astype(int)
            for i,name in enumerate(NAMES)}


def score(y,p):
    return dict(accuracy=float(np.mean(y==p)),macro_f1=float(f1_score(y,p,average="macro")),
                food_fp=int(((p==2)&(y!=2)).sum()),
                f1=dict(zip(CLASSES,f1_score(y,p,labels=range(K),average=None,zero_division=0).tolist())))


def challenge(encoder):
    known = set()
    for text in sum(vocabulary(),[])+read(TEMP/"train.json"):
        known.update(normalize(text).split())
    # Include raw training words removed by the preprocessing pipeline.
    from src.text_processing import clean_text
    for _,_,_,text in rows("train"):
        known.update(text.lower().split())
    known.update(clean_text(" ".join(sorted(known))).split())
    examples = [(normalize(t),CLASSES.index(c)) for c,words in phrases("novel.txt").items()
                for t in words if set(normalize(t).split()).isdisjoint(known)]
    examples = sorted(set(examples))
    (REPORT/"challenge.json").write_text(json.dumps({t:CLASSES[j] for t,j in examples},
                                         ensure_ascii=False,indent=2),encoding="utf8")
    texts,y = zip(*examples)
    assert len(set(y))==K and len(set(texts))==len(y)
    return texts,np.array(y),encoder.encode(texts)


def main():
    DEST.mkdir(exist_ok=True)
    REPORT.mkdir(exist_ok=True)
    encoder = Encoder(NEW/"encoder")
    texts,y,vectors = challenge(encoder)
    print("Challenge counts",np.bincount(y),flush=True)
    train(encoder)
    bundle = joblib.load(DEST/"ensemble.joblib")
    report = {}
    def compare(group,y,old,new):
        report[group] = {"n":len(y)}
        for name in NAMES:
            a,b = score(y,old[name]),score(y,new[name])
            report[group][name] = {"before":a,"after":b}
            print(group,name,round(a["accuracy"]*100,3),round(b["accuracy"]*100,3),b["food_fp"])
    compare("challenge",y,baseline(vectors),predict(bundle,texts,vectors))
    y,_,lang,_ = validation()
    data = np.load(TEMP/"validation.npz")
    np.testing.assert_array_equal(y,data["y"])
    x = data["x"]
    vectors = np.load(TEMP/"validation_opt.npy")
    texts = list(map(normalize,read(TEMP/"validation.json")))
    before,after = baseline(vectors),predict(bundle,texts,vectors)
    known = set(sum(vocabulary(),[])+list(map(normalize,read(TEMP/"train.json"))))
    masks = {"all":np.ones(len(y),bool),"unseen_phrase":np.array([t not in known for t in texts])[x]}
    masks.update({name:lang==i for i,name in enumerate(LANG)})
    for group,mask in masks.items():
        compare(group,y[mask],*[{k:p[x[mask]] for k,p in outputs.items()} for outputs in (before,after)])
    (REPORT/"metrics.json").write_text(json.dumps(report,indent=2))


def classify_notes(notes):
    stop = set(read(NEW/"stop.json"))
    texts = [normalize(focus(t,stop)) or t for t in notes]
    pred = predict(joblib.load(DEST/"ensemble.joblib"),texts,Encoder(NEW/"encoder").encode(texts))
    return {k:[CLASSES[i] for i in p] for k,p in pred.items()}


if __name__=="__main__":
    with threadpool_limits(2):
        main()


