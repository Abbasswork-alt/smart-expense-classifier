"""V2 focused text optimized features. Only reads prepared train and validation caches."""
import json,re
import numpy as np
from src.semantic_encoder import Encoder
from src.text_processing import clean_text
from experiments.retrain_v2.data import NEW,OUT,TEMP,CLASSES

DEST=NEW/"optimized"
RESULT=OUT/"optimized"
TIME=set("""monday tuesday wednesday thursday friday saturday sunday yesterday today evening morning weekend holidays shift late earlier tonight few days ago afternoon yesterday week last during after before at night homeward
السبت الجمعة الخميس الأربعاء الاربعاء الثلاثاء الاثنين الأحد الاحد وقت دوامي هالمسا هالصبح مبارح اليوم هلق البارحة بآخر الليل قبل بعد العصر الضهر الصبح الدوام اسبوع أيام ايام هالأسبوع هالاسبوع""".split())
for word in tuple(TIME):
    if word.isascii():
        TIME.update(word[:i]+word[i+1]+word[i]+word[i+2:] for i in range(len(word)-1))


def normalize(text):
    return " ".join(w for w in clean_text(text).split() if w not in TIME) or text


def matrix(split,encoder):
    strings=json.loads((TEMP/(split+".json")).read_text(encoding="utf8"))
    keys=[normalize(s) for s in strings]
    unique=sorted(set(keys))
    print(split,len(unique),flush=True)
    vectors=encoder.encode(unique)
    index={t:i for i,t in enumerate(unique)}
    np.save(TEMP/(split+"_opt.npy"),vectors[[index[t] for t in keys]])


if __name__=="__main__":
    DEST.mkdir(exist_ok=True)
    RESULT.mkdir(exist_ok=True)
    encoder=Encoder(NEW/"encoder")
    for split in ["validation","train"]:
        matrix(split,encoder)
