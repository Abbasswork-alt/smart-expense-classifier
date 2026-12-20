"""Fit on training purchases only. Save model-only and optional hybrid predictions."""
import json
from pathlib import Path
import joblib
import numpy as np
from sklearn.base import clone
from sklearn.model_selection import StratifiedGroupKFold
from threadpoolctl import threadpool_limits
from experiments.retrain_v2.optimized_features import NEW,TEMP,CLASSES,Encoder,normalize
from experiments.retrain_v2.metrics import validation,record
from src.category_cues import cue


NAMES=["catboost","voting_soft","voting_hard"]


def features(vectors,params,profile):
    similarity=(vectors@params["anchors"].T).reshape(len(vectors),7,-1)
    if "padding" in params:
        similarity[:,params["padding"]]=-np.inf
    top=np.sort(similarity,axis=2)[:,:,-3:]
    rel=top-top.mean(axis=1,keepdims=True)
    if profile in ("semantic","balanced","diverse"):
        # Common scale across languages. Measure the two closest meanings per class.
        scores=rel[:,:,-2:].mean(axis=2)
        scores/=np.maximum(scores.std(axis=1,keepdims=True),.025)
        return np.maximum(np.hstack([scores,-scores]),0),scores
    centered=vectors-params["mean"]
    scale,dims=(1.4,32) if profile=="optimized" else (4.,12)
    z=np.hstack([centered,rel.reshape(len(vectors),-1)*scale])
    tree=np.hstack([rel.reshape(len(vectors),-1),params["projection"].transform(vectors)[:,:dims]])
    return np.maximum(np.hstack([z,-z]),0),tree


def fit(profile, additions=None):
    dest=NEW/("diverse" if additions else profile)
    dest.mkdir(exist_ok=True)
    descriptions=json.loads(Path(__file__).with_name("descriptions.json").read_text(encoding="utf-8-sig"))
    domain=json.loads(Path(__file__).with_name("domain.json").read_text(encoding="utf-8-sig"))
    for name in CLASSES:
        if profile!="optimized":
            descriptions[name].extend(domain[name])
    if additions:
        assert profile=="balanced" and set(additions)==set(CLASSES)
        for name in CLASSES:
            descriptions[name].extend(EXTRA.get(name,[]))
    phrases=[s for name in CLASSES for s in descriptions[name]]
    anchors=Encoder(NEW/"encoder").encode(phrases)
    if additions:
        # Pad unequal groups below any cosine similarity at scoring time.
        width=max(map(len,descriptions.values()))
        blocks=[]
        offset=0
        for name in CLASSES:
            size=len(descriptions[name])
            blocks.append(np.pad(anchors[offset:offset+size],((0,width-size),(0,0))))
            offset+=size
        anchors=np.vstack(blocks)
    d=np.load(TEMP/"train.npz")
    keys,n=np.unique(d["x"]*7+d["y"],return_counts=True)
    assert n.sum()==3120000
    index,y=keys//7,keys%7
    vectors=np.load(TEMP/"train_opt.npy")[index]
    groups=[normalize(t) for t in json.loads((TEMP/"train.json").read_text(encoding="utf8"))]
    if additions:
        extra=[normalize(t) for c in CLASSES for t in additions[c]]
        index=np.r_[index,np.arange(len(extra))+len(groups)]
        groups.extend(extra)
        vectors=np.vstack([vectors,Encoder(NEW/"encoder").encode(extra)])
        y=np.r_[y,[j for j,c in enumerate(CLASSES) for _ in additions[c]]]
        n=np.r_[n,np.full(len(extra),np.median(n))]
    w=np.sqrt(n)
    w/=w.mean()
    proj=clone(joblib.load(NEW/"projection.joblib")).fit(vectors)
    params=dict(anchors=anchors,projection=proj,mean=np.average(vectors,axis=0,weights=w).astype("float32"))
    if additions:
        params["padding"]=~anchors.any(axis=1).reshape(7,-1)
    joblib.dump(params,dest/"features.joblib")
    linear,tree=features(vectors,params,profile)
    if profile=="balanced":
        # Rotate the class axes and target together to prevent a particular axis
        # learning a higher prior solely from how its descriptions are worded.
        tree=np.vstack([np.roll(tree,j,axis=1) for j in range(7)])
        linear=np.maximum(np.hstack([tree,-tree]),0)
        y=np.concatenate([(y+j)%7 for j in range(7)])
        w=np.tile(w/7,7)
        index=np.tile(index,7)
    cat=clone(joblib.load(NEW/"catboost.joblib"))
    cat.set_params(depth=4,iterations=300,learning_rate=.095,l2_leaf_reg=5,thread_count=3)
    if profile in ("semantic","balanced"):
        cat.set_params(iterations=110,depth=3)
    cat.fit(tree,y,sample_weight=w)
    joblib.dump(cat,dest/"catboost.joblib")
    print("CatBoost saved",flush=True)
    folds=list(StratifiedGroupKFold(3,shuffle=True,random_state=42).split(linear,y,np.array(groups)[index]))
    models=[]
    for member in joblib.load(NEW/"voting_soft.joblib").estimators_:
        m=clone(member)
        if hasattr(m,"cv"):
            m.set_params(cv=folds,estimator__C=.6)
        elif hasattr(m,"C"):
            m.set_params(C=3.)
        else:
            m.set_params(alpha=.2)
        m.fit(linear,y,sample_weight=w)
        models.append(m)
        print(type(m).__name__,flush=True)
    for name in NAMES[1:]:
        voter=joblib.load(NEW/(name+".joblib"))
        voter.estimators_=models
        voter.estimators=list(zip(["naive_bayes","logistic_regression","linear_svm"],models))
        voter.named_estimators_.update(dict(voter.estimators))
        voter.weights=[1,2,2] if name=="voting_soft" else [1,1,1]
        joblib.dump(voter,dest/(name+".joblib"),compress=2)


EXTRA={
    "Food":["مأكولات ومشروبات","سندويشات ومناقيش","خضار وفواكه طازجة","وجبات لبنانية","bakery rolls","takeaway lunch","وجبة بالمطعم","ألبان وأجبان","حلويات ومخبوزات","مشتريات غذائية"],
    "Shopping":["أغراض منزلية وأدوات تنظيف","ألبسة وأحذية وحقائب","أجهزة واكسسوارات إلكترونية","household goods","phone accessories","clothing purchase","أدوات وأواني المطبخ","مفروشات منزلية","أحذية وملابس رياضية","مواد التنظيف المنزلية","أدوات مدرسية ومكتبية","شراء أجهزة كهربائية","أغراض للبيت","ملابس نسائية ورجالية","شاحن موبايل","سماعات بلوتوث","phone charger","mobile phone case"],
    "Other":["خدمات شخصية ومهنية","خدمات تصليح وصيانة","معاملات إدارية رسمية","خدمات للعناية بالحيوانات","professional services and repairs","personal care services","بدل إيجار السكن","خدمات الحلاقة والتجميل","أتعاب المحامي","رسوم معاملات حكومية","تبرعات خيرية","مصروف غير محدد","خياطة وتعديل الملابس","خدمات التنظيف المنزلي","hotel accommodation and lodging","administrative fees"],
}


def classify(vectors,strings,profile="semantic"):
    dest=NEW/profile
    linear,tree=features(vectors,joblib.load(dest/"features.joblib"),profile)
    labels=[cue(normalize(t)) for t in strings]
    overrides=np.array([CLASSES.index(k) if k else -1 for k in labels])
    for name in NAMES:
        model=joblib.load(dest/(name+".joblib"))
        raw=np.ravel(model.predict(tree if name=="catboost" else linear)).astype(int)
        yield name,raw,np.where(overrides>=0,overrides,raw)


def evaluate(profile):
    val=validation()
    data=np.load(TEMP/"validation.npz")
    np.testing.assert_array_equal(data["y"],val[0])
    strings=json.loads((TEMP/"validation.json").read_text(encoding="utf8"))
    for name,raw,hybrid in classify(np.load(TEMP/"validation_opt.npy"),strings,profile):
        for stage,p in [(profile,raw),(profile+"_cues",hybrid)]:
            record(stage,name,p[data["x"]],val)


if __name__=="__main__":
    with threadpool_limits(2),joblib.parallel_backend("threading",n_jobs=1):
        import argparse
        parser=argparse.ArgumentParser()
        parser.add_argument("--profile",choices=["optimized","domain","semantic","balanced"],default="balanced")
        profile=parser.parse_args().profile
        fit(profile)
        evaluate(profile)


