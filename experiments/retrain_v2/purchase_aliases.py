"""Build exact item aliases from the project's labeled purchase catalogs."""
import csv
import json
from collections import defaultdict
from pathlib import Path

from threadpoolctl import threadpool_limits

from experiments.build_conversations import lexicon
from experiments.build_lebanon import catalog
from src import violet_v3_models as violet
from src.purchase_spelling import REPLACEMENTS


def build():
    groups = defaultdict(set)
    labels = defaultdict(set)
    conversation = lexicon()
    for concept in catalog():
        key = concept["concept_id"].split(":")[1]
        for index, side in enumerate(("en_items", "ar_items")):
            items = list(concept[side])
            if key in conversation:
                items.extend(conversation[key]["forms"][index])
            for item in items:
                term = item.strip().casefold()
                bare = term.removeprefix("a ").removeprefix("an ").removeprefix("the ")
                groups[key, index].update((term, bare))
                for variant in (term, bare):
                    labels[variant].add(concept["category"])
    # Include the observed spelling pilot vocabulary, with its reviewed labels.
    for typo, category in zip(("coffe", "sandwch", "taxii", "medicne", "shrit",
                               "قهوه", "تاكسيي", "قميصص", "دوااء"),
                              ("Food", "Food", "Transport", "Health", "Shopping",
                               "Food", "Transport", "Shopping", "Health"), strict=True):
        for term in (typo, REPLACEMENTS[typo]):
            labels[term].add(category)
            groups[typo, "pilot"].add(term)
    vector, heads = violet.checkpoint(violet.MODELS / "retrain_v2/purchases.joblib")
    terms = sorted(labels)
    scores = {}
    for offset in range(0, len(terms), 256):
        batch = terms[offset:offset + 256]
        matrix = vector.transform(batch)
        mean = sum(head.predict_proba(matrix) for head in heads) / len(heads)
        for term, row, size in zip(batch, mean, matrix.getnnz(axis=1)):
            scores[term] = (str(heads[0].classes_[row.argmax()]) if size else "", float(row.max()))
    groups["قهوه", "pilot"].add("coffee")
    aliases = {}
    for (concept, side), forms in groups.items():
        for term in sorted(forms):
            if len(labels[term]) != 1 or scores[term][0] in labels[term]:
                continue
            matches = [peer for peer in forms if labels[peer] == labels[term]
                       and scores[peer][0] in labels[term]]
            if not matches and side in (0, 1):
                matches = [peer for peer in groups[concept, 1 - side] if labels[peer] == labels[term]
                           and scores[peer][0] in labels[term]]
            if matches:
                aliases[term] = max(matches, key=lambda peer: (scores[peer][1], peer))
    aliases.update(dict.fromkeys(("shirt", "a shirt", "the shirt"), "clothing shirt"))
    # Preserve the user's note; supply dish context only for complete item names.
    aliases.update({"gnocchi": "pasta", "مقلوبة": "طبق رز"})
    aliases.update({"ravioli": "pasta", "عكااز": "crutches", "cardigan": "clothing shirt",
                    "برياني": "طبق رز"})
    Path("data/purchase_aliases.json").write_text(
        json.dumps(aliases, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf8")
    with Path("reports/purchase_vocabulary.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("item", "catalog_labels", "model_before", "alias", "model_after"))
        for offset in range(0, len(terms), 256):
            batch = terms[offset:offset + 256]
            for term, result in zip(batch, violet.purchase_predictions(batch)):
                writer.writerow((term, "|".join(sorted(labels[term])), scores[term][0],
                                 aliases.get(term, ""), max(result, key=result.get, default="")))


if __name__ == "__main__":
    with threadpool_limits(1):
        build()
