# Independent expense benchmark

**Current count: zero verified authentic notes.** The original everyday, Arabic and mixed CSVs and the bilingual training supplement already contributed to the unified/comparison development splits. Arabic source records include English adaptations, authored variants, and terminology references. The bank data originates in transactions-synthetic.csv. The 300,000 generated scenarios have explicit synthetic provenance and their source register reports zero ingested social posts or survey responses. The checkout contains no verified independent, consented Lebanese expense diary. None of these sources can establish an authentic benchmark score.

Please supply an initial **60 original single-expense notes** from real purchases, ideally **25 in Lebanese Arabic, 25 naturally mixing Arabic and English, and 10 in English**, across at least five consenting contributors. These are collection targets. Keep the contributor's original spelling, abbreviations and code-switching. Cover all seven categories across the set and include short notes, ordinary payments, and ambiguous merchants. Include each actual event once. Collect prospectively from people whose notes did not contribute to model development. Exclude copied examples, translations of training examples, invented stories and multiple purchases. Do not send receipts, account numbers, transaction IDs, contact details or names. Keep any identifiable consent records outside this project.

Use import_template.csv. The contributor can supply just the redacted original note, language, non-identifying provenance and permission for held-out evaluation. The curator can complete the other fields. Use an opaque note ID, anonymous author and event group, broad source reference (such as a consented diary batch) and permission reference. Redact names, handles, exact addresses, unique workplace/location details and identifying metadata before saving the import. Mark redaction_checked=yes after manual inspection. The scanner also rejects common electronic addresses and long numbers.

Two reviewers independently apply the project's labeling_rules.md **without viewing predictions**. Enter distinct anonymous reviewer IDs and both original labels. Select the category of the purchased good/service. Airport meals are Food, fares are Transport, dishes for home use are Shopping. Home utilities are Bills, treatment is Health, film admission is Entertainment, an unexplained payment is Other. Resolve disagreement together before setting expected_category and keep the adjudication reasoning in the restricted source log. Exclude unresolved or multi-purchase records. Use lebanese_arabic, mixed or english for language. Supply an English gloss for Arabic/mixed notes and an Arabic gloss for English notes in overlap_search_translation. The gloss is only a search query.

Run from the repository root:

```powershell
.venv/Scripts/python.exe -X utf8 -m experiments.authentic_benchmark private-notes.csv
.venv/Scripts/python.exe -X utf8 -m experiments.authentic_benchmark private-notes.csv --evaluate-reviewed-sha256 <digest-from-screening>
```

Before the second command, review the retrieved candidates for both original notes and translations. Search against the catalog and original data manually for alternate dialect, synonyms or a known author/thread/event. The index includes development/held-out legacy descriptions, both sides of the training supplement and all 300k scenarios, plus earlier submitted notes. Normalized exact matches are excluded. The top 12 lexical matches per query help a bilingual reviewer spot paraphrases but cannot rule them out. Exclude suspected overlap and repeat screening on the edited file. The digest confirms the exact reviewed import. Keep benchmark IDs and author/event groups out of training, calibration, example prompts and subsequent tuning. Evaluate once after freezing. Store inputs and outputs privately, including evaluation rows that quote descriptions.

Evaluation scores the standalone Unified and the three deployed comparison models; the authentic cohort has its own matrices, per-category metrics, errors and frozen standalone review results under reports/expense_audit/authentic. The default development analysis never reads benchmark notes.

Pass `--output <private-report-root>` to both commands to keep screening and
evaluation under another directory. Repeat the implementation smoke check with
`.venv/Scripts/python.exe -X utf8 -m experiments.verify_authentic_benchmark`.
It uses explicitly synthetic notes, exercises import, reviewed-digest evaluation
and duplicate rejection, then removes the temporary input and evaluation reports.
Only workflow pass/fail evidence is saved to
`reports/expense_audit/benchmark_workflow_check.json`; this does not measure
authentic accuracy.


## Lebanese conversation benchmark

Use this separate workflow for whole conversations. Recruit Lebanese contributors prospectively with explicit permission for private evaluation. Keep consent evidence outside Git. Redact before intake and preserve natural spelling. Include Lebanese Arabic, Arabizi, English and natural code-switching (mixed), all seven categories, single and multiple purchases, corrections, and conversations with no purchases. Assign entire contributors to validation or test before tuning. Keep each event in one conversation only. Have two independent bilingual reviewers mark spans and fields blind to predictions, adjudicate discrepancies and retain both annotations privately. Manually check training and development overlap including paraphrases and translations. The script checks attestations and duplicates within this file. It cannot verify consent, authenticity or external overlap.

Create data/benchmark/private/reviewed.jsonl with one UTF-8 object per line. This invented schema example deliberately fails intake. Replace all placeholders and attest only after review.

```json
{"record_id":"example","origin":"synthetic","author_group":"anon1","event_group":"event1","source_ref":"batch","permission_ref":"ref","consented":false,"redaction_checked":false,"reviewer_a":"r1","reviewer_b":"r2","adjudicated":false,"overlap_checked":false,"split":"validation","language":"english","scenario":"single","description":"coffee $3","expenses":[{"start":0,"end":9,"item_span":[0,6],"category":"Food","amount":3,"currency":"USD"}]}
```

Use authentic for verified origin. Both validation and test must include lebanese_arabic, arabizi, english and mixed. Use zero-based Unicode character offsets with exclusive ends, ordered non-overlapping purchase spans, and the smallest item phrase inside each. Use numbers for amounts, USD or LBP for currency and null for unstated fields. Use [] for no purchases.

```powershell
.venv/Scripts/python.exe -m experiments.lebanese_eval freeze
.venv/Scripts/python.exe -m experiments.lebanese_eval validation
# Only after model and evaluation choices are final
.venv/Scripts/python.exe -m experiments.lebanese_eval test
```

Archive the printed digest separately. The lock detects changes to either split. Restrict test access to the evaluator. Archive each private JSON report and JSONL error log with the model version before rerunning. Each issue lists its type and zero-based gold and predicted indices. Inspect merges and splits manually before changing the model. Each predicted segment can cover one gold item. Exact match requires every item covered, no extra predictions and matching amounts, currencies and categories. Field errors can co-occur. Unified predicts independently on the annotated purchase text for macro-F1 over gold-supported categories. Category slices include whole conversations containing that gold category and can overlap. Use the corresponding per-class F1 for that category alone.

Run the synthetic command in place of freeze for a separate validation-only diagnostic under reports/synthetic_validation.*. It has no dedicated Arabizi cohort.
