"""V2 focused text optimized features. Only reads prepared train and validation caches."""
import json,re
import numpy as np
from src.semantic_encoder import Encoder
from src.plus_features import normalize, TIME
from experiments.retrain_v2.data import NEW,OUT,TEMP,CLASSES

DEST=NEW/"optimized"
RESULT=OUT/"optimized"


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
