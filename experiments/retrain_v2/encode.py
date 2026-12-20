from experiments.retrain_v2.data import TEMP,NEW,Path,sha
from src.semantic_encoder import Encoder
import numpy as np
import json,shutil

if __name__=="__main__":
    directory=NEW/"encoder"
    directory.mkdir(exist_ok=True)
    for filename in ("model_quantized.onnx","tokenizer.json"):
        src=Path("models/semantic_encoder")/filename
        shutil.copyfile(src,directory/filename)
        assert sha(src)==sha(directory/filename)
    encoder=Encoder(directory)
    for name in ["train","validation"]:
        phrases=json.loads((TEMP/(name+".json")).read_text(encoding="utf8"))
        print(name,len(phrases),flush=True)
        blocks=[]
        for i in range(0,len(phrases),1024):
            blocks.append(encoder.encode(phrases[i:i+1024]))
            print(name,i,flush=True)
        np.save(TEMP/(name+"_semantic.npy"),np.vstack(blocks))
