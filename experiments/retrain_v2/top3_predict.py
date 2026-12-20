"""Run the saved top three on individual purchases. No keyword overrides by default."""
import argparse,json
from experiments.retrain_v2.optimize import NEW,Encoder,CLASSES,normalize,classify
from experiments.retrain_v2.features import focus


def predict(texts,with_cues=False,profile="balanced"):
    stop=set(json.loads((NEW/"stop.json").read_text(encoding="utf8")))
    phrases=[normalize(focus(t,stop)) or t for t in texts]
    if not all(t.strip() for t in phrases):
        raise ValueError("Empty purchase")
    if profile in ("fusion","context","lebanese_xlm"):
        if with_cues:
            raise ValueError("This profile is pure ML only")
        if profile=="lebanese_xlm":
            from experiments.retrain_v2.lebanese_xlm import classify_notes
        elif profile=="context":
            from experiments.retrain_v2.context import classify_notes
        else:
            from experiments.retrain_v2.fusion import classify_notes
        return classify_notes(texts)
    vectors=Encoder(NEW/"encoder").encode(phrases)
    return {name:[CLASSES[i] for i in (hybrid if with_cues else raw)]
            for name,raw,hybrid in classify(vectors,phrases,profile)}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("texts",nargs="+")
    parser.add_argument("--with-cues",action="store_true")
    parser.add_argument("--profile",choices=["balanced","diverse","fusion","context","lebanese_xlm"],default="balanced")
    args=parser.parse_args()
    print(json.dumps(predict(args.texts,args.with_cues,args.profile),indent=2))




