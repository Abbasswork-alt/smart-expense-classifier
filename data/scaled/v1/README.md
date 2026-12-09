# Expense scenario dataset v1.0.0

Created 1 December 2026. 300,000 synthetic descriptions: 100,000 Arabic,
100,000 English, and 100,000 Arabic–English mixed. All descriptions exceed five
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
