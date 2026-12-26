from .purchases import HERE,examples,rows,CLASSES
from .intelligence_data import ROOT,LANG,NEW
import random,json,joblib,numpy as np
from sklearn.feature_selection import SelectKBest,chi2
from sklearn.neural_network import MLPClassifier
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
if __name__=='__main__':
    rng=random.Random(42)
    extra=list(examples())
    data=extra*2
    for lang in ['english','arabic']:
        data.extend(rng.sample(list(rows(lang,'train')),12000))
    for filename in ['domain.json','descriptions.json']:
        for cat,items in json.loads((HERE/filename).read_text(encoding='utf8')).items():
            data.extend([(s,cat) for s in items]*5)
    for filename in ['contrast.txt','lebanese.txt','novel.txt']:
        for line in (HERE/filename).read_text(encoding='utf8').splitlines():
            cat,*items=line.split('|')
            if cat in CLASSES:
                data.extend([(s,cat) for s in items]*3)
    rng.shuffle(data)
    texts,y=zip(*data)
    v,heads=joblib.load(NEW/'purchases.joblib')
    x=v.transform(texts)
    with threadpool_limits(3):
        assert list(heads[0].classes_)==list(CLASSES)
        rng=random.Random(908)
        dev=[item for lang in LANG for item in rng.sample(list(rows(lang,"validation")),4000)]
        dx=v.transform([t for t,c in dev])
        stack=LogisticRegression(C=1,max_iter=500).fit(
            np.hstack([h.predict_proba(dx) for h in heads]),[c for t,c in dev])
        joblib.dump(stack,ROOT/"stack.joblib")
        select=SelectKBest(chi2,k=4096)
        features=select.fit_transform(x,y).astype("float32")
        deep=MLPClassifier(hidden_layer_sizes=(256,128,64),batch_size=512,
            max_iter=80,learning_rate_init=.003,random_state=42,early_stopping=True,
            n_iter_no_change=5,verbose=True).fit(features,y)
        joblib.dump((select,deep),ROOT/"deep.joblib",compress=3)
