"""Small CPU sequence models with trainable embeddings and BPTT."""
from collections import Counter
import time,joblib
import numpy as np
from scipy.special import expit,softmax
from threadpoolctl import threadpool_limits
from src.text_processing import clean_text
from experiments.phase5.compare import read,score,MODELS

D=24
H=24
T=24

def encode(texts,vocab):
    x=np.zeros((len(texts),T),dtype=np.int32)
    for i,text in enumerate(texts):
        words=clean_text(text).split()[-T:]
        x[i,:len(words)]=[vocab.get(w,1) for w in words]
    return x

def initialize(name,size,rng):
    def weight(a,b):
        return rng.normal(0,1/np.sqrt(a),(a,b)).astype('f')
    p={'emb':weight(size,D)*np.sqrt(size/D).astype('f'),'head':weight(H*2,7),'bias':np.zeros(7,'f')}
    p['emb'][0]=0
    if name=='cnn':
        p['conv']=weight(D*3,H*2)
    else:
        for prefix in ['f','b']:
            p[prefix]=weight(D+H,H*(4 if name=='lstm' else 2))
            if name=='gru':
                p[prefix+'n']=weight(D+H,H)
    return p

def recurrent(x,mask,p,k):
    h=np.zeros((len(x),H),'f')
    c=h.copy()
    cache=[]
    features=[]
    gru=k+'n' in p
    for t in range(x.shape[1]):
        inp=x[:,t]
        m=mask[:,t,None]
        z=np.concatenate([inp,h],1)
        a=z@p[k]
        if gru:
            u,r=np.split(expit(a),2,1)
            q=np.concatenate([inp,h*r],1)
            n=np.tanh(q@p[k+'n'])
            cache.append((z,m,h,u,r,q,n))
            new=u*h+(1-u)*n
        else:
            i,f,o=np.split(expit(a[:,:3*H]),3,1)
            n=np.tanh(a[:,3*H:])
            old=c
            c=np.where(m,i*n+f*c,c)
            cache.append((z,m,old,i,f,o,n,c))
            new=o*np.tanh(c)
        h=np.where(m,new,h)
        features.append(h*m)
    count=mask.sum(1,keepdims=True,dtype='f').clip(1)
    def backward(d,g):
        dx=np.zeros_like(x)
        dh=np.zeros_like(h)
        dc=np.zeros_like(h)
        for t in reversed(range(len(cache))):
            z,m,*state=cache[t]
            delta=(dh+d/count)*m
            dh=dh*(~m)
            if gru:
                prev,u,r,q,n=state
                dn=delta*(1-u)*(1-n*n)
                g[k+'n']+=q.T@dn
                dq=dn@p[k+'n'].T
                dx[:,t]+=dq[:,:D]
                dh+=delta*u+dq[:,D:]*r
                da=np.concatenate([delta*(prev-n)*u*(1-u),dq[:,D:]*prev*r*(1-r)],1)
            else:
                old,i,f,o,n,cell=state
                tan=np.tanh(cell)
                dc+=delta*o*(1-tan*tan)
                dc1=dc*m
                da=np.concatenate([dc1*n*i*(1-i),dc1*old*f*(1-f),delta*tan*o*(1-o),dc1*i*(1-n*n)],1)
                dc=np.where(m,dc*f,dc)
            g[k]+=z.T@da
            dz=da@p[k].T
            dx[:,t]+=dz[:,:D]
            dh+=dz[:,D:]
        return dx
    return sum(features)/count,backward

def run(ids,p,y=None):
    x=p['emb'][ids]
    if 'conv' in p:
        windows=np.concatenate([x[:,i:T-2+i] for i in range(3)],2)
        acts=np.maximum(windows@p['conv'],0)
        feat=acts.max(1)
    else:
        f,bf=recurrent(x,ids!=0,p,'f')
        b,bb=recurrent(x[:,::-1],ids[:,::-1]!=0,p,'b')
        feat=np.concatenate([f,b],1)
    probs=softmax(feat@p['head']+p['bias'],axis=1)
    if y is None:
        return probs
    probs[np.arange(len(y)),y]-=1
    d=probs/len(y)
    g={k:np.zeros_like(v) for k,v in p.items()}
    g['head']=feat.T@d
    g['bias']=d.sum(0)
    df=d@p['head'].T
    if 'conv' in p:
        da=np.zeros_like(acts)
        da[np.arange(len(x))[:,None],acts.argmax(1),np.arange(H*2)]=df*(feat>0)
        g['conv']=windows.reshape(-1,D*3).T@da.reshape(-1,2*H)
        dx=np.zeros_like(x)
        for i,part in enumerate(np.split(da@p['conv'].T,3,2)):
            dx[:,i:T-2+i]+=part
    else:
        dx=bf(df[:,:H],g)+bb(df[:,H:],g)[:,::-1]
    np.add.at(g['emb'],ids,dx)
    g['emb'][0]=0
    return g

def train():
    tr=read('train')
    va=read('validation')
    vocab={w:i+2 for i,(w,_) in enumerate(Counter(w for t in tr[:,0] for w in clean_text(t).split()).most_common())}
    x=encode(tr[:,0],vocab)
    v=encode(va[:,0],vocab)
    classes,y=np.unique(tr[:,1],return_inverse=True)
    for name in ('cnn','gru','lstm'):
        rng=np.random.default_rng(525)
        p=initialize(name,len(vocab)+2,rng)
        m={k:np.zeros_like(w) for k,w in p.items()}
        s={k:np.zeros_like(w) for k,w in p.items()}
        step=0
        for epoch in range(5):
            for batch in np.array_split(rng.permutation(len(x)),64):
                g=run(x[batch],p,y[batch])
                step+=1
                for k,a in g.items():
                    m[k]=.9*m[k]+.1*a
                    s[k]=.999*s[k]+.001*a*a
                    p[k]-=.009*np.sqrt(1-.999**step)/(1-.9**step)*m[k]/(np.sqrt(s[k])+1e-8)
            if epoch in (1,4):
                key=name+str(epoch+1)
                start=time.perf_counter()
                pred=np.vstack([run(batch,p) for batch in np.array_split(v,20)])
                score(key,va,pred,classes,time.perf_counter()-start)
                joblib.dump((vocab,p,classes),MODELS/(key+'.joblib'),compress=2)

if __name__=='__main__':
    with threadpool_limits(limits=1):
        train()
