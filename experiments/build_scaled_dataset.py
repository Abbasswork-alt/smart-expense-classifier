"""Build a versioned expense dataset without replacing existing data or models."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import random
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.scenario_generation import (CATEGORIES, LANGUAGES, SEED, VERSION, build_plans,
                                     digest, load_catalog, render)
from src.text_processing import clean_text

CSV_COLUMNS = ["record_id", "description", "target_category", "categories", "source", "split",
               "family", "parallel_id", "language", "event_count", "word_count", "origin",
               "annotation_method", "style", "noise_tags", "reference_ids"]
TRAIN_COLUMNS = ["description", "target_category", "source", "split", "family", "record_id"]


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def file_hash(path):
    checksum = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def dataset_card(per_language):
    return f"""# Expense scenario dataset v{VERSION}

Created 1 December 2026. {per_language * 3:,} synthetic descriptions: {per_language:,} Arabic,
{per_language:,} English, and {per_language:,} Arabic–English mixed. All descriptions exceed five
whitespace-separated words. The default release contains 240,000 single-category records and
60,000 records with two to four distinct categories. No saved model was retrained by this build.

## Choose a file

* `expenses.jsonl`: canonical annotated records; one JSON object per line.
* `arabic.csv`, `english.csv`, `mixed.csv`: convenient language exports, each with all records in
  that language. `categories` is a JSON array. Multi-category `target_category` is deliberately
  empty; its labels are in `categories`. Do not fill that field with Other.
* `single_category.csv`: only examples suitable for the current one-label classifiers.
* `training_unified.csv`: single-category synthetic rows plus the unchanged legacy unified
  dataset. Its legacy rows are additional to the requested 300,000 and may have shorter text.
* `preview.jsonl`: deterministic samples covering every language, split, category, and number
  of categories, for inspection without opening the full dataset.
* `quality_report.json`: independent structural audit and sampled similarity measurements.
* `manifest.json`: split assignments, counts, hashes, generator seed, and release lineage.
* `sources.json`: verified research references and their actual use.

## Labels and extraction

The project's seven labels remain Bills, Entertainment, Food, Health, Other, Shopping,
and Transport. A record's `categories` contains the distinct categories actually purchased.
Each event contains `category`, `subcategory`, `concept_id`, `text`, `canonical_text`, `start`,
and `end`. Offsets are zero-based Unicode code points, end-exclusive: the Python expression
`description[start:end]` exactly equals `text`. JavaScript UTF-16 offsets must be converted
when supplementary Unicode characters are introduced in a later release.

For instance, a plate bought in a supermarket is Shopping; food bought there is Food.
A taxi to a clinic is Transport; the consultation is Health. The catalog also distinguishes
home heating fuel (Bills) from vehicle fuel (Transport), bottled drinking water (Food) from
piped water service (Bills), and a router device (Shopping) from internet service (Bills).
Ordinary nonmedical toiletries are Shopping; haircuts and laundry services are Other.
Tuition, rent, insurance, legal services, unspecified transfers and unexplained payments are
Other under this project's taxonomy. An unknown purpose is not guessed from a payment method.

## Generation and language coverage

This is procedural augmentation from 168 curated purchase meanings, three synonyms per
meaning per language, split-specific narrative frames, contexts and payment notes. Locations
and reasons describe the purchase. Mixed records vary between Arabic and English matrix
clauses, item insertions, and clause switches. Arabic is primarily informal Levantine; the
release does not claim balanced coverage of Egyptian, Gulf, Maghrebi, or formal Arabic.
Casual spelling, missing punctuation, lowercase notes and a controlled typo process are
included. `canonical_text` preserves the event before spelling and punctuation changes.
All annotations come from the catalog and exact renderer offsets; rows have not each been
reviewed by a human. Record counts do not imply 300,000 independent real-life situations.
The same purchase meaning deliberately appears in many surface forms.

## Sources and validity

Every generated row has `origin=synthetic`. UN COICOP and BLS expenditure documentation
inform broad spending coverage. ArzEn and Arabizi studies inform the choice to include
mixed utterances and informal writing. These are references, not evidence that fictional
events happened or that their labels were externally verified. `reference_ids` resolve to
`sources.json`; they are methodological references, not original-post identifiers.
No social-media posts, personal identities, survey responses, or licensed corpus texts
have been copied into the generated dataset. No natural social-media distribution or
model-accuracy improvement has been measured.

## Partitions and evaluation

Each language has an 80/10/10 train/validation/test split. The same purchase concept,
its translations and synonyms, context family, and narrative frame stay in one partition.
The concept and frame assignments are recorded in the catalog snapshot and report.
Multi-category records draw all their events from the same partition. `parallel_id` groups
three records built from the same latent purchase plan; `family` groups the same set of
purchase meanings. Counts within each single-category partition are approximately balanced
across seven categories. Word-level or character similarity can still cross partitions
because the examples share language and a generator. The audit measures that on a fixed
sample; it is not an exhaustive semantic deduplication guarantee.

Use synthetic validation for development diagnostics. For a credible deployment claim,
collect and independently annotate an authentic held-out set of expense notes for each
language and the multi-event task. Keep it separate from prompt, catalog, and model tuning.
Evaluate per-language macro-F1 for single labels, category-set exact match and micro/macro-F1
for multi-label classification, and event-span/category F1 for extraction. Detailed synthetic
notes do not remove the need to test short real-world inputs.

## Training and later updates

The current apps return one category. Multi-category examples require an extraction model
or multi-label architecture and a changed prediction interface. Training the current model
on the single-category export does not add this ability.

Run these commands from the repository root with the project virtual environment:

```powershell
.venv/Scripts/python.exe -X utf8 experiments/validate_scaled_dataset.py --dataset data/scaled/v1 --similarity
.venv/Scripts/python.exe -X utf8 experiments/train_unified.py --dataset data/scaled/v1/training_unified.csv --output-model models/unified_scaled_v1.joblib --output-metrics reports/unified_scaled_v1_metrics.json --max-word-features 100000 --max-char-features 150000
```

Training writes a separate candidate model and report. Inspect its performance on independent
real notes before selecting it for the apps. Training is not part of data generation.

Edit `data/scenario_catalog.tsv` to add purchase meanings and synonyms. Rebuild into a new
output directory with `experiments/build_scaled_dataset.py --output data/scaled/v2`.
An existing release directory is never overwritten. This generator assigns a fresh catalog
by deterministic ranking; adding concepts can change ranks. When extending v1 with real
data, reuse `catalog_snapshot.json` assignments, frozen held-out IDs and family links instead
of rerandomizing the old data. Changing meanings or split policy warrants a new release.
The seed reproduces the current catalog with the pinned generator; it is not permission
to mix held-out rows into training.

For real imports, record source URL/ID, access date, permission or license, author/thread
group and review status. De-identify the text, use two reviewers and adjudicate differences.
Assign author/thread groups before splitting. Do not replace missing provenance with a
research-paper URL. See `sources.json` for the import field checklist.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data/scaled/v1")
    parser.add_argument("--per-language", type=int, default=100000)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    target = args.output.resolve()
    if target.exists():
        raise SystemExit(f"Release already exists; choose a new --output directory: {target}")
    stage = target.parent / (".building-" + target.name)
    stage.mkdir(parents=True, exist_ok=False)
    concepts = load_catalog(ROOT / "data/scenario_catalog.tsv")
    plans = build_plans(concepts, args.per_language, args.seed)
    legacy = ROOT / "data/unified_expenses.csv"
    legacy_keys = set()
    legacy_count = 0
    with legacy.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            legacy_keys.add(digest(clean_text(row["description"]), 32))
            legacy_count += 1
    seen = set(legacy_keys)
    counters = Counter()
    rejected = 0
    preview = []
    preview_groups = Counter()
    write_json(stage / "catalog_snapshot.json", concepts)
    shutil.copyfile(ROOT / "data/scenario_sources.json", stage / "sources.json")
    # Keep generated assets and their schemas in one immutable release directory.
    with (stage / "expenses.jsonl").open("w", encoding="utf-8", newline="\n") as master, \
         (stage / "single_category.csv").open("w", encoding="utf-8-sig", newline="") as single_handle, \
         (stage / "training_unified.csv").open("w", encoding="utf-8-sig", newline="") as train_handle:
        single_writer = csv.DictWriter(single_handle, fieldnames=TRAIN_COLUMNS)
        train_writer = csv.DictWriter(train_handle, fieldnames=TRAIN_COLUMNS)
        single_writer.writeheader()
        train_writer.writeheader()
        with legacy.open(encoding="utf-8-sig", newline="") as handle:
            for i, row in enumerate(csv.DictReader(handle)):
                train_writer.writerow({k: row.get(k, "legacy-" + str(i) if k == "record_id" else "")
                                       for k in TRAIN_COLUMNS})
        for language in LANGUAGES:
            rng = random.Random(args.seed + int(digest(language, 8), 16))
            with (stage / f"{language}.csv").open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
                writer.writeheader()
                for index, plan in enumerate(plans):
                    for attempt in range(250):
                        row = render(plan, language, rng)
                        key = digest(clean_text(row["description"]), 32)
                        if key not in seen:
                            seen.add(key)
                            break
                        rejected += 1
                    else:
                        raise RuntimeError(f"Insufficient unique renderings for {plan['family']}")
                    master.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
                    flat = {k: row[k] for k in CSV_COLUMNS}
                    for column in ("categories", "noise_tags", "reference_ids"):
                        flat[column] = json.dumps(flat[column], ensure_ascii=False, separators=(",", ":"))
                    writer.writerow(flat)
                    if row["event_count"] == 1:
                        training_row = {k: row[k] for k in TRAIN_COLUMNS}
                        single_writer.writerow(training_row)
                        train_writer.writerow(training_row)
                    group = (language, row["split"], row["event_count"], tuple(row["categories"]) if row["event_count"] == 1 else ())
                    if preview_groups[group] < 2:
                        preview.append(row)
                        preview_groups[group] += 1
                    counters[f"{language}:{row['split']}:{row['event_count']}"] += 1
                    if (index + 1) % 20000 == 0:
                        print(f"{language}: {index + 1:,}/{len(plans):,}", flush=True)
    with (stage / "preview.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for row in preview:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    (stage / "README.md").write_text(dataset_card(args.per_language), encoding="utf-8")
    shutil.copyfile(ROOT / "data/scenario_schema.json", stage / "schema.json")
    manifest = {
        "release": VERSION, "created_date": "2026-12-01", "seed": args.seed,
        "per_language": args.per_language, "total_generated": len(plans) * 3,
        "origin": "synthetic", "catalog_concepts": len(concepts),
        "legacy_rows_in_training_export": legacy_count,
        "legacy_overlap_rejected": True, "duplicate_renderings_rejected": rejected,
        "counts": dict(sorted(counters.items())),
        "lineage": {
            "legacy_dataset_sha256": file_hash(legacy),
            "catalog_sha256": file_hash(ROOT / "data/scenario_catalog.tsv"),
            "generator_sha256": file_hash(ROOT / "src/scenario_generation.py"),
            "builder_sha256": file_hash(Path(__file__)),
            "validator_sha256": file_hash(ROOT / "experiments/validate_scaled_dataset.py"),
            "source_registry_sha256": file_hash(ROOT / "data/scenario_sources.json"),
        },
        "files": {p.name: {"sha256": file_hash(p), "bytes": p.stat().st_size}
                  for p in sorted(stage.iterdir()) if p.is_file()},
    }
    write_json(stage / "manifest.json", manifest)
    from experiments.validate_scaled_dataset import audit
    report = audit(stage, similarity=True)
    write_json(stage / "quality_report.json", report)
    if not report["passed"]:
        raise RuntimeError(f"Audit failed; inspect {stage / 'quality_report.json'}")
    stage.rename(target)
    print(json.dumps({"output": str(target), "generated": report["generated_records"],
                      "single_category": report["single_category_records"],
                      "multi_category": report["multi_category_records"],
                      "audit_passed": report["passed"]}, indent=2))


if __name__ == "__main__":
    main()
