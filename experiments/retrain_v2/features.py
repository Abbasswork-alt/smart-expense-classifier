"""Feature extraction for the Lebanon v2 comparison."""
from collections import Counter
import json
import numpy as np
from experiments.retrain_v2.data import NEW,TEMP,OUT
from experiments.retrain_v2.metrics import rows
from src.text_processing import clean_text


def focus(text,stop):
    words=clean_text(text).split()
    return " ".join(w for w in words if w not in stop)


def build():
    freq=[Counter() for _ in range(7)]
    for y,_,_,text in rows("train"):
        freq[y].update(clean_text(text).split())
    # Remove template tokens common across unrelated categories. No validation input.
    total=sum(freq,Counter())
    stop={w for w,n in total.items() if n>=30 and sum(c[w]>=n*.04 for c in freq)>=5}
    for w in tuple(stop):
        for i in range(len(w)-1):
            typo=w[:i]+w[i+1]+w[i]+w[i+2:]
            if typo in total and total[typo]<total[w]*.05:
                stop.add(typo)
    (NEW/"stop.json").write_text(json.dumps(sorted(stop),ensure_ascii=False),encoding="utf8")
    print("words",len(total),"removed",len(stop),flush=True)
    for split in ["train","validation"]:
        indices={}
        codes=[]
        labels=[]
        for y,_,_,text in rows(split):
            key=focus(text,stop)
            codes.append(indices.setdefault(key,len(indices)))
            labels.append(y)
        (TEMP/(split+".json")).write_text(json.dumps(list(indices),ensure_ascii=False),encoding="utf8")
        np.savez(TEMP/(split+".npz"),x=np.array(codes,dtype=np.int32),y=np.array(labels,dtype=np.uint8))
        print(split,len(indices),len(codes),Counter(codes)[indices.get("")],flush=True)


if __name__=="__main__":
    build()
