"""Score one expense with the three classifiers selected in the comparison notebook."""
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import VotingClassifier
from sklearn.pipeline import Pipeline

from src.predict import UnrecognizedDescription
from src.text_processing import clean_text

MODEL_FILE = Path(__file__).resolve().parents[1] / "models" / "comparison_top3.joblib"
MAX_DESCRIPTION_LENGTH = 1000


@lru_cache(maxsize=1)
def _read_bundle(path, modified_ns):
    # Key by modification time so a completed notebook rerun takes effect.
    return joblib.load(path)


def load_bundle():
    return _read_bundle(MODEL_FILE, MODEL_FILE.stat().st_mtime_ns)


def category_scores(model, features):
    """Return columns in the estimator's classes_ order, including vote fractions."""
    classifier = model[-1] if isinstance(model, Pipeline) else model
    if isinstance(classifier, VotingClassifier) and classifier.voting == "hard":
        votes = model.transform(features)
        weights = None
        if classifier.weights is not None:
            weights = [w for w, (_, est) in zip(classifier.weights, classifier.estimators)
                       if est != "drop"]
        fractions = [np.average(votes == i, axis=1, weights=weights)
                     for i in range(len(classifier.classes_))]
        return np.column_stack(fractions), "Vote share"
    return np.asarray(model.predict_proba(features)), "Estimated probability"


def compare_expense(description, bundle=None):
    """Return three predictions and up to three supporting words per model.

    Removing a word removes every occurrence. Rank positive changes in the
    original winner's score, keeping input order for equal changes.
    """
    if not isinstance(description, str) or not description.strip():
        raise UnrecognizedDescription("Enter an expense description.")
    if len(description) > MAX_DESCRIPTION_LENGTH:
        raise UnrecognizedDescription(f"Use at most {MAX_DESCRIPTION_LENGTH} characters per expense.")
    tokens = clean_text(description).split()
    if not tokens:
        raise UnrecognizedDescription("Describe what you bought or paid for using words.")
    bundle = load_bundle() if bundle is None else bundle
    words = list(dict.fromkeys(tokens))
    variants = [description, *(" ".join(t for t in tokens if t != word) for word in words)]
    features = bundle["features"].transform(variants)
    if not features[0].nnz:
        raise UnrecognizedDescription("Add more detail about what you bought or paid for.")

    results = []
    for name, model in bundle["models"].items():
        scores, score_type = category_scores(model, features)
        labels = [bundle["classes"][int(i)] for i in model.classes_]
        winner = int(scores[0].argmax())
        confidence = float(scores[0, winner])
        effects = confidence - scores[1:, winner]
        ranked = sorted(zip(words, effects), key=lambda item: -item[1])
        results.append({
            "model": name, "category": labels[winner], "confidence": confidence,
            "score_type": score_type,
            "words": [word for word, change in ranked if change > 1e-7][:3],
            "scores": dict(zip(labels, map(float, scores[0]))),
        })
    return results
