"""Additional comparison models. Run after plus_train."""
import json
import time

import joblib
import numpy as np
from lightgbm import LGBMClassifier
from sklearn.ensemble import (RandomForestClassifier, AdaBoostClassifier,
                              BaggingClassifier, GradientBoostingClassifier)
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits
from xgboost import XGBClassifier

from .plus_train import DEST, REPORT, TEMP, matrix, stats, f


def run():
    bank = joblib.load(DEST / "bank.joblib")
    data = np.load(TEMP / "train.npz")
    pairs, n = np.unique(data["x"] * 7 + data["y"], return_counts=True)
    idx, labels = divmod(pairs, 7)
    x, y, w = f.rotations(matrix(bank, "train")[idx], labels, np.sqrt(n))
    w /= w.mean()
    valid = np.load(TEMP / "validation.npz")
    a = matrix(bank, "validation").reshape(-1, 42)
    results = {}
    models = {
        "XGBoost": XGBClassifier(n_estimators=45, max_depth=3, learning_rate=.15, n_jobs=2, random_state=42),
        "LightGBM": LGBMClassifier(n_estimators=45, num_leaves=8, n_jobs=2, random_state=42, verbosity=-1),
        "GradientBoosting": GradientBoostingClassifier(n_estimators=24, max_depth=3, learning_rate=.2,
                                                       subsample=.15, random_state=42),
        "RandomForest": RandomForestClassifier(n_estimators=48, max_depth=10, n_jobs=1, random_state=42),
        "Bagging": BaggingClassifier(DecisionTreeClassifier(max_depth=8), n_estimators=15,
                                     max_samples=.55, random_state=42),
        "AdaBoost": AdaBoostClassifier(DecisionTreeClassifier(max_depth=5), n_estimators=20, random_state=42)
    }
    # This vote uses only probability-producing heads.
    soft = (joblib.load(DEST / "LR.joblib").predict_proba(a) +
            joblib.load(DEST / "NB.joblib").predict_proba(f.linear(a)) +
            joblib.load(DEST / "CatBoost.joblib").predict_proba(a))
    results["soft"] = stats(valid["y"], soft.argmax(1)[valid["x"]])
    for name, model in models.items():
        start = time.perf_counter()
        model.fit(x, y, sample_weight=w)
        path = DEST / (name + ".joblib")
        joblib.dump(model, path, compress=3)
        pred = joblib.load(path).predict(a).reshape(-1).astype(int)
        result = stats(valid["y"], pred[valid["x"]])
        result.update(seconds=round(time.perf_counter()-start, 2), size=path.stat().st_size)
        results[name] = result
        print(name, result["accuracy"], flush=True)
        (REPORT / "trees.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    with threadpool_limits(2), joblib.parallel_backend("threading", n_jobs=1):
        run()
