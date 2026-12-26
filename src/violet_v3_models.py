"""Serve the existing expense classifiers and the saved twelve-model experiment."""
import json
from functools import lru_cache
from pathlib import Path

import joblib

from src.conversation import extract, folded, non_expense
from src.category_cues import cue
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
    "purchases": "Purchase ensemble",
    "plus": "Violet Plus (experimental)",
    "semantic": "Encoder + NN + Unified", "learned": "Learned bilingual", "phase5": "Phase 5 pilot", "bilingual": "Bilingual pilot",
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
    availability["phase5"] = availability["unified"] and all((MODELS / path).is_file() for path in (
        "phase5/blend.json", "phase5/encoder64.joblib", "semantic_encoder/tokenizer.json",
        "semantic_encoder/model_quantized.onnx"))
    availability["purchases"] = (MODELS / "retrain_v2/purchases.joblib").is_file()
    availability["plus"] = availability["purchases"] and all(
        (ROOT / "data" / name).is_file() for name in ("violet_plus.psv", "violet_terms.psv", "violet_services.psv")
    ) and all(
        (MODELS / "retrain_v2" / path).is_file() for path in (
            "plus/LR.joblib", "plus/NB.joblib", "plus/XGBoost.joblib", "plus/bank.joblib",
            "encoder/model_quantized.onnx", "encoder/tokenizer.json", "stop.json"))
    availability["learned"] = availability["unified"] and all((MODELS / "phase5" / name).is_file() for name in ("typo_ann.joblib", "typo_stack.joblib"))
    availability["semantic"] = availability["learned"] and availability["phase5"] and (MODELS / "phase5/semantic_stack.joblib").is_file()
    availability["bilingual"] = availability["phase5"]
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


def purchase_segments(description):
    return [item.description for item in extract(description)]


@lru_cache(maxsize=1)
def pilot_encoder():
    from src.semantic_encoder import Encoder
    return Encoder(MODELS / "semantic_encoder")


def pilot_result(text):
    from src.text_processing import clean_text
    base = standalone_result(text, "unified")
    if not clean_text(text):
        return base
    folder = MODELS / "phase5"
    weight = json.loads((folder / "blend.json").read_text())["encoder_weight"]
    head = checkpoint(folder / "encoder64.joblib")
    probs = head.predict_proba(pilot_encoder().encode([text]))[0]
    if base["scores"] and set(base["scores"]) != set(head.classes_):
        raise ValueError("Pilot and Unified label sets differ.")
    if not base["scores"]:
        weight = 1.0
    scores = {str(label): float(weight * prob + (1 - weight) * base["scores"].get(label, 0))
              for label, prob in zip(head.classes_, probs)}
    category = max(scores, key=scores.get)
    return dict(base, category=category, scores=scores, score=scores[category], score_kind="Pilot score",
                words=[], review={"status": "Needs review", "reason": "Experimental model, uncalibrated score"})


def learned_result(text, semantic=False):
    import numpy as np
    base = load_language("unified")
    ann = checkpoint(MODELS / "phase5/typo_ann.joblib")
    stack = checkpoint(MODELS / "phase5" / ("semantic_stack.joblib" if semantic else "typo_stack.joblib"))
    features = np.hstack([model.predict_proba([text]) for model in (base, ann)])
    if semantic:
        head = checkpoint(MODELS / "phase5/encoder64.joblib")
        features = np.hstack((features, head.predict_proba(pilot_encoder().encode([text]))))
    scores = dict(zip(stack.classes_, map(float, stack.predict_proba(features)[0])))
    label = max(scores, key=scores.get)
    review_needed = scores[label] < 0.85
    result = empty_result(MODE_NAMES["semantic" if semantic else "learned"], review_status={
        "status": "Needs review" if review_needed else "Accepted",
        "reason": "Confirm the purchase category." if review_needed else ""})
    return dict(result, category=label, scores=scores, score=scores[label], score_kind="Stack score")


def bilingual_result(text):
    label = cue(text)
    if not label:
        return pilot_result(text)
    result = empty_result("Bilingual pilot", review_status={
        "status": "Needs review", "reason": "Category suggested by a purchase keyword. Confirm the item."})
    result["category"] = label
    return result


@lru_cache(maxsize=1)
def purchase_aliases():
    return json.loads((ROOT / "data/purchase_aliases.json").read_text(encoding="utf8"))


def purchase_predictions(texts):
    """Use the same checkpoint and abstention rule for chat and CSV."""
    vector, heads = checkpoint(MODELS / "retrain_v2/purchases.joblib")
    # Resolve complete catalog items only. Longer merchant/service phrases retain their context.
    aliases = purchase_aliases()
    inputs = [aliases.get(text.strip().casefold(), text) for text in texts]
    x = vector.transform(inputs)
    probabilities = sum(head.predict_proba(x) for head in heads) / len(heads)
    for size,row in zip(x.getnnz(axis=1), probabilities):
        yield dict(zip(heads[0].classes_, map(float, row))) if size else {}


def purchase_csv_decisions(texts):
    for offset in range(0,len(texts),256):
        batch=texts[offset:offset+256]
        notes=[extract(t) if len(t)<=MAX_DESCRIPTION_LENGTH else [] for t in batch]
        valid=[parts[0].model_text for parts in notes if len(parts)==1]
        predictions=purchase_predictions(valid) if valid else iter(())
        for text,parts in zip(batch,notes):
            if len(text)>MAX_DESCRIPTION_LENGTH:
                yield "",None,"Needs review","Description too long"
            elif not parts:
                yield "",None,"Needs review","No completed purchase detected"
            elif len(parts)>1:
                yield "",None,"Needs review","Separate the purchases into individual rows"
            else:
                scores=next(predictions)
                label=max(scores,key=scores.get,default="")
                reason=parts[0].warning or ("Confirm the purchase category" if label else "No recognized words")
                yield label,scores.get(label),"Needs review",reason


def purchase_result(text):
    return _scored_result(next(purchase_predictions([text])), "Purchase ensemble", "Mean model score")


def _scored_result(scores, name, kind):
    if not scores:
        return empty_result(name,review_status={"status":"Needs review","reason":"No recognized words"})
    label = max(scores, key=scores.get)
    result = empty_result(name, review_status={
        "status": "Needs review", "reason": "Experimental model. Confirm the purchase category."})
    return dict(result, category=label, scores=scores, score=scores[label], score_kind=kind)


def analyze(description, mode, simplify=None):
    if not isinstance(mode, str) or mode not in MODE_NAMES:
        raise ValueError("Choose one of the available model modes.")
    if not isinstance(description, str) or len(description) > MAX_DESCRIPTION_LENGTH:
        raise ValueError(f"Enter an expense description up to {MAX_DESCRIPTION_LENGTH} characters long.")
    if mode in ("purchases", "plus", "multiple", "phase5", "bilingual", "learned", "semantic"):
        if not description.strip():
            raise ValueError("Describe at least one purchase.")
        if mode == "plus":
            from src import plus_parser, violet_plus
            purchases = plus_parser.extract(description)
        else:
            purchases = extract(description)
        if not purchases:
            intent=non_expense(description) or "unknown"
            return {"mode": mode, "results": [], "intent":intent,
                    "message": f"No completed purchase detected ({intent.replace('_',' ')}). Check the wording before recording an expense."}
        model_inputs = [purchase.model_text for purchase in purchases]
        support = None
        if mode == "purchases" and simplify is not None:
            cleaned = simplify(model_inputs)
            if cleaned is None:
                support = "Groq simplification unavailable. Used original purchase descriptions."
            else:
                model_inputs = cleaned
                support = "Model input: " + " | ".join(cleaned)
        results = []
        if mode == "plus":
            scores = violet_plus.predictions(model_inputs)
        for index, purchase in enumerate(purchases, 1):
            result = (_scored_result(next(scores), "Violet Plus", "Blended score") if mode == "plus"
                      else purchase_result(model_inputs[index - 1]) if mode == "purchases"
                      else learned_result(purchase.model_text, semantic=mode == "semantic") if mode in ("learned", "semantic")
                      else bilingual_result(purchase.model_text) if mode == "bilingual"
                      else pilot_result(purchase.model_text) if mode == "phase5"
                      else standalone_result(purchase.model_text, "unified"))
            if mode in ("purchases", "plus"):
                item = folded(purchase.model_text).strip()
                if item in {"مسخن", "المسخن"}:
                    result.update(category=None, score=None, scores={}, clarification={
                        "kind": "musakhan",
                        "question": "قصدك أكلة المسخّن أو جهاز للتدفئة؟ · Did you mean the dish or a heater?",
                        "options": {"أكلة · Dish": "Food", "جهاز تدفئة · Heater": "Shopping"},
                    }, review={"status": "Needs review", "reason": "Choose the intended meaning."})
                elif item in {"طبق مسخن", "طبق المسخن", "وجبة مسخن", "مسخن كهربائي"}:
                    label = "Shopping" if item == "مسخن كهربائي" else "Food"
                    result.update(category=label, score=None, scores={},
                                  review={"status": "Context identified", "reason": "Explicit item description."})
            if mode in ("purchases", "plus") and not result["category"] and not result.get("clarification"):
                continue
            price = purchase.price
            result.update(name=f"Purchase {index}", description=purchase.description,
                          start=purchase.start, end=purchase.end, model_text=model_inputs[index - 1],
                          amount=price.value if price else None, currency=price.currency if price else None,
                          amount_span=[price.start, price.end] if price else None,
                          resolution=purchase.resolution)
            if purchase.warning:
                prior = result["review"]["reason"]
                result["review"] = {"status": "Needs review",
                                    "reason": " ".join(filter(None, [purchase.warning, prior]))}
            results.append(result)
        if support is not None:
            return {"mode": mode, "results": results, "grok_review": support}
    elif mode == "top3":
        results = [comparison_result(result) for result in compare_expense(description)]
    elif mode == "all":
        results = all_candidates(description)
    else:
        results = [standalone_result(description, mode)]
    return {"mode": mode, "results": results}
