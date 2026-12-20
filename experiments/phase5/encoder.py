"""Frozen local ONNX encoder with a trainable nonlinear head."""
import time,joblib,numpy as np
from sklearn.neural_network import MLPClassifier
from threadpoolctl import threadpool_limits
from src.semantic_encoder import Encoder
from experiments.phase5.compare import MODELS,read,score

if __name__=='__main__':
    tr,va=read('train'),read('validation')
    encoder=Encoder(MODELS.parent/'semantic_encoder')
    with threadpool_limits(2):
        x=encoder.encode(tr[:,0])
        print('train embeddings',x.shape,flush=True)
        start=time.perf_counter()
        v=encoder.encode(va[:,0])
        seconds=time.perf_counter()-start
        for h in (64,128):
            name='encoder'+str(h)
            head=MLPClassifier(hidden_layer_sizes=(h,),random_state=525,learning_rate_init=.003,
                               early_stopping=True,max_iter=40,batch_size=128).fit(x,tr[:,1])
            start=time.perf_counter()
            probs=head.predict_proba(v)
            score(name,va,probs,head.classes_,seconds+time.perf_counter()-start)
            joblib.dump(head,MODELS/(name+'.joblib'),compress=2)
