"""Train the encoder stack on the original calibration partition and score contrast pairs."""
import hashlib
from itertools import combinations

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from threadpoolctl import threadpool_limits

from experiments.spelling_scorecard import MODELS, OUT, read, misspell
from src.violet_v3_models import checkpoint, load_language, pilot_encoder

# Each variant denotes an expense on its own, including the catch-all category.
ITEMS = {
    "Bills": [("the electricity bill","فاتورة الكهربا"), ("the water bill","فاتورة المي"), ("the internet bill","فاتورة الإنترنت")],
    "Entertainment": [("the movie ticket","تذكرة السينما"), ("the concert ticket","تذكرة الحفلة"), ("the arcade game","لعبة الأركيد")],
    "Food": [("the sandwich","السندويشة"), ("the coffee","القهوة"), ("the pizza","البيتزا")],
    "Health": [("the medicine","الدوا"), ("the blood test","فحص الدم"), ("the dental checkup","فحص السنان")],
    "Other": [("the charity donation","التبرّع للجمعية"), ("the wedding gift in cash","النقوط للعرس"), ("the tip","البقشيش")],
    "Shopping": [("the jacket","الجاكيت"), ("the shoes","الكندرة"), ("the handbag","الشنطة")],
    "Transport": [("the taxi fare","أجرة التاكسي"), ("the bus ticket","تذكرة الباص"), ("the parking fee","رسوم الموقف")],
}
FRAMES = [
    ("I paid for {} but skipped {}.", "دفعت حقّ {} وتركت {}."),
    ("{} was free so I only paid for {}.", "{} كان ببلاش ودفعت بس حقّ {}."),
    ("My receipt includes {} but excludes {}.", "عالفاتورة حسبولي {} وما حسبولي {}."),
]


def pairs():
    for a,b in combinations(ITEMS,2):
        for i,frames in enumerate(FRAMES):
            for lang,(language,frame) in enumerate(zip(("English","Lebanese Arabic"),frames)):
                for first,second in [(a,b),(b,a)]:
                    yield dict(language=language, pair=f"{a}/{b}/{i}", category=second if i==1 else first,
                               sentence=frame.format(ITEMS[first][i][lang],ITEMS[second][i][lang]))


def run():
    base = load_language("unified")
    ann = checkpoint(MODELS/"typo_ann.joblib")
    head = checkpoint(MODELS/"encoder64.joblib")
    old = checkpoint(MODELS/"typo_stack.joblib")
    assert all(np.array_equal(base.classes_,m.classes_) for m in (ann,head,old))

    def features(texts):
        return np.hstack((base.predict_proba(texts),ann.predict_proba(texts),
                          head.predict_proba(pilot_encoder().encode(texts))))

    rows = [r for r in read("validation") if r[2]!="mixed" and hashlib.sha256(r[4].encode()).digest()[0]<80]
    texts,labels = zip(*[(r[0],r[1]) for r in rows])
    model = LogisticRegression(max_iter=500).fit(features([*texts,*map(misspell,texts)]),list(labels)*2)
    joblib.dump(model, MODELS/"semantic_stack.joblib")
    df = pd.DataFrame(pairs())
    x = features(df.sentence.tolist())
    df["current"] = old.predict(x[:,:2*len(base.classes_)])
    df["encoder"] = model.predict(x)
    df.to_csv(OUT/"meaning_predictions.csv",index=False)
    scores=[]
    for language,group in df.groupby("language"):
        for name in ("current","encoder"):
            paired = group[name].eq(group.category).groupby(group.pair).all()
            print(language,name,"both correct",paired.sum(),"/",len(paired))
            for category,f1 in zip(base.classes_,f1_score(group.category,group[name],labels=base.classes_,average=None)):
                scores.append(dict(language=language,model=name,category=category,f1=f1,
                                   pair_accuracy=paired[group.loc[group.category==category,"pair"]].mean()))
    summary=pd.DataFrame(scores)
    summary.to_csv(OUT/"meaning_scorecard.csv",index=False)
    print(summary.pivot(index="category",columns=["language","model"],values="f1").round(3))


if __name__=="__main__":
    with threadpool_limits(2):
        run()
