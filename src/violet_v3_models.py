"""Serve the existing expense classifiers and the saved twelve-model experiment."""
import json
import re
from functools import lru_cache
from pathlib import Path

import joblib

from src import predict as english_predict
from src.language_predict import explain_language, load_language
from src.model_comparison import MAX_DESCRIPTION_LENGTH, MODEL_FILE, compare_expense
from src.predict import UnrecognizedDescription
from src.unified_review import review, serving_threshold


ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"
CHECKPOINTS = MODELS / "scaled_v1_candidates"
REPORT = ROOT / "reports/scaled_v1_comparison/comparison_metrics.json"
MODE_NAMES = {
    "multiple": "Multiple Unified", "unified": "Unified", "top3": "Top 3 models", "all": "All 12 models",
    "english": "English", "arabic": "Arabic", "mixed": "Arabic + English",
}


def checkpoint_path(name):
    stem = name.lower().replace(" ", "_").replace("(", "").replace(")", "")
    return CHECKPOINTS / f"{stem}.joblib"


@lru_cache(maxsize=16)
def read_checkpoint(path, modified_ns):
    return joblib.load(path)


def checkpoint(path):
    return read_checkpoint(path, path.stat().st_mtime_ns)


def metadata():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    candidates = []
    feature_file = CHECKPOINTS / "features.joblib"
    for rank, record in enumerate(report["validation_leaderboard"], start=1):
        name = record["model"]
        candidates.append({
            "name": name, "rank": rank,
            "validation_macro_f1": record["validation_macro_f1"],
            "validation_mean_source_macro_f1": record["validation_mean_source_macro_f1"],
            "available": checkpoint_path(name).is_file() and feature_file.is_file(),
        })
    availability = {key: (MODELS / f"{key}.joblib").is_file() for key in ("unified", "arabic", "mixed")}
    availability.update(multiple=availability["unified"], english=english_predict.MODEL_PATH.is_file(), top3=MODEL_FILE.is_file(),
                        all=any(item["available"] for item in candidates))
    return {"classes": report["classes"], "winners": report["winners"], "candidates": candidates,
            "modes": [{"id": key, "name": name, "available": availability[key]} for key, name in MODE_NAMES.items()],
            "threshold": serving_threshold()}


def empty_result(name, *, error=None, review_status=None):
    return {"name": name, "category": None, "score": None, "score_kind": None,
            "scores": {}, "words": [], "review": review_status, "error": error}


def comparison_result(result):
    return {"name": result["model"], "category": result["category"], "score": result["confidence"],
            "score_kind": result["score_type"], "words": result["words"], "scores": result["scores"],
            "review": None, "error": None}


def all_candidates(description):
    info = metadata()
    features = checkpoint(CHECKPOINTS / "features.joblib")
    models = {}
    by_name = {}
    for candidate in info["candidates"]:
        name = candidate["name"]
        try:
            models[name] = checkpoint(checkpoint_path(name))
        except (FileNotFoundError, ImportError):
            by_name[name] = empty_result(name, error="The saved model or its prediction library is unavailable.")
    if not models:
        raise FileNotFoundError("No experiment checkpoints available")
    bundle = {"classes": info["classes"], "features": features, "models": models}
    # This computes features for the input and word omissions once across the twelve models.
    for result in compare_expense(description, bundle):
        by_name[result["model"]] = comparison_result(result)
    return [by_name[candidate["name"]] for candidate in info["candidates"]]


def check_english_encoder(description):
    # The original English predictor can classify bank statements with just the bank model.
    if english_predict._bank_statement(description):
        return
    folder = MODELS / "semantic_encoder"
    encoders = [folder / "model_quantized.onnx", folder / "onnx/model_quantized.onnx"]
    if not ((folder / "tokenizer.json").is_file() and (folder / "english_notes_head.joblib").is_file()
            and any(path.is_file() for path in encoders)):
        raise FileNotFoundError("English notes encoder unavailable")


def standalone_result(description, mode):
    if mode == "english":
        check_english_encoder(description)
    try:
        if not description.strip():
            raise UnrecognizedDescription("Enter an expense description.")
        prediction = explain_language(description, mode)
    except UnrecognizedDescription:
        if mode != "unified":
            raise
        reason = "No recognized words" if description.strip() else "Blank description"
        return empty_result(MODE_NAMES[mode], review_status={"status": "Needs review", "reason": reason})
    if mode == "english":
        # explain_language has initialized this exact English classifier and applied its bank/notes routing.
        probabilities = english_predict._scores([description.strip()])[0]
        classes = english_predict._model.classes_
    else:
        model = load_language(mode)
        probabilities = model.predict_proba([description])[0]
        classes = model.classes_
    review_status = None
    if mode == "unified":
        status, reason = review(prediction["confidence"], serving_threshold())
        review_status = {"status": status, "reason": reason}
    return {"name": MODE_NAMES[mode], "category": prediction["category"], "score": prediction["confidence"],
            "score_kind": "Estimated probability", "words": [item["feature"] for item in prediction["features"]],
            "scores": dict(zip(map(str, classes), map(float, probabilities))), "review": review_status, "error": None}


@lru_cache(maxsize=1)
def purchase_boundary():
    # Inter-event gaps observed at least ten times in the synthetic training split.
    gaps = json.loads((ROOT / "data/multiple_unified_connectors.json").read_text(encoding="utf-8"))
    # Unpunctuated "also" occurs inside ordinary single expenses.
    gaps = [gap for gap in gaps if gap.strip() != "also"]
    # Notes often use "payed for" or "paying for" to introduce the next purchase.
    verbs = r"(?:bought|paid|pay(?:ed|ing)?(?=\s+for\b)|took|purchased|ordered|spent|booked|got|اشتريت|شريت|دفعت|طلبت|أخذت|اخدت|ركبت|حجزت)"
    conjunction = rf"(?:[,،]\s*(?:(?:and|ثم)\s+|و\s*)?|\s+(?:and\s+|ثم\s+|و\s*))(?=(?:I\s+)?{verbs}\b)"
    patterns = [re.escape(gap) for gap in sorted(gaps, key=len, reverse=True)]
    return re.compile("|".join([*patterns, conjunction, r"[;؛\n]+"]), re.IGNORECASE)


def purchase_segments(description):
    # A pasted result can end with a category cell followed by the score disclosure.
    # Require both markers; a purchase can legitimately end with a category word.
    description = re.sub(
        r"[ \t]+(?:Bills|Entertainment|Food|Health|Other|Shopping|Transport)"
        r"[ \t]*\r?\n[ \t]*Scores(?: and review status)?[ \t\r\n]*\Z",
        "", description,
    )
    return [text for part in purchase_boundary().split(description)
            if (text := part.strip(" ,،.\t\r\n"))]


def analyze(description, mode):
    if not isinstance(mode, str) or mode not in MODE_NAMES:
        raise ValueError("Choose one of the available model modes.")
    if not isinstance(description, str) or len(description) > MAX_DESCRIPTION_LENGTH:
        raise ValueError(f"Enter an expense description up to {MAX_DESCRIPTION_LENGTH} characters long.")
    if mode == "multiple":
        segments = purchase_segments(description)
        if not segments:
            raise ValueError("Describe at least one purchase.")
        results = []
        for index, text in enumerate(segments, 1):
            result = standalone_result(text, "unified")
            result.update(name=f"Purchase {index}", description=text)
            results.append(result)
    elif mode == "top3":
        results = [comparison_result(result) for result in compare_expense(description)]
    elif mode == "all":
        results = all_candidates(description)
    else:
        results = [standalone_result(description, mode)]
    return {"mode": mode, "results": results}
