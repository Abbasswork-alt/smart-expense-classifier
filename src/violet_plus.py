"""Opt-in offline purchase scoring. Does not modify the deployed checkpoint."""
import json
import re
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np

from src.category_cues import cue, MEAL_TIME, BLOCK
from src.conversation import folded
from src.semantic_encoder import Encoder
from src.text_processing import clean_text
from src.plus_features import transform, linear, normalize

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "models/retrain_v2"
DEST = BASE / "plus"
LABELS = ("Bills", "Entertainment", "Food", "Health", "Other", "Shopping", "Transport")


def key(text):
    # Preserve Arabizi numerals in the lexical channel.
    return re.sub(r"[^\w]+", " ", folded(text).lower()).strip()


@lru_cache(maxsize=1)
def purpose_catalog():
    phrases = {}
    for row in (ROOT / "data/violet_purpose.psv").read_text(encoding="utf8").splitlines():
        category, *items = row.split("|")
        for item in items:
            phrases[key(item)] = category
    return phrases


def purpose(text):
    words = key(text).split()
    labels = purpose_catalog()
    for size in (4, 3, 2, 1):
        for i in range(len(words)-size+1):
            phrase = " ".join(words[i:i+size])
            for variant in (phrase, re.sub(r"^(?:بال|ال|لل|و|ب)(?=[ء-ي]{3})", "", phrase)):
                if variant in labels:
                    return labels[variant]
    return None


@lru_cache(maxsize=1)
def resources():
    stop = set(json.loads((BASE / "stop.json").read_text(encoding="utf8")))
    catalog = {}
    lines = []
    for path in ("violet_services.psv", "violet_plus.psv", "violet_terms.psv"):
        lines.extend((ROOT / "data" / path).read_text(encoding="utf8").splitlines())
    for line in lines:
        label, *words = line.split("|")
        for word in words:
            catalog[key(word)] = label
    models = [joblib.load(DEST / (name + ".joblib")) for name in ("LR", "NB", "XGBoost")]
    models[-1].set_params(n_jobs=1)
    return stop, catalog, Encoder(BASE / "encoder"), joblib.load(DEST / "bank.joblib"), models


def item_hint(item, catalog):
    """Prefer specific noun phrases to their parts, e.g. coffee machine vs coffee."""
    value = MEAL_TIME.sub(" ", key(item)).strip()
    if BLOCK.search(value):
        return None
    # A service changes the meaning of a product. An outing after "from"
    # can be a destination, not the object of a fare.
    for category, pattern in (
        ("Transport", r"ride (?:through|via|from|to|booked|with)|car park|taxi ride|"
                      r"(?:سيارة|سياره) (?:للاجار|الاجار|ايجار)|بقطار|موتو تاكسي"),
        ("Entertainment", r"arcade|game credits|video game|ticket for (?:a |the )?(?:match|game)|"
                          r"لعبة (?:كمبيوتر|فيديو)|(?:ماكينات|صالة) (?:تسلية|العاب)|العاب اونلاين|لعب جماعي"),
        ("Bills", r"water bill|electricity bill|utility bill|gas utility|"
                  r"خدمة الغاز|تدفئة منزلية|برودباند|فاتورة (?:كهرباء|مي|مياه)"),
    ):
        if re.search(r"\b(?:" + pattern + r")\b", value):
            return category
    # A later destination, outing or appointment may contain a conflicting cue.
    core = re.split(r"\s+(?:before|after|while|outside|prior to|on my way|"
                    r"قبل|بعد|وقت|من قدام|بطريقي|عند|حد|جنب)\s+", value, maxsplit=1)[0]
    core = re.sub(r"^(?:at (?:the )?|من |عند |ب)(?:hotel|cinema|restaurant|الفندق|السينما|المطعم)\s+",
                  "", core)
    words = core.split()
    for i, first in enumerate(words):
        variants = [first]
        if re.match("[ء-ي]", first):
            for prefix in ("بال", "عال", "لل", "ال", "ب", "ل", "ع", "و"):
                if first.startswith(prefix) and len(first)-len(prefix) >= 3:
                    variants.append(first[len(prefix):])
        for size in range(min(4, len(words)-i), 0, -1):
            for start in variants:
                phrase = " ".join([start, *words[i+1:i+size]])
                if phrase in catalog:
                    return catalog[phrase]
                if size > 1:
                    bare = re.sub(r"(?<= )ال(?=[ء-ي]{3})", "", phrase)
                    if bare in catalog:
                        return catalog[bare]
    return cue(core)


def semantic(inputs, vectors=None):
    _, _, encoder, bank, (lr, nb, tree) = resources()
    vectors = encoder.encode(inputs) if vectors is None else vectors
    x = transform(bank, inputs, vectors).reshape(-1, 42).astype("float32")
    return (lr.predict_proba(x) + nb.predict_proba(linear(x)) + tree.predict_proba(x)) / 3


def channels(texts):
    from src.violet_v3_models import checkpoint, purchase_aliases
    stop, catalog, *_ = resources()
    aliases = purchase_aliases()
    items = [aliases.get(s.strip().casefold(), s) for s in texts]
    v, heads = checkpoint(BASE / "purchases.joblib")
    if any(tuple(h.classes_) != LABELS for h in heads):
        raise ValueError("Unexpected Purchase Ensemble category order")
    x = v.transform(items)
    purchase = np.average([h.predict_proba(x) for h in heads], axis=0, weights=[40,15,45])
    phrases = [normalize(" ".join(w for w in clean_text(t).split() if w not in stop) or t)
               for t in items]
    sem = semantic(phrases)
    support = []
    for item, phrase, known in zip(items, phrases, x.getnnz(axis=1)):
        hint = item_hint(item, catalog)
        if not hint:
            hint = item_hint(phrase, catalog)
        support.append((hint, bool(known)))
    return purchase, sem, support


def predictions(texts):
    if not texts:
        return
    purchase, sem, support = channels(texts)
    for text, a, b, (hint, known) in zip(texts, purchase, sem, support):
        if not known and not hint:
            yield {}
            continue
        scores = .60*a + .40*b
        if hint:
            # Require more than a lexical cue to overturn two strong model votes.
            weight = .25 if a.argmax()==b.argmax() and min(a.max(),b.max())>.72 else .49
            scores = (1-weight)*scores + weight*np.eye(7)[LABELS.index(hint)]
        primary = re.split(r"\s+(?:near|outside|before|after|next to|حد|جنب|قبل|بعد|بطريقي)\s+", text, maxsplit=1, flags=re.I)[0]
        specific = purpose(primary)
        if specific and not BLOCK.search(key(primary)):
            scores = .45*scores + .55*np.eye(7)[LABELS.index(specific)]
        yield dict(zip(LABELS, map(float, scores)))
