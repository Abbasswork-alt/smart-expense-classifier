from .purchases import *
import numpy as np
from src import violet_v3_models as m
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

dest=Path('reports/pe_seven')
dest.mkdir(exist_ok=True)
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
    labels,target=np.unique(y,return_inverse=True)
    nb=ComplementNB(alpha=.1).fit(x,y)
    print(x.shape,np.allclose(nb.feature_count_,heads[1].feature_count_))
    assert np.allclose(nb.feature_count_,heads[1].feature_count_)
    aliases=m.purchase_aliases()
    notes=[]
    for version in (2,3,4):
        for line in Path(f'data/benchmark/purchase_unseen_v{version}.txt').read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('['):
                gold=line.strip('[]')
            elif line.strip():
                for note in line.split('|'):
                    parts=m.extract(note.strip())
                    t=parts[0].model_text if len(parts)==1 else note.strip()
                    notes.append((version,aliases.get(t.strip().casefold(),t),gold))
    z=v.transform([r[1] for r in notes])
    out=dict(version=[r[0] for r in notes],truth=[list(labels).index(r[2]) for r in notes])
    models=dict(zip(['LR','NB','MLP'],heads))
    models.update(SVM=CalibratedClassifierCV(LinearSVC(C=2,random_state=42),cv=3),
        Cat=CatBoostClassifier(iterations=120,depth=5,border_count=8,learning_rate=.25,thread_count=6,verbose=30,allow_writing_files=False,random_seed=42),
        XGB=XGBClassifier(n_estimators=100,max_depth=6,n_jobs=6,max_bin=16,colsample_bytree=.3,random_state=42),
        LGB=LGBMClassifier(n_estimators=100,n_jobs=6,max_bin=16,verbosity=-1,random_state=42))
    with threadpool_limits(6):
        for name,h in models.items():
            print(name,flush=True)
            if h not in heads:
                h.fit(x,target)
            out[name]=h.predict_proba(z)
            np.savez(dest/'scores.npz',**out)
