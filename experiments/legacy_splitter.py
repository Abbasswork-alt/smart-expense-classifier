"""Frozen pre-conversational Violet splitter for reproducible comparisons only."""
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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
