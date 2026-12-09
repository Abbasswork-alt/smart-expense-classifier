"""Score the preserved old winners on the expanded validation split, never test."""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import json
from pathlib import Path
import sys

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.train_unified import read_dataset, evaluate

rows = read_dataset(ROOT / "data/scaled/v1/training_unified.csv")
validation = rows.loc[rows.split.eq("validation")].reset_index(drop=True)
bundle = joblib.load(ROOT / "models/archive/pre_scaled_v1/comparison_top3.joblib")
x = bundle["features"].transform(validation.description)
records = []
for name, model in bundle["models"].items():
    predicted = np.asarray(bundle["classes"])[np.asarray(model.predict(x)).astype(int).reshape(-1)]
    metrics = evaluate(validation, predicted)
    score = float(np.mean([metrics[s]["macro_f1"] for s in ("bank", "everyday", "arabic", "mixed")]))
    records.append(dict(model=name, validation_mean_source_macro_f1=score, validation=metrics))
records.sort(key=lambda r: -r["validation_mean_source_macro_f1"])
output = ROOT / "reports/scaled_v1_comparison/previous_models_expanded_validation.json"
output.write_text(json.dumps(dict(validation_rows=len(validation), leaderboard=records), indent=2) + "\n", encoding="utf-8")
print(json.dumps([{k: r[k] for k in ("model", "validation_mean_source_macro_f1")} for r in records], indent=2))
