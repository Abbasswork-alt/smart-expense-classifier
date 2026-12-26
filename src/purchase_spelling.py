"""Conservative token replacements for the local Purchase Ensemble pilot."""
import re

REPLACEMENTS = {
    "coffe": "coffee", "sandwch": "sandwich", "taxii": "taxi",
    "medicne": "medicine", "shrit": "shirt", "قهوه": "قهوة",
    "تاكسيي": "تاكسي", "قميصص": "قميص", "دوااء": "دواء",
}


def correct_purchase_text(text):
    return re.sub(r"\w+", lambda match: REPLACEMENTS.get(match[0], match[0]), text)
