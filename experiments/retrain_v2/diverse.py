"""Run from project root with python -m experiments.retrain_v2.diverse."""
import json
from pathlib import Path
import numpy as np
from sklearn.metrics import f1_score
from threadpoolctl import threadpool_limits
from experiments.retrain_v2.optimize import EXTRA, fit, classify, normalize, validation, TEMP, CLASSES
from experiments.retrain_v2.data import OUT, LANG


def run(train=True):
    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))

    additions = {k:v.split("|") for k,v in read(Path(__file__).with_suffix(".json")).items()}
    if train:
        fit("balanced", additions)
    known = set(map(normalize, read(TEMP/"train.json")))
    for source in (additions, EXTRA, read(Path(__file__).with_name("domain.json")),
                   read(Path(__file__).with_name("descriptions.json"))):
        for phrases in source.values():
            known.update(map(normalize, phrases))

    y, _, lang, _ = validation()
    data = np.load(TEMP/"validation.npz")
    np.testing.assert_array_equal(data["y"], y)
    x = data["x"]
    strings = read(TEMP/"validation.json")
    vectors = np.load(TEMP/"validation_opt.npy")
    unseen = np.array([normalize(t) not in known for t in strings])[x]
    masks = {"all": np.ones(len(y),bool), "unseen": unseen}
    for i, name in enumerate(LANG):
        masks[name] = lang == i
        masks[name+"_unseen"] = unseen & (lang == i)
    results = {}
    for profile in ("balanced", "diverse"):
        for name, raw, _ in classify(vectors, strings, profile):
            pred = raw[x]
            scores = results.setdefault(name, {})
            for group, mask in masks.items():
                f = f1_score(y[mask], pred[mask], labels=range(len(CLASSES)), average=None)
                metrics = dict(accuracy=(pred[mask]==y[mask]).mean(), macro_f1=f.mean(), **dict(zip(CLASSES,f)))
                row = scores.setdefault(group, {"n":int(mask.sum())})
                row[profile] = metrics
                if profile == "diverse":
                    row["delta_pp"] = {k:round(100*(v-row["balanced"][k]),4) for k,v in metrics.items()}
    (OUT/"diverse_validation.json").write_text(json.dumps(results,indent=2))
    for name, scores in results.items():
        for group in ("all","unseen","arabic","arabic_unseen"):
            r = scores[group]
            print(name,group,r["n"],*[round(r[p]["accuracy"]*100,3) for p in ("balanced","diverse")],
                  *[r["delta_pp"][k] for k in ("Shopping","Food","Other","macro_f1")])


if __name__ == "__main__":
    with threadpool_limits(2):
        run()

