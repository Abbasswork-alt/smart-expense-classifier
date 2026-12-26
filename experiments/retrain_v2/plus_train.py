"""Train independent Violet Plus candidates. No test or benchmark notes are read."""
import json
import time
from pathlib import Path
import joblib
import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.naive_bayes import MultinomialNB
from catboost import CatBoostClassifier
from threadpoolctl import threadpool_limits
from . import fusion as f
from .data import CLASSES, NEW, TEMP, OUT, LANG, sha

DEST = NEW / "plus"
REPORT = OUT / "plus"
SUPPLEMENT = Path("data/violet_plus.psv")
SIZES = [(32,), (64,), (128,), (64, 32), (128, 64, 32)]


def matrix(bank, split):
    texts = list(map(f.normalize, f.read(TEMP / (split + ".json"))))
    vectors = np.load(TEMP / (split + "_opt.npy"), mmap_mode="r")
    return np.concatenate([f.transform(bank, texts[i:i+256], vectors[i:i+256])
                           for i in range(0, len(texts), 256)]).astype("float32")


def stats(y, pred):
    result = f.score(y, pred)
    result.pop("food_fp")
    assert len(y) == 390000
    result.update(zip(LANG, (pred == y).reshape(3, -1).mean(1).tolist()))
    return result


def fit():
    DEST.mkdir(exist_ok=True)
    REPORT.mkdir(exist_ok=True)
    vocab = f.vocabulary()
    extra = f.phrases(SUPPLEMENT.resolve())
    assert set(extra) == set(CLASSES)
    for cls, group in zip(CLASSES, vocab):
        group[:] = sorted(set(group).union(map(f.normalize, extra[cls])))
    bank = f.build(f.Encoder(NEW / "encoder"), vocab)
    joblib.dump(bank, DEST / "bank.joblib", compress=3)
    data = np.load(TEMP / "train.npz")
    pairs, n = np.unique(data["x"] * 7 + data["y"], return_counts=True)
    idx, labels = divmod(pairs, 7)
    assert n.sum() == 3120000
    z = matrix(bank, "train")[idx]
    x, y, w = f.rotations(z, labels, np.sqrt(n))
    w = (w / w.mean()).astype("float32")
    valid = np.load(TEMP / "validation.npz")
    a = matrix(bank, "validation").reshape(-1, 42)
    meta = dict(training_events=int(n.sum()), pairs=len(n), supplement=sha(SUPPLEMENT),
                anchors=bank["bounds"][-1].item(), classes=CLASSES, results={})
    print(x.shape, a.shape, flush=True)
    models = {
        "LR": LogisticRegression(C=1, max_iter=500),
        "NB": MultinomialNB(alpha=.2),
        "SVM": LinearSVC(C=.1, dual=False, random_state=42),
        "CatBoost": CatBoostClassifier(depth=4, iterations=100, random_seed=42,
                                        thread_count=2, verbose=False, allow_writing_files=False),
    }
    for sizes in SIZES:
        models["NN_" + "_".join(map(str, sizes))] = MLPClassifier(
            hidden_layer_sizes=sizes, batch_size=1024, learning_rate_init=.003,
            max_iter=60, tol=.0005, n_iter_no_change=5, random_state=42)
    votes = []
    for name, model in models.items():
        start = time.perf_counter()
        train, val = (f.linear(x), f.linear(a)) if name == "NB" else (x, a)
        model.fit(train, y, sample_weight=w)
        path = DEST / (name + ".joblib")
        joblib.dump(model, path, compress=3)
        pred = joblib.load(path).predict(val).reshape(-1).astype(int)
        if name in ("LR", "NB", "SVM"):
            votes.append(np.eye(7)[pred])
        result = stats(valid["y"], pred[valid["x"]])
        result.update(seconds=round(time.perf_counter()-start, 2), size=path.stat().st_size)
        if isinstance(model, MLPClassifier):
            result.update(epochs=model.n_iter_)
        meta["results"][name] = result
        print(name, result["accuracy"], result["seconds"], flush=True)
        (REPORT / "models.json").write_text(json.dumps(meta, indent=2))
    vote = (sum(votes) + votes[0]*.01).argmax(axis=1)
    meta["results"]["vote"] = stats(valid["y"], vote[valid["x"]])
    (REPORT / "models.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    with threadpool_limits(2):
        fit()
