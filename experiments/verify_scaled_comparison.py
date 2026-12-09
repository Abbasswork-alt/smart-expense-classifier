"""Verify the completed expanded-data experiment and optionally publish its winners."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

import joblib
import nbformat
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.model_comparison import compare_expense
from experiments.train_unified import read_dataset, evaluate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    report_dir = ROOT / "reports/scaled_v1_comparison"
    report = json.loads((report_dir / "comparison_metrics.json").read_text(encoding="utf-8"))
    candidate = ROOT / "models/comparison_top3_scaled_v1.joblib"
    bundle = joblib.load(candidate)
    records = report["validation_leaderboard"]
    assert len(records) == 12 and len({r["model"] for r in records}) == 12
    ranking = sorted(records, key=lambda r: (-r["validation_mean_source_macro_f1"], -r["validation_macro_f1"], r["model"]))
    assert report["winners"] == [r["model"] for r in ranking[:3]] == list(bundle["models"])
    assert report["split_sizes"] == {"train": 217152, "validation": 32044, "test": 31728}
    dataset = ROOT / "data/scaled/v1/training_unified.csv"
    assert hashlib.sha256(dataset.read_bytes()).hexdigest() == report["dataset_sha256"]
    nb = nbformat.read(ROOT / "notebooks/05_scaled_unified_model_comparison.ipynb", as_version=4)
    for cell in nb.cells:
        if cell.cell_type == "code":
            assert cell.execution_count is not None
            assert not any(o.output_type == "error" for o in cell.outputs)
    checkpoints = ROOT / "models/scaled_v1_candidates"
    legacy_rows = read_dataset(ROOT / "data/unified_expenses.csv")
    legacy_validation = legacy_rows.loc[legacy_rows.split.eq("validation")].reset_index(drop=True)
    legacy_features = bundle["features"].transform(legacy_validation.description)
    legacy_metrics = {}
    checked = []
    for record in records:
        stem = record["model"].lower().replace(" ", "_").replace("(", "").replace(")", "")
        model = joblib.load(checkpoints / (stem + ".joblib"))
        assert list(model.classes_) == list(range(7))
        meta = json.loads((checkpoints / (stem + ".json")).read_text(encoding="utf-8"))
        assert meta["dataset_sha256"] == report["dataset_sha256"]
        predicted = np.asarray(bundle["classes"])[np.asarray(model.predict(legacy_features)).astype(int).reshape(-1)]
        legacy_metrics[record["model"]] = evaluate(legacy_validation, predicted)
        checked.append(record["model"])
        del model
    descriptions = [
        "I bought a ceramic plate to replace the broken dish in my kitchen",
        "I paid the electricity bill for our apartment this month",
        "I took a taxi home after visiting my friend at the hospital",
        "اشتريت رز وعدس من الدكان حتى حضر غدا للعيلة",
        "دفعت حق معاينة طبيب الأسنان بالعيادة اليوم",
        "جددت اشتراك مشاهدة الأفلام حتى احضر مسلسلات بالبيت",
        "اشتريت a ceramic plate من السوبرماركت بدل الصحن المكسور بالبيت",
        "I paid فاتورة الإنترنت حتى يضل اتصال البيت شغال",
        "دفعت rent للشقة اللي ساكن فيها هالشهر",
    ]
    samples = []
    for description in descriptions:
        results = compare_expense(description, bundle=bundle)
        assert [r["model"] for r in results] == report["winners"]
        for result in results:
            assert len(result["scores"]) == 7
            scores = list(result["scores"].values())
            assert np.isfinite(scores).all() and min(scores) >= 0 and max(scores) <= 1
            assert np.isclose(sum(scores), 1, atol=1e-5)
            assert np.isclose(result["confidence"], max(scores))
        samples.append(dict(description=description, results=results))
    verification = dict(passed=True, candidate_count=len(checked), models_checked=checked,
                        winners=report["winners"], notebook_executed=True, samples=samples,
                        dataset_sha256=report["dataset_sha256"], published=False)
    legacy_summary = [{"model": name, "mean_source_macro_f1": float(np.mean([
        scores[source]["macro_f1"] for source in ("bank", "everyday", "arabic", "mixed")]))}
        for name, scores in legacy_metrics.items()]
    legacy_summary.sort(key=lambda r: -r["mean_source_macro_f1"])
    (report_dir / "legacy_validation.json").write_text(json.dumps(dict(
        leaderboard=legacy_summary, metrics=legacy_metrics), indent=2) + "\n", encoding="utf-8")
    if args.publish:
        backup = ROOT / "models/archive/pre_scaled_v1"
        backup.mkdir(parents=True, exist_ok=True)
        destinations = {
            candidate: ROOT / "models/comparison_top3.joblib",
            report_dir / "comparison_metrics.json": ROOT / "reports/comparison_metrics.json",
            report_dir / "comparison_leaderboard.csv": ROOT / "reports/comparison_leaderboard.csv",
        }
        for source, dest in destinations.items():
            preserved = backup / dest.name
            if dest.exists() and not preserved.exists():
                shutil.copy2(dest, preserved)
            temporary = dest.with_suffix(dest.suffix + ".scaled.tmp")
            shutil.copyfile(source, temporary)
            os.replace(temporary, dest)
        verification["published"] = True
    (report_dir / "verification.json").write_text(json.dumps(verification, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (report_dir / "progress.json").write_text(json.dumps(dict(current_model=None, completed=records,
        status="complete", published=verification["published"]), indent=2), encoding="utf-8")
    print(json.dumps({k: verification[k] for k in ("passed", "candidate_count", "winners", "published")}, indent=2))


if __name__ == "__main__":
    main()
