"""Fixed 35-note diagnostic for saved classifiers and app pipelines; no training."""
import csv
import hashlib
import json
import os
from collections import Counter
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
import joblib
import numpy as np
from threadpoolctl import threadpool_limits
from experiments.retrain_v2.predict import NAMES, TREES
from experiments.retrain_v2.features import focus
from experiments.retrain_v2.train import transform
from src.semantic_encoder import Encoder
from src.violet_v3_models import analyze, metadata, checkpoint_path

OUT = Path("reports/five_per_category_20261227")
BASE = Path("models/retrain_v2")
# Labels and notes fixed before running inference. Two English, two Arabic,
# and one mixed note per category. Each note describes one completed expense.
NOTES = {
    "Bills": ["I paid 38 USD for my home electricity bill.", "I paid 22 USD for the monthly internet connection.", "دفعت ١٨ دولار فاتورة المي للبيت", "دفعت ٢٧ دولار اشتراك المولد", "دفعت 14 USD for my mobile data bundle"],
    "Entertainment": ["I paid 17 USD for admission to a comedy show.", "I spent 9 USD renting a movie online.", "دفعت ١٢ دولار تذكرة سينما", "دفعت ٢٠ دولار لنلعب بولينغ", "دفعت 16 USD for concert admission"],
    "Food": ["I bought a lentil soup for 6 USD.", "I paid 11 USD for apples and bananas.", "اشتريت منقوشة زعتر بخمسة دولار", "دفعت ٨ دولار سندويشة شاورما", "اشتريت a chicken sandwich for 7 USD"],
    "Health": ["I paid 45 USD for a dental checkup.", "I bought prescription eye drops for 13 USD.", "دفعت ٣٠ دولار فحص دم بالمختبر", "اشتريت دواء للسعال بعشرة دولار", "دفعت 25 USD for physiotherapy"],
    "Other": ["I paid 8 USD to have a spare key cut.", "I paid 19 USD for dry cleaning my coat.", "دفعت ١٥ دولار لتقصير البنطلون عند الخياط", "دفعت ٢٤ دولار رسوم تحويل بالبنك", "دفعت 35 USD for school tuition"],
    "Shopping": ["I bought a winter jacket for 48 USD.", "I bought a frying pan for 21 USD.", "اشتريت حذاء رياضة بأربعين دولار", "اشتريت مكنسة كهربائية بستين دولار", "اشتريت a phone charger for 12 USD"],
    "Transport": ["I paid 7 USD for a taxi ride to work.", "I spent 32 USD filling my car with petrol.", "دفعت ٣ دولار اجرة الباص", "دفعت ٦ دولار رسم موقف السيارة", "دفعت 10 USD for a train ticket"],
}


def pointer(path):
    return path.exists() and path.open("rb").read(80).startswith(b"version https://git-lfs.github.com/spec/v1")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cases = [dict(id=f"{cat.lower()}_{i+1}", category=cat,
                  language=("english" if i < 2 else "arabic" if i < 4 else "mixed"), text=text)
             for cat, texts in NOTES.items() for i, text in enumerate(texts)]
    assert len(cases) == 35 and Counter(c["category"] for c in cases) == dict.fromkeys(NOTES, 5)
    (OUT / "cases.json").write_text(json.dumps(cases, ensure_ascii=False, indent=2), encoding="utf8")
    results, blocked = [], []

    def record(name, predictions, errors=None):
        for c, pred, err in zip(cases, predictions, errors or [""] * len(cases)):
            results.append(dict(model=name, **c, prediction=pred, correct=int(pred == [c["category"]] and not err), error=err))
        print(name, sum(r["correct"] for r in results if r["model"] == name), "/35", flush=True)

    stop = set(json.loads((BASE / "stop.json").read_text(encoding="utf8")))
    vectors = Encoder(BASE / "encoder").encode([focus(c["text"], stop) for c in cases])
    linear, tree = transform(vectors, joblib.load(BASE / "projection.joblib"))
    labels = json.loads((BASE / "config.json").read_text())["classes"]
    hashes = {}
    for name in NAMES:
        path = BASE / f"{name}.joblib"
        display = "Lebanon v2 / " + name
        if not path.exists() or pointer(path):
            blocked.append(dict(model=display, reason="Missing checkpoint or Git LFS pointer"))
            continue
        try:
            model = joblib.load(path)
            if hasattr(model, "get_params") and "n_jobs" in model.get_params():
                model.set_params(n_jobs=1)
            pred = np.ravel(model.predict(tree if name in TREES else linear))
            record(display, [[labels[int(i)]] for i in pred])
            hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        except Exception as exc:
            blocked.append(dict(model=display, reason=f"{type(exc).__name__}: {exc}"))
    info = metadata()
    for candidate in info["candidates"]:
        name = candidate["name"]
        path = checkpoint_path(name)
        if not path.exists() or pointer(path) or pointer(Path("models/scaled_v1_candidates/features.joblib")):
            blocked.append(dict(model="Scaled v1 / " + name, reason="Missing checkpoint/features or Git LFS pointer"))
        else:
            from src.violet_v3_models import checkpoint
            from src.model_comparison import compare_expense
            try:
                bundle = dict(classes=info["classes"], features=checkpoint(Path("models/scaled_v1_candidates/features.joblib")), models={name: checkpoint(path)})
                record("Scaled v1 / " + name, [[compare_expense(c["text"], bundle)[0]["category"]] for c in cases])
            except Exception as exc:
                blocked.append(dict(model="Scaled v1 / " + name, reason=f"{type(exc).__name__}: {exc}"))
    for mode in info["modes"]:
        if mode["id"] in ("all", "top3"):
            continue  # Display groups, not additional models.
        name = "App / " + mode["name"]
        predictions, errors = [], []
        for case in cases:
            try:
                response = analyze(case["text"], mode["id"])
                predictions.append([r.get("category") for r in response["results"]])
                errors.append("; ".join(str(r["error"]) for r in response["results"] if r.get("error")))
            except Exception as exc:
                predictions.append([])
                errors.append(f"{type(exc).__name__}: {exc}")
        if all(errors):
            blocked.append(dict(model=name, reason=errors[0]))
        else:
            record(name, predictions, errors)
    ranking = []
    for name in sorted({r["model"] for r in results}):
        rows = [r for r in results if r["model"] == name]
        ranking.append(dict(model=name, correct=sum(r["correct"] for r in rows), total=35,
                            errors=sum(bool(r["error"]) for r in rows),
                            **{cat: sum(r["correct"] for r in rows if r["category"] == cat) for cat in NOTES}))
    ranking.sort(key=lambda r: (-r["correct"], r["model"]))
    for path, rows in (("ranking.csv", ranking), ("predictions.csv", results), ("unavailable.csv", blocked)):
        if rows:
            with (OUT / path).open("w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                for row in rows:
                    writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v for k, v in row.items()})
    (OUT / "model_hashes.json").write_text(json.dumps(hashes, indent=2))
    lines = ["# Five examples per category — 27 December 2026", "", "Same 35 assistant-authored notes for every model: seven categories × five examples (two English, two Arabic, one mixed per category). Labels were fixed before inference. Correct means exactly one predicted category matching the expected category; missing/extra rows and abstentions count as incorrect. Amounts and currencies are not scored. No training or tuning. This small diagnostic is not an independent field benchmark; wording may overlap existing vocabulary/training families. Language-specific models are exposed to all three languages. Ties share a rank; alphabetical display within ties has no performance meaning.", "", "Lebanon v2 uses its saved focus/encoder/projection/classifier pipeline. App entries use analyze() with no Groq simplification or correction memory. Scaled v1 and Lebanon v2 are different trained versions of the same classifier families. All/Top 3 are display groups, excluded as duplicate rankings. Unloadable models are listed separately, never assigned zero accuracy. Errors in partially runnable modes count as failures and reflect missing dependencies, not classification quality; exclude those modes when selecting a model. KeyError: 118 means joblib attempted to load a Git LFS pointer instead of checkpoint bytes.", "", "| Rank | Model | Correct | Accuracy | Errors | " + " | ".join(NOTES) + " |", "|---|---|---|---|---|" + "---|" * 7]
    for row in ranking:
        rank = 1 + sum(r["correct"] > row["correct"] for r in ranking)
        lines.append(f"| {rank} | {row['model']} | {row['correct']}/35 | {row['correct']/35:.1%} | {row['errors']} | " + " | ".join(f"{row[c]}/5" for c in NOTES) + " |")
    lines += ["", "## Examples (expected category)", ""]
    lines += [f"- **{c['category']}** ({c['language']}): {c['text']}" for c in cases]
    lines += ["", "## Unavailable models", ""]
    lines += [f"- {r['model']}: {r['reason']}" for r in blocked]
    lines += ["", "See predictions.csv for every model/example prediction, ranking.csv for category totals, cases.json for fixed inputs and model_hashes.json for scored Lebanon-v2 checkpoints."]
    (OUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(json.dumps(ranking, indent=2), flush=True)


if __name__ == "__main__":
    with threadpool_limits(2):
        main()
