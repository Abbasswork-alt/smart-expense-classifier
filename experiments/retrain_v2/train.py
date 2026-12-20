"""Refit 12 classifiers on all Lebanon training purchases, grouped by identical inputs."""
import json, time
import joblib
import numpy as np
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.decomposition import PCA
from sklearn.ensemble import VotingClassifier
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import LabelEncoder
from sklearn.utils import Bunch
from threadpoolctl import threadpool_limits
from experiments.retrain_v2.data import NEW,BACK,OUT,TEMP,CLASSES

LINEAR=["naive_bayes","logistic_regression","linear_svm"]
TREES=["random_forest","lightgbm","xgboost","catboost","bagging","adaboost","gradient_boosting"]


def transform(x,projector):
    centered=x-projector.mean_
    # Positive and negative channels preserve all coordinates and support MultinomialNB.
    return np.maximum(np.hstack([centered,-centered]),0),projector.transform(x)


def save(name,m,x):
    path=NEW/(name+".joblib")
    joblib.dump(m,path,compress=2)
    reloaded=joblib.load(path)
    np.testing.assert_array_equal(np.ravel(m.predict(x[:64])),np.ravel(reloaded.predict(x[:64])))
    print(time.strftime("%H:%M:%S"),"saved and reloaded",name,flush=True)
    return reloaded


def fit():
    d=np.load(TEMP/"train.npz")
    keys,counts=np.unique(d["x"]*7+d["y"],return_counts=True)
    index,y=keys//7,keys%7
    assert counts.sum()==3120000
    vectors=np.load(TEMP/"train_semantic.npy")
    pca=PCA(32,random_state=42).fit(vectors)
    joblib.dump(pca,NEW/"projection.joblib")
    linear,trees=transform(vectors[index],pca)
    weights=counts.astype(float)
    scale=len(weights)/weights.sum()
    print("training",len(weights),"distinct phrase/label pairs",int(weights.sum()),flush=True)
    info=dict(classes=CLASSES,purchases=int(weights.sum()),pairs=len(weights),features="Frozen multilingual ONNX + centered +/- channels or train PCA32",seed=42)
    (NEW/"config.json").write_text(json.dumps(info,indent=2))
    members={}
    for name in LINEAR:
        model=clone(joblib.load(BACK/(name+".joblib")))
        if name=="logistic_regression":
            model.set_params(solver="lbfgs",C=8*scale,tol=1e-6,max_iter=500)
        elif name=="linear_svm":
            folds=list(StratifiedGroupKFold(3,shuffle=True,random_state=42).split(linear,y,index))
            model=CalibratedClassifierCV(model.estimator.set_params(C=2*scale,dual=False),
                                         cv=folds,n_jobs=1)
        model.fit(linear,y,sample_weight=weights)
        members[name]=save(name,model,linear)
    for kind in ("soft","hard"):
        # Both votes reuse the same freshly fitted members. No validation tuning.
        voter=VotingClassifier(list(members.items()),voting=kind,n_jobs=1)
        voter.estimators_=list(members.values())
        voter.named_estimators_=Bunch(**members)
        voter.le_=LabelEncoder().fit(y)
        voter.classes_=voter.le_.classes_
        save("voting_"+kind,voter,linear)
    for name in TREES:
        model=clone(joblib.load(BACK/(name+".joblib"))[-1])
        if "n_jobs" in model.get_params():
            model.set_params(n_jobs=1 if name in ("bagging","random_forest") else 3)
        if name=="catboost":
            model.set_params(thread_count=3)
        print("fitting",name,flush=True)
        model.fit(trees,y,sample_weight=weights)
        save(name,model,trees)


if __name__=="__main__":
    with threadpool_limits(2),joblib.parallel_backend("threading",n_jobs=1):
        fit()
