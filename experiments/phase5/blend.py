"""Tune a single probability weight using the pilot validation set."""
import time,json,joblib,numpy as np
from src.semantic_encoder import Encoder
from src.language_predict import load_language
from experiments.phase5.compare import MODELS,OUT,read,score

if __name__=='__main__':
    va=read('validation')
    base=load_language('unified')
    model=joblib.load(MODELS/'encoder64.joblib')
    encoder=Encoder(MODELS.parent/'semantic_encoder')
    assert list(model.classes_)==list(base.classes_)
    start=time.perf_counter()
    p=base.predict_proba(va[:,0])
    q=model.predict_proba(encoder.encode(va[:,0]))
    elapsed=time.perf_counter()-start
    results={}
    for w in (.25,.5,.75):
        key='blend'+str(int(100*w))
        results[w]=score(key,va,(1-w)*p+w*q,model.classes_,elapsed)
    best=max(results,key=results.get)
    (MODELS/'blend.json').write_text(json.dumps({'encoder_weight':best,'head':'encoder64'}))
