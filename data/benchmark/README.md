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

