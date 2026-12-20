# Violet Lebanon v2 • 18 December 2026

Three UTF-8 CSVs with a BOM, one million new synthetic descriptions each. The language files are independent samples. Do not align them by row number. No model weights changed.

| Per language | Single purchase | Multiple purchases | Total |
|---|---:|---:|---:|
| Train | 640,000 | 160,000 | 800,000 |
| Validation | 80,000 | 20,000 | 100,000 |
| Test | 80,000 | 20,000 | 100,000 |

## Using the data

For the current single-label models, filter to event_count = 1 and split = train. Use description alone as input and target_category as the target. Shuffle within training since the files cycle through labels and are ordered by split. For extraction, parse events as JSON. Each ordered entry holds a concept ID, start and exclusive end in Python Unicode characters. The prefix before the colon identifies the lowercase category. The span covers the whole purchase clause. Connectors sit between spans. Categories is a sorted JSON list. Multiple purchases use different labels and have a blank target_category. Never replace the blank with Other. Family groups identical concept sets within this release.

Use the following from the project root to stream single-label training pairs.

~~~python
import csv
from pathlib import Path

def training_pairs():
    for language in ("english", "arabic", "mixed"):
        path = Path("data/scaled/lebanon_v2") / (language + ".csv")
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row["split"] == "train" and row["event_count"] == "1":
                    yield row["description"], row["target_category"]
~~~

## What the checks mean

The original 168 concepts keep their v1 splits. The new vocabulary in data/v2_terms.txt extends existing meanings and adds 21 concepts. Each pair of lines gives the category, key and English alternatives followed by Arabic alternatives. Some alternatives are related purchases within a category. There are 1,365 distinct normalized item phrases across both scripts. The generator combines them with recurring phrasing, payment methods, times, fillers and locations. Style records the generation branch. Noise marks actual spelling changes. Arabizi is limited to short romanized phrases embedded in mixed notes. Spoken means simulated text. Amounts are illustrative and independent of prices.

The overlap index uses the project's clean_text and 128-bit digest, removing case, punctuation, and digits. It covers the legacy unified file and the original 300,000 scenarios regenerated and checked against the v1 manifest. The audit checks script combinations, hashes, normalized uniqueness, label balance, concept assignments and span bounds. See each language's audit JSON. Different script combinations separate the three files. These checks cannot detect all near duplicates, awkward grammar, implausible combinations, or label ambiguity. Shared frames and related concepts can make evaluation optimistic. This is a synthetic augmentation set with no verified real notes or audio. It includes international transport and utilities as well as Lebanese examples. It has no claim to represent local frequencies.

## Reproduction

Run under Python 3.13 from the repository root using an unused output directory. The builder reads the legacy CSV from disk or Git HEAD and checks the original digest. The local prior.txt index is needed for the audit. The CSVs and index are ignored by Git.

~~~powershell
python -m experiments.build_lebanon --output tmp/lb2-rebuild
python -m experiments.audit_lebanon --output tmp/lb2-rebuild
~~~

## Lebanon pilot and expansion

1. Start with the existing data/benchmark protocol for 60 consented single purchases. Use this pilot to fix collection issues. Build a separate locked test with new contributors. Aim initially for 100 independently reviewed cases per label and language where feasible, plus a natural-frequency sample for overall performance. Record shortages. Keep authors, households, speakers and the same purchase across all modalities in one split. Exclude identifiers. Obtain separate permission for recording, training and evaluation, restrict access and define deletion dates.
2. Ask people to describe their last purchase without showing templates. Recruit across regions, ages, phones and levels of code-switching. Include short fragments, Latin-only Arabizi, French switches, corrections, negations, unfamiliar merchants, repeated categories and unclear transfers. Have two Lebanese reviewers label independently and resolve disagreements. Keep multi-event data separate from the single-note benchmark.
3. Compare the current TF-IDF model with a compact pretrained multilingual encoder. Try 10k, 100k and all available synthetic training rows per language with the same human training pool. Select on real development data. Report macro-F1, per-label recall, confusion matrices, abstention rate, latency and memory by language. Check confidence intervals by resampling contributors. Keep the locked test out of tuning. Promote only after comparing with the baseline on real notes.
4. For speech capture the audio, verbatim human transcript, raw recognizer transcript, engine version and correct purchase spans. Measure word and character error rates, amount and currency accuracy, and category F1 on both transcripts. Track the gap by dialect, device and background noise. Use training-only errors to create targeted examples. Preserve digits in a separate input path because the existing cleaner drops them.
5. Review low-confidence predictions and voluntary corrections in a separate consented pool. Expand one market at a time with local reviewers, currency and merchant vocabulary, an independent local benchmark and regression checks on the Lebanese set.
