"""Independently audit generated records, leakage groups and training exports."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import random
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.text_processing import clean_text

LABELS = {"Bills", "Entertainment", "Food", "Health", "Other", "Shopping", "Transport"}
LANGS = ("arabic", "english", "mixed")
PARTS = ("train", "validation", "test")
ARRAY_FIELDS = {"categories", "noise_tags", "reference_ids"}
FLAT_FIELDS = ["record_id", "description", "target_category", "categories", "source", "split",
               "family", "parallel_id", "language", "event_count", "word_count", "origin",
               "annotation_method", "style", "noise_tags", "reference_ids"]
TRAIN_FIELDS = ["description", "target_category", "source", "split", "family", "record_id"]


def sha256_file(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def signature(row, columns):
    values = []
    for key in columns:
        value = row[key]
        if key in ARRAY_FIELDS:
            value = json.loads(value) if isinstance(value, str) else value
        elif value is None:
            value = ""
        else:
            value = str(value)
        values.append(value)
    return hashlib.sha256(json.dumps(values, ensure_ascii=False).encode("utf-8")).digest()[:16]


def audit(folder: Path, similarity=False) -> dict:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    concepts = {c["concept_id"]: c for c in json.loads((folder / "catalog_snapshot.json").read_text(encoding="utf-8"))}
    schema = json.loads((folder / "schema.json").read_text(encoding="utf-8"))
    refs = {x["id"] for x in json.loads((folder / "sources.json").read_text(encoding="utf-8"))["references"]}
    errors = []
    issue_count = Counter()

    def check(condition, issue):
        if not condition:
            issue_count[issue] += 1
            if len(errors) < 40:
                errors.append(issue)

    for name, metadata in manifest["files"].items():
        path = folder / name
        check(path.is_file() and path.stat().st_size == metadata["bytes"], "manifest_file_size")
        check(path.is_file() and sha256_file(path) == metadata["sha256"], "manifest_file_sha256")

    counts = Counter()
    word_hist = {lang: Counter() for lang in LANGS}
    memberships = Counter()
    singles = Counter()
    noise = Counter()
    styles = Counter()
    patterns = Counter()
    group_splits = defaultdict(dict)
    normalized = set()
    expected_csv = {}
    expected_single = {}
    master_language_ids = {lang: set() for lang in LANGS}
    parallel_seen = {}
    samples = defaultdict(list)
    sample_seen = Counter()
    rng = random.Random(73910)
    total = single_count = multi_count = 0
    # A frozen sample receives full JSON Schema validation; all records receive the
    # explicit cross-field checks below, including computed spans and catalog labels.
    from jsonschema import Draft202012Validator
    schema_validator = Draft202012Validator(schema)
    with (folder / "expenses.jsonl").open(encoding="utf-8") as handle:
        for index, line in enumerate(handle):
            row = json.loads(line)
            total += 1
            if index % 1000 == 0:
                check(schema_validator.is_valid(row), "json_schema_sample")
            check(set(row) == set(schema["required"]), "schema_fields")
            language, split = row["language"], row["split"]
            check(language in LANGS and split in PARTS, "language_or_split")
            text, events, labels = row["description"], row["events"], row["categories"]
            check(len(text.split()) > 5 and row["word_count"] == len(text.split()), "word_count")
            check(row["source"] == {"arabic": "arabic", "english": "everyday", "mixed": "mixed"}[language], "source_language")
            ar = bool(re.search(r"[\u0621-\u064a]", text))
            en = bool(re.search(r"[A-Za-z]", text))
            check((ar and not en) if language == "arabic" else ((en and not ar) if language == "english" else (ar and en)), "script_language")
            check(1 <= len(events) <= 4 and row["event_count"] == len(events), "event_count")
            check(labels == sorted({e["category"] for e in events}) and set(labels) <= LABELS, "category_set")
            check(len(labels) == len(events), "distinct_event_categories")
            check(row["origin"] == "synthetic" and row["annotation_method"] == "catalog_and_rendered_spans", "provenance")
            check(set(row["reference_ids"]) <= refs and len(row["reference_ids"]) >= 2, "reference_integrity")
            check(row["review_status"] == "automatically_validated_not_individually_human_reviewed", "review_status")
            check(row["style"] in ("narrative", "casual", "hasty_note"), "style_value")
            if len(events) == 1:
                single_count += 1
                check(row["target_category"] == labels[0] and row["task"] == "single_category", "single_target")
                expected_single[row["record_id"]] = signature(row, TRAIN_FIELDS)
                singles[f"{language}:{split}:{labels[0]}"] += 1
            else:
                multi_count += 1
                check(row["target_category"] is None and row["task"] == "multi_category_extraction", "multi_target_not_other")
            previous_end = -1
            for event in events:
                concept = concepts.get(event["concept_id"])
                check(concept is not None and concept["category"] == event["category"] and
                      concept["subcategory"] == event["subcategory"] and concept["split"] == split, "catalog_label_and_split")
                check(0 <= event["start"] < event["end"] <= len(text) and
                      text[event["start"]:event["end"]] == event["text"] and event["start"] > previous_end, "event_offsets")
                check(len(event["text"].split()) > 5 and bool(event["canonical_text"]), "event_detail")
                previous_end = event["end"]
                memberships[f"{language}:{split}:{event['category']}"] += 1
            check(len(row["frame_ids"]) == len(events), "frame_count")
            for frame in row["frame_ids"]:
                check(frame.startswith(language + ":" + split + ":"), "frame_partition")
            context_index = int(row["context_id"].split(":")[1])
            check(PARTS.index(split) * 12 <= context_index < (PARTS.index(split) + 1) * 12, "context_partition")
            for group_type, ids in (
                ("family", [row["family"]]), ("normalized_family", [clean_text(row["family"])]),
                ("parallel_id", [row["parallel_id"]]), ("concept", [e["concept_id"] for e in events]),
                ("frame", row["frame_ids"]), ("context", [row["context_id"]]),
            ):
                groups = group_splits[group_type]
                for group in ids:
                    if group in groups:
                        check(groups[group] == split, "cross_split_" + group_type)
                    else:
                        groups[group] = split
            key = hashlib.sha256(clean_text(text).encode("utf-8")).digest()[:16]
            check(key not in normalized, "duplicate_normalized_description")
            normalized.add(key)
            check(row["record_id"] == "scv1-" + hashlib.sha256((language + "|" + clean_text(text)).encode("utf-8")).hexdigest()[:24], "record_id_hash")
            check(row["record_id"] not in expected_csv, "duplicate_record_id")
            expected_csv[row["record_id"]] = signature(row, FLAT_FIELDS)
            master_language_ids[language].add(row["record_id"])
            parallel_key = (split, tuple(e["concept_id"] for e in events))
            if row["parallel_id"] not in parallel_seen:
                parallel_seen[row["parallel_id"]] = [parallel_key, set()]
            parallel = parallel_seen[row["parallel_id"]]
            check(parallel[0] == parallel_key and language not in parallel[1], "parallel_alignment")
            parallel[1].add(language)
            counts[f"{language}:{split}:{len(events)}"] += 1
            word_hist[language][len(text.split())] += 1
            styles[f"{language}:{row['style']}"] += 1
            for tag in row["noise_tags"]:
                noise[f"{language}:{tag}"] += 1
            for pattern in row["mix_patterns"]:
                patterns[pattern] += 1
            if len(events) == 1:
                sample_key = language, split
                sample_seen[sample_key] += 1
                limit = 1200 if split == "train" else 300
                if len(samples[sample_key]) < limit:
                    samples[sample_key].append(text)
                else:
                    chosen = rng.randrange(sample_seen[sample_key])
                    if chosen < limit:
                        samples[sample_key][chosen] = text
    check(total == manifest["total_generated"] == manifest["per_language"] * 3, "total_records")
    check(dict(counts) == manifest["counts"], "manifest_counts")
    for lang in LANGS:
        check(len(master_language_ids[lang]) == manifest["per_language"], "exact_language_count")
        for split, pct in zip(PARTS, (80, 10, 10)):
            for cardinality, weight in ((1, 80), (2, 12), (3, 6), (4, 2)):
                check(counts[f"{lang}:{split}:{cardinality}"] == manifest["per_language"] * pct * weight // 10000, "cardinality_split_quota")
            category_counts = [singles[f"{lang}:{split}:{c}"] for c in sorted(LABELS)]
            check(max(category_counts) - min(category_counts) <= 1, "single_category_balance")
    check(all(len(p[1]) == 3 for p in parallel_seen.values()), "parallel_three_languages")

    csv_counts = {}
    for language in LANGS:
        seen_ids = set()
        with (folder / (language + ".csv")).open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            check(reader.fieldnames == FLAT_FIELDS, "csv_header")
            for row in reader:
                rid = row["record_id"]
                check(rid in master_language_ids[language] and rid not in seen_ids, "csv_record_coverage")
                check(expected_csv.get(rid) == signature(row, FLAT_FIELDS), "csv_master_content")
                seen_ids.add(rid)
        check(seen_ids == master_language_ids[language], "csv_complete")
        csv_counts[language] = len(seen_ids)
    for name in ("single_category.csv", "training_unified.csv"):
        seen_ids = set()
        legacy_rows = 0
        legacy_fingerprint = hashlib.sha256()
        with (folder / name).open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            check(reader.fieldnames == TRAIN_FIELDS, "training_header")
            for row in reader:
                rid = row["record_id"]
                if rid.startswith("legacy-"):
                    legacy_rows += 1
                    # Legacy row identity and content, checked against the original below.
                    legacy_fingerprint.update(signature(row, TRAIN_FIELDS))
                    key = hashlib.sha256(clean_text(row["description"]).encode("utf-8")).digest()[:16]
                    check(key not in normalized, "legacy_generated_overlap")
                else:
                    check(rid in expected_single and rid not in seen_ids, "single_export_coverage")
                    check(expected_single.get(rid) == signature(row, TRAIN_FIELDS), "single_export_content")
                    seen_ids.add(rid)
        check(seen_ids == set(expected_single), "single_export_complete")
        check(legacy_rows == (manifest["legacy_rows_in_training_export"] if name == "training_unified.csv" else 0), "legacy_row_count")
        if name == "training_unified.csv":
            original = ROOT / "data/unified_expenses.csv"
            expected_fingerprint = hashlib.sha256()
            if original.is_file() and sha256_file(original) == manifest["lineage"]["legacy_dataset_sha256"]:
                with original.open(encoding="utf-8-sig", newline="") as handle:
                    for index, row in enumerate(csv.DictReader(handle)):
                        row["record_id"] = row.get("record_id", f"legacy-{index}")
                        expected_fingerprint.update(signature(row, TRAIN_FIELDS))
                check(expected_fingerprint.digest() == legacy_fingerprint.digest(), "legacy_content_preserved")
        csv_counts[name] = len(seen_ids) + legacy_rows

    # Schema-check every preview row as well as the stratified master sample.
    preview_count = 0
    with (folder / "preview.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            preview_count += 1
            check(schema_validator.is_valid(row), "preview_schema")
            check(expected_csv.get(row["record_id"]) == signature(row, FLAT_FIELDS), "preview_content")

    def quantiles(hist):
        n = sum(hist.values())
        result = {"min": min(hist), "max": max(hist), "mean": round(sum(k * v for k, v in hist.items()) / n, 2)}
        for key, q in (("p10", .1), ("median", .5), ("p90", .9)):
            cumulative = 0
            for words, number in sorted(hist.items()):
                cumulative += number
                if cumulative >= n * q:
                    result[key] = words
                    break
        return result

    similarities = {}
    if similarity:
        import numpy as np
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import linear_kernel
        for language in LANGS:
            train = samples[language, "train"]
            vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=30000,
                                         dtype=np.float32, preprocessor=clean_text)
            train_x = vectorizer.fit_transform(train)
            for split in ("validation", "test"):
                holdout = samples[language, split]
                nearest = linear_kernel(vectorizer.transform(holdout), train_x).max(axis=1)
                similarities[f"{language}:{split}"] = {
                    "train_sample": len(train), "heldout_sample": len(holdout),
                    "mean_nearest_cosine": round(float(nearest.mean()), 4),
                    "p95_nearest_cosine": round(float(np.quantile(nearest, .95)), 4),
                    "max_nearest_cosine": round(float(nearest.max()), 4),
                    "fraction_at_least_0_85": round(float((nearest >= .85).mean()), 4),
                }
    return {
        "passed": not issue_count, "generated_records": total,
        "single_category_records": single_count, "multi_category_records": multi_count,
        "records_by_language": {l: len(master_language_ids[l]) for l in LANGS},
        "counts_by_language_split_event_count": dict(sorted(counts.items())),
        "single_category_label_counts": dict(sorted(singles.items())),
        "event_category_memberships": dict(sorted(memberships.items())),
        "word_counts": {l: quantiles(word_hist[l]) for l in LANGS},
        "noise_tags": dict(sorted(noise.items())), "styles": dict(sorted(styles.items())),
        "mix_patterns": dict(sorted(patterns.items())),
        "group_counts": {k: len(v) for k, v in group_splits.items()},
        "unique_normalized_descriptions": len(normalized),
        "csv_verified_counts": csv_counts, "schema_validated_preview_records": preview_count,
        "sampled_cross_split_character_similarity": similarities,
        "issues": dict(issue_count), "first_errors": errors,
        "limitations": [
            "Automated checks validate structure and catalog consistency, not individual human judgments.",
            "All 300k-scale release descriptions are procedural synthetic augmentations of 168 meanings.",
            "Cross-split similarity is sampled and does not prove exhaustive semantic independence.",
            "No real-world model accuracy or multi-category extraction performance has been measured.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/scaled/v1")
    parser.add_argument("--similarity", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = audit(args.dataset.resolve(), similarity=args.similarity)
    output = args.report or args.dataset / "quality_report.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("passed", "generated_records", "single_category_records",
                                           "multi_category_records", "word_counts", "issues")}, indent=2))
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
