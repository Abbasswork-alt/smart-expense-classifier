"""Train the main classifier from the editable combined expense dataset."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sklearn.pipeline import FeatureUnion, Pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.dataset import CATEGORIES
from src.text_processing import clean_text

SOURCES = {"bank", "everyday", "arabic", "mixed"}


def read_dataset(path=None):
    rows = pd.read_csv(path or ROOT / "data/unified_expenses.csv", keep_default_na=False)
    rows["key"] = rows.description.map(clean_text)
    rows["family"] = rows.family.map(clean_text)
    rows["family"] = rows.family.where(rows.family.ne(""), rows.key)
    if rows.key.eq("").any() or set(rows.target_category) != CATEGORIES:
        raise ValueError("Check the descriptions and seven category labels.")
    if set(rows.source) != SOURCES or set(rows.split) != {"train", "validation", "test"}:
        raise ValueError("Check the source and split columns.")
    for column in ["key", "family"]:
        counts = rows.groupby(column)[["split", "target_category"]].nunique()
        if counts.gt(1).any(axis=None):
            raise ValueError(f"Conflicting labels or partitions for {column}: {counts[counts.gt(1).any(axis=1)].index[0]}")
    return rows


def evaluate(rows, predicted):
    result = {}
    for source in ["overall", *sorted(SOURCES)]:
        mask = np.ones(len(rows), dtype=bool) if source == "overall" else rows.source.eq(source).to_numpy()
        truth, guesses = rows.target_category[mask], predicted[mask]
        if not len(truth):
            raise ValueError(f"Missing evaluation rows for {source}")
        precision, recall, f1, _ = precision_recall_fscore_support(
            truth, guesses, labels=sorted(CATEGORIES), average="macro", zero_division=0)
        result[source] = dict(rows=len(truth), correct=int((truth == guesses).sum()),
                              accuracy=accuracy_score(truth, guesses), macro_precision=precision,
                              macro_recall=recall, macro_f1=f1)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/unified_expenses.csv")
    parser.add_argument("--output-model", type=Path, default=ROOT / "models/unified.joblib")
    parser.add_argument("--output-metrics", type=Path, default=ROOT / "reports/unified_metrics.json")
    parser.add_argument("--max-word-features", type=int)
    parser.add_argument("--max-char-features", type=int)
    parser.add_argument("--validate-only", action="store_true",
                        help="Check labels and leakage without fitting or writing a model.")
    args = parser.parse_args()
    if any(value is not None and value <= 0 for value in
           (args.max_word_features, args.max_char_features)):
        parser.error("Feature limits must be positive integers.")
    rows = read_dataset(args.dataset)
    if args.validate_only:
        print(json.dumps({"rows": len(rows), "splits": rows.split.value_counts().to_dict(),
                          "sources": rows.source.value_counts().to_dict(), "valid": True}, indent=2))
        return
    train, val, test = (rows[rows.split == part] for part in ["train", "validation", "test"])
    features = FeatureUnion([
        ("words", TfidfVectorizer(preprocessor=clean_text, ngram_range=(1, 2), dtype=np.float32,
                                 max_features=args.max_word_features)),
        ("chars", TfidfVectorizer(preprocessor=clean_text, analyzer="char_wb", ngram_range=(3, 5), dtype=np.float32,
                                 max_features=args.max_char_features)),
    ])
    x_train = features.fit_transform(train.description)
    x_val = features.transform(val.description)
    best_score = -1
    candidates = {}
    for c in [2, 8]:
        classifier = LogisticRegression(C=c, solver="saga", random_state=42, max_iter=500, tol=0.001)
        classifier.fit(x_train, train.target_category)
        metrics = evaluate(val, classifier.predict(x_val))
        score = float(np.mean([metrics[s]["macro_f1"] for s in sorted(SOURCES)]))
        candidates[c] = score
        if score > best_score:
            best_score, best, validation = score, classifier, metrics
    model = Pipeline([("features", features), ("classifier", best)])
    checksum = hashlib.sha256()
    with args.dataset.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            checksum.update(block)
    results = dict(dataset=str(args.dataset.resolve()), dataset_sha256=checksum.hexdigest(),
                   max_word_features=args.max_word_features, max_char_features=args.max_char_features,
                   train_rows=len(train), selected_C=best.C, validation_mean_source_macro_f1=candidates,
                   validation=validation, test=evaluate(test, model.predict(test.description)))
    args.output_model.parent.mkdir(parents=True, exist_ok=True)
    args.output_metrics.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, args.output_model, compress=3)
    output = json.dumps(results, indent=2)
    args.output_metrics.write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
