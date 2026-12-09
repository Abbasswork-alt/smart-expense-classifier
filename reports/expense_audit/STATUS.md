# Expense audit status · 6 December 2026

The five-workflow assignment is finished, including the independent-benchmark
fallback. Authentic accuracy remains unmeasured until suitable user-supplied notes
are collected and reviewed. No serving weights were changed. Repeat commands and
usage instructions are in the [root README](../../README.md#expense-audit-workflows).
The final [verification record](verification.json) confirms artifact hashes,
Android raw summaries, workflow checks and local documentation links.

| Workflow | Serving model | Status | Evidence | Measured result | Outstanding user input |
|---|---|---|---|---|---|
| 1. Streamlit batch CSV | Standalone Unified TF-IDF Logistic Regression (`models/unified.joblib`) | Complete; browser retest passed | [Download](browser_download.csv), [browser check](../../experiments/verify_streamlit_batch.cjs) | Six uploaded rows; third description column selected; English/Arabic/mixed, blanks, punctuation and single-result review checked. IDs, `NA`, whitespace, quoted commas, row order and existing confidence retained; added score is `confidence_2`. | None |
| 2. Needs review | Same standalone Unified; single and batch | Complete; validation selection and test rerun reproduced | [Policy and model hash](review_policy.json), [validation](review_validation.csv), [original test](review_test.csv), [generated test](review_generated_test.csv) | Cutoff 0.60. Original everyday test: 26/133 flagged, 7/12 errors caught, accepted 102/107 correct (95.33%). Bank: 52/7,595 flagged, 19/28 errors caught, accepted 7,534/7,543 correct (99.88%). | None |
| 3. Independent authentic benchmark | Evaluates standalone Unified and all three deployed comparison classifiers | Collection/import/evaluation ready; synthetic workflow verification passed | [Collection guide](../../data/benchmark/README.md), [template](../../data/benchmark/import_template.csv), [workflow evidence](benchmark_workflow_check.json), [repeat check](../../experiments/verify_authentic_benchmark.py) | Zero verified authentic notes; authentic accuracy **unmeasured**. Synthetic checks exercise three-language import, digest enforcement, evaluation artifacts and development-duplicate rejection in a disposable output root. Fixture scores are discarded. | Target 60 consented, redacted, single-expense notes from ≥5 contributors; ideally 25 Lebanese Arabic, 25 naturally mixed and 10 English, independently labeled and overlap-reviewed. |
| 4. Deployed-model errors | Standalone Unified; comparison Linear SVM, Logistic Regression and Hard Voting | Complete; metrics/figures reproduced and interpretation saved | [Measured results](analysis.md), [interpretation](interpretation.md), [bank figure](legacy_bank.png), [everyday figure](legacy_everyday.png), [generated figure](generated_everyday.png), [per-category](per_category.csv), [actual errors](errors.csv) | 4,591 model disagreements. Original everyday accuracy: Unified 90.98%, SVM 91.73%, LR/Hard Voting 93.23%; bank 99.55–99.63%; generated 79.09–92.16%. Nine recorded numeric/figure hashes reproduced. | None for this assignment; recommendations await later approval. |
| 5. Offline Android release | Standalone Unified exported to bundled TFLite plus vocabulary | Complete; actual release UI passed offline | [Summary](android.json), [42 raw runs](android_runs.json), [instrumentation](android_instrumentation.txt), [runner](../../experiments/benchmark_android.py) | Pixel_7 emulator, Android 16, x86_64. All six inputs passed once cold and six times warm. Cold n=6: median 7,942.31 ms, p95 10,196.55 ms. Warm n=36: median 101.36 ms, p95 201.91 ms. | None; these measurements do not establish physical-phone performance. |

## Review-policy details

The lowest candidate threshold satisfying ≥95% accepted everyday validation accuracy
with no more than half flagged was 0.60: 37/112 flagged, 13/15 errors captured,
73/75 accepted predictions correct (97.33%). Test data did not select this cutoff.
Blank inputs and inputs with no recognized features always require review. The
comparison chat retains its original scoring behavior, including Hard Voting's
vote share.

On the combined original test split, 78/7,728 were flagged and 26/40 errors were
captured (65.00%). The bank majority masks the smaller everyday cohort, so both
remain visible above. On generated everyday scenarios, 11,141/24,000 were flagged,
4,478/5,019 errors captured (89.22%), and accepted accuracy was 95.79%. These
development cohorts do not establish independently collected authentic accuracy.

## Android measurement scope and sizes

The measured APK is 78,898,144 bytes, SHA-256
`e34955f8af953efe25e43b96d3b5c5bc60048e7f5cca37582c3b39704fcbd399`.
Its bundled `unified.tflite` is 2,266,276 bytes and `unified_features.json` is
2,433,482 bytes; both match the checkout byte for byte.

Airplane mode was 1, Wi-Fi 0 and mobile data 0, with no active default network
before and after the run. The disposable emulator remains offline. Each input's
exact text and expected Arabic category were observed through accessibility.

These are emulator UI timings from one run with six samples; host load was not
controlled. Cold timing starts after force-stop and includes launch/model loading,
clipboard setup and its fixed 450 ms wait, text clearing/entry, button activation
and observed result. OS file caches may be warm. Warm timing starts at button
activation after text entry and includes rendering, accessibility and 15 ms polling.
Neither is an isolated inference measurement. p95 uses nearest rank:
`sorted_ms[ceil(0.95*n)-1]`; with six cold runs it is the maximum. Raw timings and
instrumentation text are persisted before metadata collection.

## Next decision

No future suggestion has been implemented. The next proposed item is **multiple
expenses per message**, using the 60,000 prepared multi-category records and event
spans. Start only after the user explicitly accepts that item, then report it and
ask about the next suggestion separately.
