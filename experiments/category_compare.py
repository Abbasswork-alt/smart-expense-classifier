"""Compare Unified with focused Phase 5 on synthetic v3 validation only."""
import json
from collections import Counter
from pathlib import Path
import joblib
import numpy as np
from threadpoolctl import threadpool_limits
from experiments.lebanese_eval import synthetic, evaluate
from src.conversation import extract
from src.language_predict import load_language
from src.semantic_encoder import Encoder
from src.text_processing import clean_text


def focused(text):
    parts = extract(text)
    return parts[0].model_text if len(parts)==1 else text


def candidate():
    base = load_language("unified")
    head = joblib.load("models/phase5/encoder64.joblib")
    assert list(head.classes_) == list(base.classes_)
    encoder = Encoder(Path("models/semantic_encoder"))
    cache = {}

    def predict(texts, threshold):
        keys = [clean_text(t) for t in texts]
        missing = sorted(set(keys)-cache.keys())
        if missing:
            probs = head.predict_proba(encoder.encode(missing))
            cache.update(zip(missing, probs))
        if texts:
            scores = .75*base.predict_proba(texts)+.25*np.stack([cache[k] for k in keys])
            for row in scores:
                yield (str(base.classes_[row.argmax()]),)
    return predict


if __name__ == "__main__":
    with threadpool_limits(2):
        evaluate(synthetic(), Path("reports/category_candidate"), "synthetic validation", candidate(), focused)
