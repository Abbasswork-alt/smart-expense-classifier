"""Paired validation benchmark on extracted Lebanese v2 purchase notes."""
import random
import re

import joblib
import numpy as np
import pandas as pd

from experiments.retrain_v2 import context
from experiments.retrain_v2 import fusion as f
from experiments.retrain_v2.data import CLASSES, TEMP, OUT
from src.violet_v3_models import CHECKPOINTS, checkpoint_path
from src.model_comparison import category_scores


def corrupt(text, focused, rng):
    words = list(re.finditer(r"[^\W\d_]{3,}", text))
    priority = [m for m in words if m.group().lower() in focused.lower().split()]
    for match in rng.sample(priority or words, len(priority or words)):
        start, end = match.span()
        i = rng.randrange(start + 1, end)
        op = rng.choice(["delete", "repeat", "transpose"])
        if op == "transpose" and text[i] != text[i-1]:
            return text[:i-1] + text[i] + text[i-1] + text[i+1:], op
        if op == "repeat":
            return text[:i] + text[i] + text[i:], op
        return text[:i] + text[i+1:], "delete"
    raise ValueError(text)


def main():
    dest = OUT / "spelling_scorecard"
    dest.mkdir(exist_ok=True)
    rng = random.Random(4201)
    stop = set(f.read(f.NEW / "stop.json"))
    samples = []
    for language in ["english", "arabic"]:
        data = pd.read_csv(TEMP / f"validation_{language}.csv", names=["label", "events", "clean"])
        for label, group in data.drop_duplicates("clean").groupby("label"):
            for note in group.sample(100, random_state=42).clean:
                typo, edit = corrupt(note, f.focus(note, stop), rng)
                samples.append((language, CLASSES[label], note, typo, edit))
    pairs = pd.DataFrame(samples, columns=["language", "category", "clean", "typo", "edit"])
    pairs.to_csv(dest / "pairs.csv", index=False)
    notes = pairs.clean.tolist() + pairs.typo.tolist()
    features = joblib.load(CHECKPOINTS / "features.joblib").transform(notes)
    probabilities = []
    outputs = {}
    for name in ["Linear SVM", "Logistic Regression", "Voting (Hard)"]:
        model = joblib.load(checkpoint_path(name))
        assert list(model.classes_) == list(range(len(CLASSES)))
        scores, _ = category_scores(model, features)
        probabilities.append(scores)
        outputs[name] = scores.argmax(axis=1)
    texts = [f.normalize(f.focus(note, stop)) or note for note in notes]
    encoder = f.Encoder(f.NEW / "encoder")
    neural, _ = context.predict(encoder, texts, encoder.encode(texts))
    outputs["Context Hard Voting"] = neural["voting_hard"]
    base = np.mean(probabilities, axis=0)
    outputs["Classical blend"] = base.argmax(axis=1)
    # Treat the neural profile as a fourth voter alongside the three classifiers.
    outputs["Combined"] = (3 * base + np.eye(len(CLASSES))[neural["voting_hard"]]).argmax(axis=1)
    results = []
    for name, pred in outputs.items():
        clean, typo = np.split(np.array(CLASSES)[pred], 2)
        for (lang, category), group in pairs.groupby(["language", "category"]):
            a = clean[group.index] == category
            b = typo[group.index] == category
            results.append((name, lang, category, len(group), a.sum(), b.sum(), (a & ~b).sum()))
    pd.DataFrame(results, columns=["model","language","category","n","clean_correct","typo_correct","broken_by_typo"]).to_csv(dest / "scores.csv", index=False)


if __name__ == "__main__":
    with f.threadpool_limits(3):
        main()

