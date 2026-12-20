"""Predict one purchase using a saved v2 model without changing the app."""
import argparse,json
import joblib
import numpy as np
from experiments.retrain_v2.data import NEW,CLASSES
from experiments.retrain_v2.features import focus
from experiments.retrain_v2.train import LINEAR,TREES,transform
from src.semantic_encoder import Encoder

NAMES=LINEAR+["voting_soft","voting_hard"]+TREES


def predict(texts,names):
    if not set(names)<=set(NAMES):
        raise ValueError("Unknown classifier")
    stop=set(json.loads((NEW/"stop.json").read_text(encoding="utf8")))
    phrases=[focus(t,stop) for t in texts]
    if not all(phrases):
        raise ValueError("Please specify the purchased item.")
    vectors=Encoder(NEW/"encoder").encode(phrases)
    linear,tree=transform(vectors,joblib.load(NEW/"projection.joblib"))
    result={}
    for name in names:
        model=joblib.load(NEW/(name+".joblib"))
        pred=model.predict(tree if name in TREES else linear)
        result[name]=[CLASSES[int(i)] for i in np.ravel(pred)]
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("description")
    parser.add_argument("--model",choices=NAMES)
    args=parser.parse_args()
    print(json.dumps(predict([args.description],[args.model] if args.model else NAMES),indent=2))
