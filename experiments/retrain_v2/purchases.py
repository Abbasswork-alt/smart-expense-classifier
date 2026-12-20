import csv, json, random
import joblib
from sklearn.pipeline import FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB
from sklearn.neural_network import MLPClassifier
from threadpoolctl import threadpool_limits
from .data import NEW, TEMP, CLASSES, OUT
from pathlib import Path

HERE = Path(__file__).parent
def examples():
    rng = random.Random(613)
    contexts = {
        True: ["near the bus station", "after the movie", "before my flight", "by the clinic",
               "on my way to work", "next to the mall", "after dinner", "for my brother",
               "outside the hotel", "last Friday", "using my phone", "at the airport"],
        False: ["حد موقف الباص", "بعد السينما", "قبل السفر", "جنب المستشفى",
                "بطريقي عالشغل", "حد المول", "بعد الغدا", "لأختي", "حد الفندق",
                "مبارح بالليل", "عالتطبيق", "قبل ما إركب التاكسي"],
    }
    for line in (line for name in ('purchases.txt','variety.txt','everyday.txt','extended.txt')
                 for line in (HERE/name).read_text(encoding='utf-8-sig').splitlines()):
        cat,*items=line.split('|')
        for item in items:
            for prefix in (['','I paid for ','Yesterday I spent $20 on ','My share was ten dollars for '] if item.isascii()
                           else ['','دفعت حق ','مبارح طلع عليي عشرين دولار كرمال ','حطيت مصاري ع']):
                yield prefix+item,cat
            for context in rng.sample(contexts[item.isascii()], 2):
                yield item + " " + context, cat

def rows(lang,split):
    with (TEMP/f'{split}_{lang}.csv').open(encoding='utf8',newline='') as file:
        for i,n,t in csv.reader(file):
            if n=='1':
                yield t,CLASSES[int(i)]

if __name__=='__main__':
    rng=random.Random(42)
    extra=list(examples())
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/'purchases.csv').open('w',encoding='utf8',newline='') as file:
        csv.writer(file).writerows(extra)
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
    vector=FeatureUnion([
        ("chars", TfidfVectorizer(analyzer="char_wb", ngram_range=(3,5),
                                  max_features=32000, sublinear_tf=True, strip_accents="unicode")),
        ("words", TfidfVectorizer(strip_accents="unicode", max_features=15000, sublinear_tf=True,
                                stop_words="english")),
    ], transformer_weights={"chars":1.0, "words":0.85})
    x=vector.fit_transform(texts)
    heads=[LogisticRegression(C=8),ComplementNB(alpha=.1),
           MLPClassifier(hidden_layer_sizes=(32,),batch_size=1024,max_iter=500,tol=.00001,n_iter_no_change=7,random_state=42,learning_rate_init=.006)]
    with threadpool_limits(2):
        for head in heads:
            print(head,flush=True)
            head.fit(x,y)
            print(head.n_iter_ if hasattr(head,"n_iter_") else "done", flush=True)
    nn=heads[-1]
    if nn.n_iter_ >= nn.max_iter:
        raise RuntimeError("NN reached iteration cap")
    (OUT/"purchase_loss.json").write_text(json.dumps(nn.loss_curve_))
    joblib.dump((vector,heads),NEW/'purchases.joblib',compress=3)



