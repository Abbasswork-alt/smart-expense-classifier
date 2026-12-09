"""Deterministic, annotated synthetic expense scenarios (standard library only).

The catalog owns meanings and labels. Renderers only vary their wording.
No internet post or observed transaction is represented as a generated row.
"""
from __future__ import annotations

import csv
import hashlib
import random
import re
from pathlib import Path

from src.text_processing import clean_text

VERSION = "1.0.0"
SEED = 20261201
CATEGORIES = ("Bills", "Entertainment", "Food", "Health", "Other", "Shopping", "Transport")
LANGUAGES = ("arabic", "english", "mixed")
SOURCE = {"arabic": "arabic", "english": "everyday", "mixed": "mixed"}
SPLITS = ("train", "validation", "test")
PROPORTIONS = {1: 80, 2: 12, 3: 6, 4: 2}

# Parallel context pairs, split before any rendering; none assert another purchase.
CONTEXTS = [
    ("While I was out running errands", "وأنا برا عم خلص مشاويري"),
    ("Before heading back to the apartment", "قبل ما ارجع عالشقة"),
    ("After finishing a long day", "بعد ما خلصت نهار طويل"),
    ("During a quiet afternoon", "خلال بعد ضهر هادي"),
    ("On my way back from visiting relatives", "وأنا راجع من زيارة القرايب"),
    ("When I checked what needed doing today", "لما شفت شو لازم اعمل اليوم"),
    ("Before the evening got busy", "قبل ما يصير المسا مزدحم"),
    ("During a short break from work", "خلال استراحة قصيرة من الشغل"),
    ("When I finally had some free time", "لما صار عندي شوية وقت فاضي"),
    ("As I was organizing the day's expenses", "وأنا عم رتب مصاريف النهار"),
    ("After meeting my sister in the neighborhood", "بعد ما التقيت أختي بالحي"),
    ("Before my friends came over", "قبل ما يجوا رفقاتي لعندي"),
    ("Once I had finished my morning tasks", "بعد ما خلصت شغل الصبح"),
    ("While I was walking through the city center", "وأنا عم امشي بوسط المدينة"),
    ("After I remembered an errand I had postponed", "بعد ما تذكرت مشوار كنت مأجله"),
    ("When I had a little time before my next appointment", "لما صار عندي وقت قبل موعدي التاني"),
    ("At the end of a particularly busy week", "بآخر أسبوع كان كتير مشغول"),
    ("While I was preparing for the coming days", "وأنا عم جهز للأيام الجاية"),
    ("After checking my list of things to sort out", "بعد ما راجعت لستة الشغلات اللي لازم خلصها"),
    ("During my first trip out of the house today", "بأول طلعة إلي من البيت اليوم"),
    ("Before returning to my usual routine", "قبل ما ارجع لروتيني المعتاد"),
    ("After waiting for the crowd to clear", "بعد ما نطرت تخف العجقة"),
    ("On a day when I was trying to catch up on errands", "بيوم كنت عم حاول لحق مشاويري"),
    ("Once I found a moment between my other tasks", "لما لقيت فرصة بين باقي أشغالي"),
    ("Before setting aside my notebook for the night", "قبل ما حط دفتر ملاحظاتي على جنب للمسا"),
    ("While I was in the neighborhood with my brother", "وأنا بالحي مع أخي"),
    ("After deciding to deal with a few outstanding things", "بعد ما قررت خلص كم شغلة معلقة"),
    ("When I went out earlier than usual", "لما طلعت أبكر من العادة"),
    ("After my afternoon plans changed", "بعد ما تغيرت خططي لبعد الضهر"),
    ("While I was sorting out my personal spending", "وأنا عم رتب مصروفي الشخصي"),
    ("Before the shops in the area got crowded", "قبل ما تزدحم محلات المنطقة"),
    ("When I passed through the area again", "لما مرقت بالمنطقة مرة تانية"),
    ("After taking a moment to check my notes", "بعد ما اخدت لحظة راجع ملاحظاتي"),
    ("During a gap in my schedule", "خلال فراغ بجدولي"),
    ("Before going to meet my family", "قبل ما روح التقي بأهلي"),
    ("After I got a reminder on my phone", "بعد ما وصلني تذكير عالموبايل"),
]

# Frame identity is exclusive to a partition. Slots have no category-dependent style.
EN_FRAMES = {
    "train": [
        "I paid for {i} {p}, {r}",
        "I spent money on {i} {p}, {r}",
        "I covered the cost of {i} {p}, {r}",
        "My payment was for {i} {p}, {r}",
        "I went ahead with the payment for {i} {p}, {r}",
        "Recorded an expense for {i} {p}, {r}",
        "I sorted out the charge for {i} {p}, {r}",
        "The amount I paid covered {i} {p}, {r}",
    ],
    "validation": [
        "What I ended up paying for was {i} {p}, {r}",
        "The expense in my notes is {i} {p}, {r}",
        "I put down the cost of {i} {p}, {r}",
        "This part of my spending went toward {i} {p}, {r}",
        "My receipt relates to {i} {p}, {r}",
        "There was a payment on my side for {i} {p}, {r}",
        "I made the necessary payment for {i} {p}, {r}",
        "I noted what I spent on {i} {p}, {r}",
    ],
    "test": [
        "The thing I settled up for was {i} {p}, {r}",
        "Looking back at my spending, I had paid for {i} {p}, {r}",
        "One expense I wrote down was {i} {p}, {r}",
        "I have a charge here relating to {i} {p}, {r}",
        "My money went on {i} {p}, {r}",
        "The payment I am keeping track of is for {i} {p}, {r}",
        "I took care of paying for {i} {p}, {r}",
        "I am logging the cost of {i} {p}, {r}",
    ],
}
AR_FRAMES = {
    "train": [
        "دفعت حق {i} {p}، {r}",
        "صرفت على {i} {p}، {r}",
        "غطيت تكلفة {i} {p}، {r}",
        "الدفعة كانت بدل {i} {p}، {r}",
        "خلصت دفع حساب {i} {p}، {r}",
        "سجلت مصروف بدل {i} {p}، {r}",
        "سددت مبلغ مقابل {i} {p}، {r}",
        "المبلغ اللي دفعته غطى {i} {p}، {r}",
    ],
    "validation": [
        "اللي رجعت دفعت حقه هو {i} {p}، {r}",
        "المصروف الموجود بملاحظاتي هو {i} {p}، {r}",
        "حطيت بحساب مصاريفي تكلفة {i} {p}، {r}",
        "هالجزء من المصروف راح على {i} {p}، {r}",
        "وصل الدفع متعلق بموضوع {i} {p}، {r}",
        "كان عندي مبلغ مدفوع مقابل {i} {p}، {r}",
        "عملت الدفعة المطلوبة بدل {i} {p}، {r}",
        "كتبت قديش صرفت على {i} {p}، {r}",
    ],
    "test": [
        "الشغلة اللي صفيت حسابها هي {i} {p}، {r}",
        "لما راجعت مصروفي لقيت إني دفعت بدل {i} {p}، {r}",
        "من المصاريف اللي دونتها كان في {i} {p}، {r}",
        "عندي هون دفعة مرتبطة بموضوع {i} {p}، {r}",
        "المصاري راحت على {i} {p}، {r}",
        "الدفعة اللي عم تابعها هي بدل {i} {p}، {r}",
        "اهتميت بتسديد حساب {i} {p}، {r}",
        "عم دون تكلفة {i} {p}، {r}",
    ],
}
# Both Arabic and English carry meaning. The switch is not an appended label.
MIX_FRAMES = {
    "train": [
        ("دفعت حق {ei} {ap}، {ar}", "arabic_matrix_english_item"),
        ("I paid for {ai} {ep}, {ar}", "english_matrix_arabic_item_reason"),
        ("غطيت cost of {ei} {ap}، {ar}", "intra_clause"),
        ("My payment was for {ei} {ap}, {ar}", "english_to_arabic"),
        ("صرفت على {ai} {ap}, {er}", "arabic_to_english"),
        ("Recorded an expense for {ai} {ep}، {ar}", "alternating"),
        ("سددت payment for {ei} {ap}، {ar}", "intra_clause"),
        ("المبلغ اللي دفعته covered {ei} {ep}، {ar}", "alternating"),
    ],
    "validation": [
        ("اللي رجعت دفعت حقه هو {ei} {ap}، {ar}", "arabic_matrix_english_item"),
        ("The expense in my notes is {ai} {ep}, {ar}", "english_matrix_arabic_item_reason"),
        ("حطيت بحساب مصاريفي the cost of {ei} {ap}، {ar}", "intra_clause"),
        ("This part of my spending went toward {ei} {ap}, {ar}", "english_to_arabic"),
        ("وصل الدفع متعلق بموضوع {ai} {ap}, {er}", "arabic_to_english"),
        ("There was a payment on my side for {ai} {ep}، {ar}", "alternating"),
        ("عملت الدفعة المطلوبة for {ei} {ap}، {ar}", "intra_clause"),
        ("كتبت قديش صرفت on {ei} {ep}، {ar}", "alternating"),
    ],
    "test": [
        ("الشغلة اللي صفيت حسابها هي {ei} {ap}، {ar}", "arabic_matrix_english_item"),
        ("Looking back at my spending, I had paid for {ai} {ep}, {ar}", "english_matrix_arabic_item_reason"),
        ("من المصاريف اللي دونتها كان في {ei} {ap}، {ar}", "arabic_matrix_english_item"),
        ("I have a charge here relating to {ei} {ap}, {ar}", "english_to_arabic"),
        ("المصاري راحت على {ai} {ap}, {er}", "arabic_to_english"),
        ("The payment I am keeping track of is for {ai} {ep}، {ar}", "alternating"),
        ("اهتميت بتسديد حساب {ei} {ap}, {er}", "arabic_to_english"),
        ("عم دون the cost of {ei} {ep}، {ar}", "intra_clause"),
    ],
}

PAYMENTS = [
    ("I used cash for the payment", "دفعت المبلغ كاش"),
    ("I paid with my debit card", "دفعت ببطاقة الخصم"),
    ("The payment went through on my card", "الدفعة تمت على بطاقتي"),
    ("I kept a note of it on my phone", "حفظت ملاحظة عنها عالموبايل"),
    ("I wrote it in my personal expense notebook", "كتبتها بدفتر مصاريفي الشخصي"),
    ("I saved the receipt to check later", "احتفظت بالوصل حتى راجعه بعدين"),
    ("I put the receipt in my bag", "حطيت الوصل بشنطتي"),
    ("I noted it before forgetting the details", "دونتها قبل ما انسى التفاصيل"),
    ("The payment is now in my spending log", "هلق الدفعة صارت بسجل مصروفي"),
    ("I checked the amount before confirming", "تأكدت من المبلغ قبل التأكيد"),
    ("I paid out of my personal budget", "دفعتها من ميزانيتي الشخصية"),
    ("I added it to today's expenses", "ضفتها على مصاريف اليوم"),
]


def digest(value: str, size: int = 12) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:size]


def load_catalog(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        concepts = list(csv.DictReader(handle, delimiter="\t"))
    seen = set()
    for concept in concepts:
        if concept["category"] not in CATEGORIES or not all(concept.values()):
            raise ValueError(f"Invalid catalog entry: {concept}")
        concept["concept_id"] = concept["category"].lower() + ":" + concept["subcategory"]
        if concept["concept_id"] in seen:
            raise ValueError("Duplicate concept identifier")
        seen.add(concept["concept_id"])
        for lang in ("en", "ar"):
            concept[lang + "_items"] = concept[lang + "_items"].split("~")
            if len(concept[lang + "_items"]) < 3:
                raise ValueError("Every concept needs three surface forms per language")
    # Explicit deterministic assignments, recorded in the release manifest. New releases
    # must reuse the manifest if extending this release rather than replacing it.
    for category in CATEGORIES:
        group = sorted((c for c in concepts if c["category"] == category),
                       key=lambda c: digest("v1-split:" + c["concept_id"]))
        if len(group) < 24:
            raise ValueError(f"Need at least 24 meanings for {category}")
        for index, concept in enumerate(group):
            concept["split"] = "train" if index < len(group) - 8 else (
                "validation" if index < len(group) - 4 else "test")
    return concepts


def perturb(text: str, language: str, rng: random.Random) -> str:
    """Controlled casual spelling, without adding or deleting purchase events."""
    if language != "english":
        text = text.translate(str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي"}))
    if language != "arabic":
        # A single adjacent-letter typo in an English word, with readable endpoints.
        words = list(re.finditer(r"\b[A-Za-z]{6,}\b", text))
        if words:
            match = rng.choice(words)
            word = match.group()
            positions = [i for i in range(1, len(word) - 2) if word[i] != word[i + 1]]
            if positions:
                i = rng.choice(positions)
                word = word[:i] + word[i + 1] + word[i] + word[i + 2:]
                text = text[:match.start()] + word + text[match.end():]
    return text


def build_plans(concepts: list[dict], per_language: int, seed: int) -> list[dict]:
    if per_language <= 0 or per_language % 500:
        raise ValueError("--per-language must be a positive multiple of 500")
    rng = random.Random(seed)
    pools = {(s, c): [x for x in concepts if x["split"] == s and x["category"] == c]
             for s in SPLITS for c in CATEGORIES}
    plans = []
    for split, pct in zip(SPLITS, (80, 10, 10)):
        for count, weight in PROPORTIONS.items():
            n = per_language * pct * weight // 10000
            for i in range(n):
                if count == 1:
                    labels = [CATEGORIES[i % len(CATEGORIES)]]
                    # Cycle through meanings to ensure coverage even in small smoke runs.
                    pool = pools[split, labels[0]]
                    selected = [pool[(i // len(CATEGORIES)) % len(pool)]]
                else:
                    labels = rng.sample(CATEGORIES, count)
                    selected = [rng.choice(pools[split, c]) for c in labels]
                key = "|".join(sorted(x["concept_id"] for x in selected))
                family_key = digest(key, 24).translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))
                plans.append({"concepts": selected, "split": split,
                              "family": "scvfamily:" + family_key,
                              "parallel_id": f"scv1-p{len(plans):06d}"})
    if len(plans) != per_language:
        raise ValueError("Plan count is not exact for this size")
    rng.shuffle(plans)
    return plans


def render(plan: dict, language: str, rng: random.Random) -> dict:
    split = plan["split"]
    part = SPLITS.index(split)
    context_index = rng.choice(list(range(part * 12, (part + 1) * 12)))
    en_context, ar_context = CONTEXTS[context_index]
    context = en_context if language == "english" else ar_context
    if language == "mixed" and rng.random() < .35:
        context = en_context
    style = rng.choices(("narrative", "casual", "hasty_note"), (65, 20, 15))[0]
    noise_requested = rng.random() < .18
    events = []
    texts = []
    frame_ids = []
    patterns = []
    for concept in plan["concepts"]:
        ei, ai = rng.choice(concept["en_items"]), rng.choice(concept["ar_items"])
        ep, ap, er, ar = (concept[k] for k in ("en_place", "ar_place", "en_reason", "ar_reason"))
        frame_idx = rng.randrange(8)
        frame_ids.append(f"{language}:{split}:{frame_idx}")
        if language == "english":
            text = EN_FRAMES[split][frame_idx].format(i=ei, p=ep, r=er)
        elif language == "arabic":
            text = AR_FRAMES[split][frame_idx].format(i=ai, p=ap, r=ar)
        else:
            frame, pattern = MIX_FRAMES[split][frame_idx]
            patterns.append(pattern)
            text = frame.format(ei=ei, ai=ai, ep=ep, ap=ap, er=er, ar=ar)
        original = text
        if noise_requested:
            text = perturb(text, language, rng)
        if style in ("casual", "hasty_note"):
            text = text.lower()
        if style == "hasty_note":
            text = re.sub(r"[,،.!?؟]", "", text)
        texts.append(text)
        events.append({"category": concept["category"], "subcategory": concept["subcategory"],
                       "concept_id": concept["concept_id"], "text": text,
                       "canonical_text": original})
    if style != "narrative":
        context = context.lower()
    prefix = context + ("، " if language != "english" else ", ")
    if style == "hasty_note":
        prefix = context + " "
    connectors = ("; then ", "; also ", ". Separately, ", ". I also recorded this: ") if language == "english" else (
        "؛ وبعدين ", "؛ وكمان ", ". وبشكل منفصل، ", ". وعندي كمان هالدفعة: ")
    if language == "mixed":
        connectors += ("; then ", ". Also, ")
    description = prefix
    for index, event in enumerate(events):
        if index:
            connector = rng.choice(connectors)
            if style == "hasty_note":
                connector = re.sub(r"[,،.;؛:]", "", connector).lower()
            description += connector
        event["start"] = len(description)
        description += event["text"]
        event["end"] = len(description)
    suffix_index = rng.randrange(len(PAYMENTS))
    suffix_pair = PAYMENTS[suffix_index]
    suffix = suffix_pair[0] if language == "english" else suffix_pair[1]
    if language == "mixed" and rng.random() < .5:
        suffix = suffix_pair[0]
    if rng.random() < .8:
        description += (" " if style == "hasty_note" else ". ") + (
            suffix.lower() if style != "narrative" else suffix)
    if style != "hasty_note":
        description += "."
    labels = sorted({e["category"] for e in events})
    tags = []
    if any(e["text"].casefold() != e["canonical_text"].casefold() for e in events):
        tags.append("controlled_spelling_or_punctuation")
    if style == "hasty_note":
        tags.append("omitted_punctuation")
    refs = ["un_coicop2018", "bls_ce_diary"]
    if language == "mixed":
        refs.extend(["arzen2020", "arabizi2022"])
    return {
        "schema_version": VERSION,
        "record_id": "scv1-" + digest(language + "|" + clean_text(description), 24),
        "parallel_id": plan["parallel_id"], "family": plan["family"],
        "description": description, "language": language, "source": SOURCE[language],
        "split": split, "categories": labels,
        # A multi-category example must never accidentally become an Other training row.
        "target_category": labels[0] if len(labels) == 1 else None,
        "task": "single_category" if len(labels) == 1 else "multi_category_extraction",
        "events": events, "event_count": len(events), "word_count": len(description.split()),
        "register": "everyday_english" if language == "english" else "informal_levantine_arabic",
        "style": style, "noise_tags": tags, "mix_patterns": sorted(set(patterns)),
        "context_id": f"context:{context_index}", "frame_ids": frame_ids,
        "origin": "synthetic", "annotation_method": "catalog_and_rendered_spans",
        "review_status": "automatically_validated_not_individually_human_reviewed",
        "reference_ids": refs,
    }
