"""Bounded inference, malformed-input, serving-contract and cache diagnostics."""
import os
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
import csv
import io
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

import joblib
import numpy as np
import pandas as pd
from starlette.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from diagnose import save, digest
from experiments.train_unified import read_dataset
from src.dataset import CATEGORIES
from src import language_predict as lp
from src.model_comparison import compare_expense, category_scores, load_bundle
from src.unified_review import decisions, read_csv, classify_csv, serving_threshold
from src.violet_v3_models import analyze, purchase_segments, metadata, checkpoint_path
from app.api import app as api
from app.comparison import app as comparison
from app.violet_v3 import app as violet


def outcome(call):
    start = time.perf_counter()
    try:
        value = call()
        return dict(ok=True, value=value, seconds=time.perf_counter()-start)
    except Exception as e:
        return dict(ok=False, exception=type(e).__name__, message=str(e), seconds=time.perf_counter()-start)


def main():
    result = {}
    policy = json.loads((ROOT / "reports/expense_audit/review_policy.json").read_text())
    result["policy"] = dict(threshold=serving_threshold(), model_hash_matches=digest(ROOT / "models/unified.joblib") == policy["sha256"])
    fixtures = []
    for split in ["train", "validation", "test"]:
        for source in ["bank", "everyday", "arabic", "mixed"]:
            for label in sorted(CATEGORIES):
                text = f"{split} {source} {label} specimen"
                fixtures.append(dict(description=text, family=text, target_category=label, source=source, split=split))
    base = pd.DataFrame(fixtures)
    validations = {}
    for name, rows in {
        "complete": base,
        "missing_Bills_from_train": base.loc[~(base.split.eq("train") & base.target_category.eq("Bills"))],
        "only_one_training_class": base.loc[~base.split.eq("train") | base.target_category.eq("Food")],
        "missing_Arabic_validation": base.loc[~(base.split.eq("validation") & base.source.eq("arabic"))],
        "empty_validation_Bills": base.loc[~(base.split.eq("validation") & base.target_category.eq("Bills"))],
    }.items():
        path = OUT / ("fixture_" + name + ".csv")
        rows.to_csv(path, index=False)
        validations[name] = outcome(lambda: len(read_dataset(path)))
    result["training_reader_malformed_partitions"] = validations
    cache_dir = OUT / "cache_fixture"
    cache_dir.mkdir(exist_ok=True)
    cache_path = cache_dir / "unified.joblib"
    joblib.dump({"version": "one"}, cache_path)
    lp.load_language.cache_clear()
    with patch.object(lp, "MODEL_PATH", cache_dir / "expense_classifier_final.joblib"):
        first = lp.load_language("unified")
        joblib.dump({"version": "two"}, cache_path)
        second = lp.load_language("unified")
        result["standalone_cache_reload"] = dict(first=first, disk=joblib.load(cache_path), next_read=second)
    lp.load_language.cache_clear()
    # Test only API requests; no network listeners or existing server state are changed.
    clients = {"api": (TestClient(api, raise_server_exceptions=False), "/predict"),
               "comparison": (TestClient(comparison, raise_server_exceptions=False), "/compare"),
               "violet": (TestClient(violet, raise_server_exceptions=False), "/api/analyze")}
    probes = [None, "", "  ", 4, [], "!!!", "12345", "qxzvqzxv", "paid the electricity bill", "دفعت فاتورة الإنترنت", "طلبت pizza للبيت", "bought a ceramic plate from the supermarket", "دفعت اشتراك نتفلكس", "coffee " * 150, "a" * 1001]
    http = []
    for label, (client, route) in clients.items():
        for text in probes:
            t = time.perf_counter()
            r = client.post(route, json=dict(description=text))
            try: body = r.json()
            except ValueError: body = r.text
            http.append(dict(service=label, input=text, status=r.status_code, body=body, seconds=time.perf_counter()-t))
        for raw in [b"{", b"[]", b"null", b'"string"', b"\xff"]:
            r = client.post(route, content=raw, headers={"Content-Type":"application/json"})
            http.append(dict(service=label, raw=repr(raw), status=r.status_code, body=r.text))
    result["http"] = http
    save("behavior_partial.json", result)
    print("HTTP malformed and ordinary probes saved", flush=True)

    vclient = clients["violet"][0]
    cases = {
        "empty": b"", "header_only": b"description\n", "more_cells": b"description\npizza,extra\n", "ragged": b"description,amount\npizza\n", "duplicate_header": b"description,description\npizza,taxi\n", "quoted_newline": b'description\n"pizza\ncoffee"\n', "blank_line": b"description\n\npizza\n", "formula": b'description\n"=SUM(1,2)"\n', "bad_quote": b'description\n"unterminated\n', "long_field": ("description\n" + "pizza " * 25000 + "\n").encode(), "non_utf8": b"description\n\xff\n",
    }
    batch = []
    for name, raw in cases.items():
        r = vclient.post("/api/batch?column=0", content=raw)
        try: body = r.json()
        except ValueError: body = r.text
        # Large inputs and downloads need only diagnostic counts, not full copies.
        if isinstance(body, dict) and "csv" in body:
            body["csv_prefix"] = body.pop("csv")[:400]
            if name == "long_field": body["rows"] = "omitted large row"
        batch.append(dict(case=name, bytes=len(raw), status=r.status_code, body=body))
    result["csv"] = batch
    save("behavior_partial.json", result)

    result["modes"] = {mode: outcome(lambda mode=mode: analyze("طلبت pizza للبيت" if mode != "english" else "Lunch at the sandwich shop", mode)) for mode in ["unified", "english", "arabic", "mixed", "multiple", "all"]}
    print("All model modes exercised", flush=True)
    bundle = load_bundle()
    rows = pd.read_csv(ROOT / "data/scaled/v1/training_unified.csv", keep_default_na=False)
    val = rows.loc[rows.split.eq("validation")].groupby(["source", "target_category"], group_keys=False).sample(n=6, random_state=734).reset_index(drop=True)
    features = bundle["features"].transform(val.description)
    parity = []
    for rec in metadata()["candidates"]:
        model = joblib.load(checkpoint_path(rec["name"]))
        scores, kind = category_scores(model, features)
        expected = np.asarray(model.predict(features)).astype(int).reshape(-1)
        parity.append(dict(name=rec["name"], shape=list(scores.shape), kind=kind, finite=bool(np.isfinite(scores).all()), min=float(scores.min()), max=float(scores.max()), row_sum_error=float(abs(scores.sum(axis=1)-1).max()), winners_match=bool(np.array_equal(expected, model.classes_[scores.argmax(axis=1)]))))
        del model
    result["all12_score_contract"] = parity
    model = lp.load_language("unified")
    scores = model.predict_proba(val.description)
    gated = list(decisions(val.description.tolist(), serving_threshold()))
    result["single_batch_parity"] = dict(rows=len(val), labels_equal=all(g[0]==model.classes_[p.argmax()] for g,p in zip(gated,scores)), max_probability_delta=max(abs(g[1]-float(p.max())) for g,p in zip(gated,scores)), zero_feature_rows=int((model["features"].transform(val.description).getnnz(axis=1)==0).sum()))
    sparse = model["features"].transform(["coffee"])
    result["numerical_invalid"] = {}
    for invalid in [np.nan, np.inf]:
        x = sparse.copy()
        x.data[0] = invalid
        result["numerical_invalid"][str(invalid)] = outcome(lambda: model["classifier"].predict_proba(x).tolist())
    result["empty_direct_batch"] = outcome(lambda: model.predict_proba([]).tolist())
    result["segmentation_probes"] = []
    for text in ["paid for Netflix and coffee", "bought milk and bread", "bought groceries, took a taxi, and purchased headphones", "I paid for cinema and medicine", "اشتريت قهوة ودفعت فاتورة الكهرباء", "paid for a then and now photo book", "bought two shirts; one blue and one red"]:
        result["segmentation_probes"].append(dict(description=text, segments=purchase_segments(text), analysis=outcome(lambda text=text: analyze(text,"multiple"))))
    # Call the documented old UI audit without its expensive model-refitting main().
    import importlib.util
    spec = importlib.util.spec_from_file_location("legacy_audit", ROOT / "tests/audit_classifier.py")
    legacy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(legacy)
    result["legacy_check_demo"] = outcome(legacy.check_demo)
    # Compare every exported vocabulary and IDF with the matching current Python artifact.
    exports = {}
    for language in ["arabic", "unified"]:
        py_model = lp.load_language(language)
        py_features = py_model.calibrated_classifiers_[0].estimator[0] if language == "arabic" else py_model["features"]
        m = json.loads((ROOT / f"mobile/assets/{language}_features.json").read_text(encoding="utf-8"))
        blocks = []
        for block, (name, vec) in zip(m["blocks"], py_features.transformer_list):
            blocks.append(dict(name=name, terms_equal=block["terms"]==vec.get_feature_names_out().tolist(), idf_delta=float(abs(np.asarray(block["idf"])-vec.idf_).max()), weight_equal=block["weight"]==(py_features.transformer_weights or {}).get(name,1), norm_equal=block["norm"]==vec.norm))
        exports[language] = dict(classes_equal=m["classes"]==py_model.classes_.tolist(), block_count_equal=len(m["blocks"])==len(py_features.transformer_list), blocks=blocks)
    result["mobile_metadata_parity"] = exports
    result["runtime_availability"] = {}
    import shutil, importlib.util as iu
    for name in ["dart","flutter","adb","node"]: result["runtime_availability"][name] = shutil.which(name)
    result["runtime_availability"]["ai_edge_litert"] = iu.find_spec("ai_edge_litert") is not None
    save("behavior.json", result)
    print(json.dumps(dict(http_requests=len(http), csv_cases=len(batch), all12=parity, legacy_demo=result["legacy_check_demo"], mobile=exports), ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
