"""Compare single-event classification on the same fixed examples."""
from pathlib import Path
import json,time,joblib,sys
import numpy as np
from sklearn.metrics import f1_score,accuracy_score,confusion_matrix,classification_report
from sklearn.neural_network import MLPClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_pipeline
from threadpoolctl import threadpool_limits
from src.text_processing import clean_text
from src.language_predict import load_language

DATA=Path('data/scaled/phase5')
OUT=Path('reports/phase5')
MODELS=Path('models/phase5')
MODELS.mkdir(parents=True,exist_ok=True)

def read(split):
    return np.asarray(json.loads((DATA/(split+'.json')).read_text(encoding='utf8')))

def score(name,rows,probs,classes,seconds):
    y=rows[:,1]
    pred=np.array(classes)[probs.argmax(axis=1)]
    conf=probs.max(axis=1)
    report={'accuracy':accuracy_score(y,pred),'macro_f1':f1_score(y,pred,average='macro'),
            'seconds':seconds,'labels':list(classes),'confusion':confusion_matrix(y,pred,labels=classes).tolist(),
            'class_report':classification_report(y,pred,output_dict=True,zero_division=0)}
    for col in [2,3]:
        for group in sorted(set(rows[:,col])):
            ids=rows[:,col]==group
            report[str(group)]=f1_score(y[ids],pred[ids],average='macro')
    report['ece_10_bins']=sum(abs((conf[i]- (pred[i]==y[i])).sum())/len(y)
                              for i in (np.minimum(9,(conf*10).astype(int))==j for j in range(10)))
    errors=sorted(np.where(y!=pred)[0],key=lambda i:-conf[i])[:50]
    report['high_confidence_errors']=[[rows[i,0],y[i],pred[i],float(conf[i])] for i in errors]
    (OUT/(name+'.json')).write_text(json.dumps(report,default=float,ensure_ascii=False,indent=2),encoding='utf8')
    print(name,report['accuracy'],report['macro_f1'],flush=True)
    return report['macro_f1']

if __name__=='__main__':
    tr=read('train')
    va=read('validation')
    with threadpool_limits(limits=2):
        for name in ['unified','ann64','ann128']:
            model=load_language('unified') if name=='unified' else make_pipeline(
                TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),max_features=9000,
                                preprocessor=clean_text,sublinear_tf=True,dtype=np.float32),
                MLPClassifier(hidden_layer_sizes=(int(name[3:]),),max_iter=12,batch_size=256,
                              random_state=525,learning_rate_init=.004,early_stopping=True))
            if name!='unified':
                model.fit(tr[:,0],tr[:,1])
                joblib.dump(model,MODELS/(name+'.joblib'),compress=2)
            start=time.perf_counter()
            p=model.predict_proba(va[:,0])
            score(name,va,p,model.classes_,time.perf_counter()-start)

