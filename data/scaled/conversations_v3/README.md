# Violet conversational expenses v3

This release adds 600,000 synthetic text notes to the earlier collections. It contains 980,941 annotated purchases, including repeated categories, with between zero and six purchases per note. English, Arabic and mixed Arabic–English each have 160,000 training notes, 20,000 validation notes and 20,000 test notes. No model was trained. There is no audio, customer data or independently verified human benchmark in this release.

Read preview.jsonl for examples. Each language file is UTF-8 JSON Lines, one object per line. Use a streaming reader. File order follows the split and is shuffled within each split. The language files are independent samples.

| Primary scenario | English | Arabic | Mixed | Total |
|---|---:|---:|---:|---:|
| Long background story | 45,000 | 45,000 | 30,000 | 120,000 |
| Negated or excluded purchase plus actual spend | 30,000 | 30,000 | 15,000 | 75,000 |
| Amount correction | 30,000 | 30,000 | 15,000 | 75,000 |
| Multiple purchases sharing a verb | 35,000 | 35,000 | 20,000 | 90,000 |
| Repeated category | 20,000 | 20,000 | 20,000 | 60,000 |
| Multiple code-switched purchases | 0 | 0 | 75,000 | 75,000 |
| Simulated recognition error | 15,000 | 15,000 | 15,000 | 45,000 |
| Personal share of a total | 12,500 | 12,500 | 5,000 | 30,000 |
| No personal expense | 12,500 | 12,500 | 5,000 | 30,000 |

Every mixed note uses both scripts. The dedicated code-switching subset contains multi-event notes. Across all groups, 186,246 notes contain at least 30 whitespace-separated words. The longest notes are 46 words for Arabic, 60 for mixed and 60 for English.

## Annotations and use

- description is the input. record_id is derived from its normalized digest. Never feed IDs, split, scenario, labels or clean transcripts into a classifier as extra features.
- expenses is ordered by mention. A zero-length array means no completed purchase by the speaker. For a personal share, the amount belongs to the speaker. For a correction, use the revised amount. Preserve separate purchases in the same category.
- item and amount_text are exact surface strings. item_span and amount_span use zero-based Unicode code point offsets with the end excluded. start and end mark the event clause, which may exclude an introductory phrase or a shared verb. Convert indices before using JavaScript UTF-16 slicing.
- currency is USD, LBP or null for 30,079 amounts without an explicit currency. No conversion is implied. Prices are illustrative. The seven existing labels apply per purchase.
- ignored_mentions marks an excluded item, another payer, a superseded amount or a group total. It does not exhaustively tag background words. Simulated recognition errors additionally have a clean_transcript and canonical_item. The substitutions are authored guesses about recognition errors.
- Train only on the train split. For classification, a surface item can be paired with its event label. For extraction, use the entire original note with its ordered annotations and preserve digits and negation. Passing this JSONL directly to a single-label CSV trainer will not work.

~~~python
import json
from pathlib import Path

path = Path("data/scaled/conversations_v3/mixed.jsonl")
with path.open(encoding="utf8") as notes:
    for line in notes:
        note = json.loads(line)
        if note["split"] != "train":
            continue
        for purchase in note["expenses"]:
            a, b = purchase["item_span"]
            assert note["description"][a:b] == purchase["item"]
~~~

## Validation and limitations

The generator uses 92 purchase concepts with everyday alternatives in data/conversation_items.txt and keeps the concept split assignments from Lebanon v2, including excluded items. The independent file audit checks hashes, annotation spans, quotas, labels, scripts and normalized uniqueness across this release and the previous unified, v1 and v2 indexes. Normalization drops case, punctuation and numbers. See audit.json and manifest.json. Concept-level separation still allows related meanings and shared templates. Some combinations sound unnatural. The expense and price frequencies are synthetic.

The updated Multiple Unified mode uses local rules for English and Arabic conjunctions, shared verbs, negation, prices, shares and corrections. The original note stays visible. The model receives the extracted phrase, sometimes expanded with a short synonym. The response includes the original clause, model_text, start, end, amount, currency, amount_span, resolution and the classifier's review status. An empty result includes a message. Missing currencies and unresolved competing amounts trigger review. A confidence score applies only to the predicted category. Boundaries and monetary values can still be wrong. Check ambiguous pronouns, mixed payments, other currencies, missing units, future intentions and lists with no punctuation. The text limit remains 1,000 characters.

The frozen previous splitter and revised rules were evaluated on existing synthetic validation splits only. The benchmark counts a v2 note as exact only when all returned strings equal the original ordered gold clauses. Each row below covers 20,000 multi-purchase notes.

| v2 language | Previous exact | Revised exact | Revised count correct |
|---|---:|---:|---:|
| English | 4,109 | 18,651 | 18,710 |
| Arabic | 6,451 | 18,786 | 18,887 |
| Mixed | 5,247 | 18,651 | 18,736 |
| All | 15,807 | 56,088 | 56,333 |

All 240,000 single-purchase v2 validation notes stayed intact. On the new v3 validation set, all 60,000 rows matched the number of events, contained the correct ordered item spans and matched each effective amount, currency and amount span. This is a template regression check. The rules were developed using these patterns and validation errors. The check allows context around items and does not require exact clause boundaries or correct interpretation of every word. It cannot estimate performance on human notes or speech.

The unchanged Unified model got 64,039 of 98,217 individual v3 validation labels correct (65.20%). Only 31,746 of 60,000 notes (52.91%) passed the full item alignment, amount and category checks, including zero-event rows. See reports/conversation_validation.json for each scenario. Treat the remaining errors as a priority for future model development. Leave both synthetic test splits for a frozen release. Collect a separate consented, speaker-disjoint Lebanese benchmark with paired human and recognizer transcripts before claiming real-world accuracy.

## Reproduction

From the repository root, use Python 3.13 and the local v2 CSVs, manifest and prior.txt. The builder refuses to overwrite a release. The evaluator uses the installed language files in data/scaled, the existing unified checkpoint and its review policy. The .jsonl language files and ZIP are local artifacts ignored by Git.

~~~powershell
.venv/Scripts/python.exe -m experiments.build_conversations --output tmp/conversations-rebuild
.venv/Scripts/python.exe -m experiments.audit_conversations --output tmp/conversations-rebuild
.venv/Scripts/python.exe -m experiments.evaluate_conversations
.venv/Scripts/python.exe -m unittest tests.test_conversation
.venv/Scripts/python.exe -m uvicorn app.violet_v3:app --host 127.0.0.1 --port 8543
~~~
