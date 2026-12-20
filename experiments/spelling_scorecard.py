"""Rebuild the paired spelling benchmark and learned bilingual ensemble."""
import csv
import hashlib
import json
import random
import re

import joblib
import numpy as np
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_fscore_support
from threadpoolctl import threadpool_limits

from experiments.phase5.compare import MODELS, OUT, read
from src.language_predict import load_language


def misspell(text):
    rng = random.Random(text)
    words = list(re.finditer(r"[^\W\d_]{2,}", text))
    if not words:
        return text
    word = rng.choice(words)
    i = rng.randrange(word.start(), word.end() - 1)
    variants = [text[:i] + text[i+1:], text[:i] + text[i] + text[i:]]
    if text[i] != text[i+1]:
        variants.append(text[:i] + text[i:i+2][::-1] + text[i+2:])
    return rng.choice(variants)


def run():
    train = read("train")
    valid = read("validation")
    valid = valid[valid[:, 2] != "mixed"]
    calibration = np.array([hashlib.sha256(row[4].encode()).digest()[0] < 80 for row in valid])
    base = load_language("unified")
    nn = joblib.load(MODELS / "ann64.joblib")
    labels = nn.classes_
    assert np.array_equal(labels, base.classes_)
    clean = valid[:, 0]
    noisy = np.array([misspell(t) for t in clean])
    held = ~calibration
    with (OUT / "spelling_benchmark.jsonl").open("w", encoding="utf8") as f:
        for row, typo in zip(valid[held], noisy[held]):
            print(json.dumps(dict(zip(("clean","label","language","release","source","typo"), [*row,typo])), ensure_ascii=False), file=f)
    augmented = clone(nn)
    augmented.fit(np.r_[train[:,0], [misspell(t) for t in train[:,0]]], np.tile(train[:,1], 2))
    joblib.dump(augmented, MODELS / "typo_ann.joblib", compress=2)
    rows = []
    predictions = {}
    for condition, texts in [("clean", clean), ("typo", noisy)]:
        p, q, r = [m.predict_proba(texts) for m in (base, nn, augmented)]
        predictions[condition] = (p,q,r)
    for augmented_mode in (False, True):
        idx = 2 if augmented_mode else 1
        features = {k: np.hstack((v[0],v[idx])) for k,v in predictions.items()}
        keys = ["clean","typo"] if augmented_mode else ["clean"]
        stack = LogisticRegression(max_iter=500).fit(np.vstack([features[k][calibration] for k in keys]), np.tile(valid[calibration,1],len(keys)))
        if augmented_mode:
            joblib.dump(stack, MODELS / "typo_stack.joblib")
        for condition,(p,q,r) in predictions.items():
            variants = {"typo_stack" if augmented_mode else "stack":stack.predict(features[condition])}
            if not augmented_mode:
                variants.update(unified=labels[p.argmax(1)], ann=labels[q.argmax(1)], average=labels[(p+q).argmax(1)])
            for model,pred in variants.items():
                for language in ("english","arabic"):
                    mask = held & (valid[:,2]==language)
                    metrics = precision_recall_fscore_support(valid[mask,1], pred[mask], labels=labels,zero_division=0)
                    for label,(precision,recall,f1,n) in zip(labels,zip(*metrics)):
                        rows.append([language,label,condition,model,int(n),precision,recall,f1,f1>=.85])
    with (OUT/"spelling_scorecard.csv").open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow("language category condition model support precision recall f1 reaches_85".split())
        writer.writerows(rows)


if __name__ == "__main__":
    with threadpool_limits(2):
        run()
