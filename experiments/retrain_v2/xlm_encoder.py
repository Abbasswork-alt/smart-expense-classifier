"""Frozen XLM-R base inference from the local float32 safetensors checkpoint."""
import json
from pathlib import Path
import numpy as np
from scipy.special import ndtr, softmax
from tokenizers import Tokenizer
from sklearn.preprocessing import normalize


class XLM:
    def __init__(self, folder=Path("tmp/phase5weights/xlm")):
        path = folder/"model.safetensors"
        with path.open("rb") as stream:
            size = int.from_bytes(stream.read(8),"little")
            header = json.loads(stream.read(size))
        self.params = {}
        for key, spec in header.items():
            if key.startswith("roberta."):
                assert spec["dtype"]=="F32"
                self.params[key[8:]] = np.memmap(path,mode="r",dtype="<f4",shape=tuple(spec["shape"]),
                    offset=8+size+spec["data_offsets"][0])
        self.tokenizer = Tokenizer.from_file(str(folder/"tokenizer.json"))
        self.tokenizer.enable_padding(pad_id=1,pad_token="<pad>")

    def encode(self, texts):
        p = self.params
        def norm(x,key):
            centered = x-x.mean(-1,keepdims=True)
            return centered/np.sqrt((centered**2).mean(-1,keepdims=True)+1e-5)*p[key+".weight"]+p[key+".bias"]
        def dense(x,key):
            return x@p[key+".weight"].T+p[key+".bias"]
        output = []
        for start in range(0,len(texts),32):
            batch = self.tokenizer.encode_batch(texts[start:start+32])
            ids = np.array([s.ids for s in batch])
            mask = ids!=1
            pos = np.cumsum(mask,axis=1)*mask+1
            x = norm(p["embeddings.word_embeddings.weight"][ids]+p["embeddings.position_embeddings.weight"][pos]+
                     p["embeddings.token_type_embeddings.weight"][0],"embeddings.LayerNorm")
            pooled = []
            for layer in range(12):
                key = f"encoder.layer.{layer}."
                q,k,v = [dense(x,key+"attention.self."+name).reshape(*ids.shape,12,64).transpose(0,2,1,3)
                         for name in ("query","key","value")]
                att = softmax(np.where(mask[:,None,None,:],(q@k.swapaxes(-1,-2))/8,-1e4),axis=-1)
                context = (att@v).transpose(0,2,1,3).reshape(x.shape)
                x = norm(x+dense(context,key+"attention.output.dense"),key+"attention.output.LayerNorm")
                h = dense(x,key+"intermediate.dense")
                x = norm(x+dense(h*ndtr(h),key+"output.dense"),key+"output.LayerNorm")
                if layer in (7,11):
                    lexical = mask & (ids!=0) & (ids!=2)
                    pooled.append(normalize((x*lexical[:,:,None]).sum(1)/lexical.sum(1,keepdims=True).clip(1)))
            output.extend(np.hstack(pooled))
        return normalize(np.asarray(output,dtype=np.float32))
