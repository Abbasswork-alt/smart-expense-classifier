# Smart Expense Classifier

## Main development service

Open [Purchase Ensemble](http://127.0.0.1:8544) after starting it from the project root.

```powershell
.venv/Scripts/python.exe -m uvicorn app.violet_v3:purchase_app --host 127.0.0.1 --port 8544
```

## Violet v3 expense studio

**Purchase ensemble** is the default for new chats, `POST /api/analyze` without a mode, and `POST /api/batch`. It requires `models/retrain_v2/purchases.joblib`. Scores are averages of three model outputs. Review the predictions before recording expenses. To retain the previous behavior, select Multiple Unified for chat, specify `"mode": "unified"` for single-note API calls, or append `&mode=unified` to the batch URL after the column parameter.

The purchase modes check each clause for signs of a refund, income, a plan or a question. A rejected note may have zero results. Adjacent identical priced clauses in one message count once with a review warning. If two transactions really occurred, distinguish them with timing or wording. No deduplication runs across chat messages or CSV rows. A receipt total is checked against the listed amounts. Unit prices without a clear total require confirmation. CSV retains the source row and leaves the predicted label empty for rejected or multi-purchase rows.

Run `.venv/Scripts/python.exe -m unittest tests.test_phase1 tests.test_conversation` for regression tests. To repeat the [held-out check](data/benchmark/phase1_fresh.txt), run `.venv/Scripts/python.exe -X utf8 -m experiments.retrain_v2.phase1_check` with the prepared training and validation CSVs under `tmp/retrain_v2`. This checks the frozen model, notifies you of overlap before scoring, and writes reports under `reports/retrain_v2/phase1_fresh`.

**Multiple Unified** extracts ordered purchases from a note and runs the existing Unified classifier on each purchase phrase. Try “دفعت عشرة عالبنزين وخمسة عالقهوة وعشرين عالنت” or “We paid $30 for dinner but my share was $10”. The table shows each original clause, detected amount and predicted category. Expand the scores to see the text used by the classifier. Check missing currencies and ambiguous amounts. Separate purchases with a semicolon or new line if the rules miss a boundary. A message with only a recognized cancellation or no spend can return zero purchases.

The [conversation dataset and evaluation](data/scaled/conversations_v3/README.md) describe 600,000 synthetic notes, annotation offsets, limitations and validation results. This change applies to the Violet v3 web chat and the `multiple` mode of `POST /api/analyze`. Single model and CSV batch analysis still expect one expense per note. **Delete message** removes one turn and its results. **Clear current chat** clears all turns in that conversation after confirmation.

Run the third demo from the project root with the project virtual environment and saved model checkpoints.

```powershell
.venv/Scripts/python.exe -m uvicorn app.violet_v3:app --host 127.0.0.1 --port 8543
```

Open [Violet v3](http://127.0.0.1:8543). Enter purchases in English, Arabic, or a mix. **Single model** offers Unified and three language specialists. **Top 3** compares the deployed winners on the same text. **All 12 models** runs the saved experiment candidates in validation rank order. Open any result to inspect available category scores and supporting words. Hard Voting displays vote share. Chat history lasts until the page reloads. **Batch CSV** classifies a selected column and downloads the original rows with predictions and review status.

For English or Arabic dictation, choose the language, tap the microphone, speak, then tap again. Local recordings stop after 30 seconds. On Windows, English can use the installed Windows speech recognizer. Install the multilingual Whisper Small model for local English, Lebanese Arabic and mixed transcription. Select EN + عربي for Lebanese Arabic with English words. This mode uses Arabic as the base language and a bilingual vocabulary cue. Other languages or platforms without a local engine use browser dictation when available. After granting permission, you can choose another microphone when several are available.

To set up local dictation on another machine, install `requirements.txt`, then install the optional engine and download the multilingual base model once from the project root:

```powershell
.venv/Scripts/python.exe -m pip install faster-whisper==1.2.1
.venv/Scripts/python.exe -c "from faster_whisper.utils import download_model; download_model('small', output_dir='models/speech/whisper-small')"
```


Editable examples follow the conversation-starter pattern in [IBM watsonx Assistant](https://cloud.ibm.com/docs/watson-assistant?topic=watson-assistant-web-chat-architecture). The category appears first and score details expand on demand, following [Google PAIR’s explainability guidance](https://pair.withgoogle.com/guidebook-v2/chapter/explainability-trust/). Aligned results for a single input draw on [MLflow’s evaluation interface](https://www.mlflow.org/genai/evaluations/).

With Chrome and `playwright-core` available to Node, run `node experiments/verify_violet_v3.cjs` against the running demo to verify comparisons, ranking, history, narrow-screen navigation and the classified CSV download.

## Expanded scenario data

The [v1 dataset card](data/scaled/v1/README.md) describes the new 300,000 synthetic
expense scenarios: 100,000 Arabic, 100,000 English, and 100,000 Arabic–English mixed.
There are 240,000 single-category descriptions and 60,000 descriptions containing two
to four categories, with exact event spans and labels. The release includes language
CSVs, annotated JSONL, provenance, fixed splits, a quality audit, and a training export.
Each classifier still predicts one category per input. The Multiple Unified web mode
can run it on each extracted purchase. Existing datasets and model artifacts are preserved.

Reproduce a new release directory or verify this one:

```powershell
.venv/Scripts/python.exe -X utf8 experiments/build_scaled_dataset.py --output data/scaled/v1_rebuild
.venv/Scripts/python.exe -X utf8 experiments/validate_scaled_dataset.py --dataset data/scaled/v1 --similarity
.venv/Scripts/python.exe -X utf8 experiments/train_unified.py --dataset data/scaled/v1/training_unified.csv --validate-only
```

## Compare the top three models

The expanded-data run is [notebook 05](notebooks/05_scaled_unified_model_comparison.ipynb).
It trains all 12 candidates on 217,152 rows from `data/scaled/v1/training_unified.csv`,
with 32,044 validation and 31,728 test rows kept separate. New metrics and all model
checkpoints use separate paths under `reports/scaled_v1_comparison` and
`models/scaled_v1_candidates`; the candidate winners are
`models/comparison_top3_scaled_v1.joblib`. The verified winners (Linear SVM,
Logistic Regression, and Hard Voting) are also deployed at `models/comparison_top3.joblib`.
The previous bundle and reports are preserved under `models/archive/pre_scaled_v1`.

```powershell
.venv/Scripts/python.exe -X utf8 experiments/run_scaled_comparison.py
.venv/Scripts/python.exe -X utf8 experiments/verify_scaled_comparison.py
.venv/Scripts/python.exe -X utf8 experiments/serve_scaled_comparison.py
```

The preview runs at [the expanded comparison chat](http://127.0.0.1:8521), separate
from the active comparison on port 8520. The three expanded-data winners are already
deployed to the comparison bundle; standalone Unified and Android retain their weights. These synthetic examples
do not establish accuracy on independently collected real expenses. The expanded run
caps TF-IDF at 60,000 word and 90,000 character features. Tree candidates retain 1,500
training-selected features; stochastic Gradient Boosting uses 400 features and 60
depth-2 stages. This compares those configurations, not an exhaustive tuning search.

The [executed expanded comparison notebook](notebooks/05_scaled_unified_model_comparison.ipynb) trains 12 candidates: Logistic Regression, Naive Bayes, calibrated Linear SVM, Random Forest, Gradient Boosting, AdaBoost, Bagging, Soft Voting, Hard Voting, XGBoost, LightGBM, and CatBoost. It selects three by the unweighted mean of validation macro-F1 for bank, English everyday, Arabic, and mixed descriptions. Test scores are reported only after selection. See the complete [leaderboard](reports/scaled_v1_comparison/comparison_leaderboard.csv), [metrics and parameters](reports/scaled_v1_comparison/comparison_metrics.json), and [results summary](reports/scaled_v1_comparison/README.md). [Notebook 04](notebooks/04_unified_model_comparison.ipynb) preserves the original experiment on 40,924 records.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-comparison.txt
.\.venv\Scripts\python.exe -m uvicorn app.comparison:app --host 127.0.0.1 --port 8520
```

Open [Expense Lab comparison chat](http://127.0.0.1:8520). Each expense produces three replies with category, percentage, and supporting words; three graphs on the left show all seven category scores for the latest successful message. English, Arabic, and mixed notes are supported. Percentages are estimated probabilities, or vote shares if hard voting wins. Supporting words are the words whose removal most reduces the predicted category's score; some models may have no individually positive word.

To rerun training, select the project virtual environment in Jupyter and run every cell in the notebook, or execute:

```powershell
.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/05_scaled_unified_model_comparison.ipynb
```

The notebook writes `models/comparison_top3_scaled_v1.joblib`. After reviewing the results, `experiments/verify_scaled_comparison.py --publish` verifies the run and atomically updates the active comparison bundle, preserving the previous version. With the comparison server running, verify reload and English/Arabic/mixed HTTP predictions using `.\.venv\Scripts\python.exe experiments/verify_comparison.py`. The mixed test subset contains 8,021 rows, including only 21 legacy notes. This comparison does not perform an exhaustive hyperparameter search. The separate Streamlit Unified and Android models retain their previous weights.

Enter an expense in English, Arabic, or a mix of both. A single model predicts one of seven categories: **Bills, Entertainment, Food, Health, Other, Shopping, or Transport**. Try `طلبت pizza للبيت` in either app. The current model returns **Food (88.2%)**.

## Run the web app

Use PowerShell from the repository root. The project was tested with Python 3.13.3. On a fresh checkout:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app/main.py --server.address=127.0.0.1 --server.port=8517
```

Open [the local Streamlit app](http://127.0.0.1:8517), leave **Unified** selected, enter an expense, and click **Classify expense**. The app loads the [saved model](models/unified.joblib) and shows the predicted category, confidence, and supporting words when available. To try the older **English** model on everyday notes, first run `.\models\semantic_encoder\restore.ps1` to download its encoder.

## Run the offline Android app

Install the release APK on Android 8.0 or later. If you have the APK, copy it to the phone and open it to install. The app bundles its model and vocabulary, so predictions work in airplane mode.

To build the APK from source, set up Flutter and the Android SDK. The verified build used Flutter 3.29.2 and Dart 3.7.2. From the repository root:

```powershell
cd mobile
flutter doctor
flutter pub get
flutter build apk --release
```

The APK is written to `mobile/build/app/outputs/flutter-apk/app-release.apk` relative to the repository root. It uses a development signing key for local installation. To check the full prediction flow on a connected phone or running emulator, run the following from `mobile`, replacing `emulator-5554` with the ID shown by the first command:

```powershell
flutter devices
flutter test --no-pub --timeout 30m integration_test/arabic_expense_test.dart -d emulator-5554
```

## Expense audit workflows

The [five-workflow status report](reports/expense_audit/STATUS.md) links the saved
evidence and measured results. Streamlit single/batch uses standalone word/character
TF-IDF Logistic Regression in `models/unified.joblib`. The comparison chat uses
`models/comparison_top3.joblib` (Linear SVM, Logistic Regression and Hard Voting).
Hard Voting displays a vote share. Android bundles the standalone Unified export.

### 1. Classify a CSV in Streamlit Unified

Start Streamlit, select **Unified**, upload a UTF-8 CSV with a header, select the
description column (it can be any column), and click **Classify CSV**. Inspect the
preview, then **Download classified CSV**. The download preserves input values and
row order, including leading-zero IDs, literal `NA`, whitespace and quoted commas.
It appends category, confidence, review status and reason. Existing output-column
names receive a numeric suffix: an existing `confidence` produces `confidence_2`.
Blank descriptions and inputs without recognized features have empty predictions
and require review. Single and batch predictions use the same review policy.

Repeat the actual upload, third-column selection, preview, download and low-confidence
single-result browser checks in separate PowerShell terminals:

```powershell
.venv/Scripts/python.exe -m streamlit run app/main.py --server.headless=true --server.address=127.0.0.1 --server.port=8537
# With Chrome and playwright-core available (this machine's installed path):
$env:NODE_PATH="$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules"
node experiments/verify_streamlit_batch.cjs
```

The test's six-row [download](reports/expense_audit/browser_download.csv) includes
English, Arabic, mixed text, blank text and punctuation. Set `EXPENSE_APP_URL` to
test a different running Streamlit address.

### 2. Reproduce the needs-review policy

```powershell
.venv/Scripts/python.exe -X utf8 -m experiments.expense_audit
```

The [policy](reports/expense_audit/review_policy.json) records the standalone model
hash and the selected 0.60 cutoff. The lowest candidate cutoff reaching 95% accepted
accuracy with at most half flagged on original everyday **validation** notes was
selected before reporting test results. Valid scores below 0.60 require review;
blank and unrecognized inputs always require review. This policy applies to
Streamlit Unified, whose serving model differs from the comparison chat.

On original everyday test notes, 26/133 were flagged, capturing 7/12 errors (58.33%);
accepted accuracy was 102/107 (95.33%). On bank test rows, 52/7,595 were flagged,
capturing 19/28 errors (67.86%); accepted accuracy was 7,534/7,543 (99.88%).
See [validation thresholds](reports/expense_audit/review_validation.csv),
[original test results](reports/expense_audit/review_test.csv), and
[generated test results](reports/expense_audit/review_generated_test.csv).
Accepted confidence does not guarantee a correct category.

### 3. Screen and evaluate an independent authentic benchmark

**Authentic accuracy is unmeasured: zero verified independent authentic notes are
available.** Follow the [collection and review guide](data/benchmark/README.md) and
[import template](data/benchmark/import_template.csv). The initial target is 60
consented, redacted, single-purchase notes from at least five contributors: ideally
25 Lebanese Arabic, 25 naturally mixed Arabic–English and 10 English. Two distinct
reviewers label each note before seeing predictions, resolve disagreements, and
manually review original-text and translation overlap candidates.

```powershell
.venv/Scripts/python.exe -X utf8 -m experiments.authentic_benchmark private-notes.csv
# After bilingual overlap review and freezing this exact import, use the printed digest:
.venv/Scripts/python.exe -X utf8 -m experiments.authentic_benchmark private-notes.csv --evaluate-reviewed-sha256 <digest-from-screening>
# Exercise the workflow with synthetic fixtures; temporary evaluation outputs are removed:
.venv/Scripts/python.exe -X utf8 -m experiments.verify_authentic_benchmark
```

Screening writes `reports/expense_audit/benchmark_screen/<digest>/overlap_candidates.csv`.
Evaluation writes a separate `reports/expense_audit/authentic` cohort with figures,
per-category metrics, errors and review results. Use `--output <private-report-root>`
on both commands to keep sensitive benchmark outputs elsewhere. Exact duplicates
are rejected; lexical retrieval still requires bilingual human review for paraphrases.
The [workflow check](reports/expense_audit/benchmark_workflow_check.json) establishes
import/evaluation readiness only; synthetic fixture scores are not an authentic result.

### 4. Reproduce deployed-model errors and figures

```powershell
.venv/Scripts/python.exe -X utf8 -m experiments.expense_audit
```

Compare all four saved classifiers in the labeled figures for
[legacy bank](reports/expense_audit/legacy_bank.png) (7,595 rows),
[original everyday](reports/expense_audit/legacy_everyday.png) (133 rows), and
[generated everyday](reports/expense_audit/generated_everyday.png) (24,000 rows).
Read [cohort accuracies](reports/expense_audit/analysis.md),
[confusion counts](reports/expense_audit/confusions.csv),
[per-category metrics](reports/expense_audit/per_category.csv),
[actual misclassified descriptions](reports/expense_audit/errors.csv), and
[interpretation with focused example recommendations](reports/expense_audit/interpretation.md).
The maintained interpretation survives reruns. The authored development notes,
synthetic bank statements and synthetic scenarios do not establish independent
authentic accuracy. Audit commands evaluate the deployed weights without retraining.

### 5. Benchmark the offline Android release on an emulator

Use a disposable, booted Android emulator and JDK 17. This machine uses SDK platform
35, build-tools 35.0.0 and the Pixel_7 AVD. Check existing devices before starting one:

```powershell
$env:ANDROID_HOME="$env:LOCALAPPDATA/Android/Sdk"
& "$env:ANDROID_HOME/platform-tools/adb.exe" devices -l
# Only if Pixel_7 is absent; run in a separate terminal:
& "$env:ANDROID_HOME/emulator-2/emulator.exe" -avd Pixel_7 -read-only -no-window -no-audio -no-snapshot-save
$env:ANDROID_SERIAL="emulator-5554"
.venv/Scripts/python.exe -X utf8 experiments/benchmark_android.py
```

The helper installs and drives the actual release APK, checks exact English/Arabic/
mixed input and Arabic category text, and records six force-stopped cold launches
and 36 warm predictions. It enables airplane mode, disables Wi-Fi/mobile data and
verifies no active default network before and after the run. These emulator settings
remain offline after the benchmark. The helper checks that APK model/vocabulary
assets match the checkout. Read the [saved summary](reports/expense_audit/android.json),
[raw runs](reports/expense_audit/android_runs.json), and
[instrumentation output](reports/expense_audit/android_instrumentation.txt).

All latency values are **emulator UI measurements**, not physical-phone or isolated
inference timings. Cold timing includes launch/model loading, clipboard setup and
its fixed 450 ms wait, text clearing/entry, submission and accessibility observation;
OS file caches may already be warm. Warm timing starts at button activation after
text entry and includes UI rendering, accessibility and 15 ms polling. The p95 uses
nearest rank (`ceil(0.95*n)` in sorted runs). Raw results are saved before metadata
collection so a reporting failure cannot discard completed measurements.

## Add examples and retrain

Edit [data/unified_expenses.csv](data/unified_expenses.csv), the training source shared by both apps. Each row describes one purchase. Follow the [labeling rules](labeling_rules.md) and use these columns:

| Column | What to enter |
| --- | --- |
| description | The original expense text, including mixed languages if applicable. |
| target_category | One of the seven category names listed above, with the same capitalization. |
| source | `bank` for bank statements, `everyday` for English notes, `arabic` for Arabic notes, or `mixed` for bilingual notes. |
| split | Use `train` for examples the model should learn. Reserve independent examples for `validation` or `test`. |
| family | Leave blank for a standalone description. For a translation or paraphrase, copy the original row’s family (or its normalized description if blank), label, and split. |

From the repository root, retrain and evaluate:

```powershell
.\.venv\Scripts\python.exe experiments/train_unified.py
```

The script fits word and character TF-IDF features and logistic regression on the training partition. It selects the regularization setting using validation macro-F1, giving each source equal weight, then evaluates the selected model on the test partition. It saves the fitted pipeline to `models/unified.joblib` and writes [validation and test metrics](reports/unified_metrics.json). Restart the Streamlit server to load the new model.

To update Android after retraining, export the matching model and vocabulary, then rebuild and reinstall the APK:

```powershell
.\.venv\Scripts\python.exe -m pip install ai-edge-litert==2.4.0
.\.venv\Scripts\python.exe -X utf8 mobile/export_arabic.py --model unified
cd mobile
flutter build apk --release
```

The exporter compares mobile scores with Python before writing the two assets. The Android integration test also checks example confidence values. After retraining, verify the new Python outputs before updating those expectations.

## Evaluation

The combined dataset has **40,924 descriptions**: 25,152 training, 8,044 validation, and 7,728 test. Related descriptions with known family links stay in the same partition.

| Source | Validation accuracy | Test accuracy |
| --- | ---: | ---: |
| English bank statements | 97.8% | 99.6% (7,567/7,595) |
| English everyday notes | 91.4% | 94.6% (53/56) |
| Arabic notes | 82.1% | 89.3% (50/56) |
| Mixed Arabic–English notes | 90.5% | 85.7% (18/21) |

Overall test accuracy was **99.5%**. Bank statements account for 7,595 of the 7,728 test rows. Across the three everyday-note groups, the model classified **121 of 133 correctly (91.0%)**. These small, authored sets were explored during development. Fresh expense descriptions provide a stronger check on real-world performance.

For the original experiments, see the [model comparison notebook](notebooks/02_final_project.ipynb.ipynb). The [project handoff](HANDOFF.md) records model history, device checks, and build-machine details.

### Optional Groq expense review

Copy `.env.example` to `.env` in the project root if needed. Paste a fresh Groq key after `GROQ_API_KEY=` and set `GROQ_MODEL` to your chat model ID. Use plain unquoted values. Server environment variables take precedence. Select the Groq review checkbox to send an individual note to Groq.

## Personal category learning

Start the local studio from the repository root with
`python -m uvicorn app.violet_v3:app --host 127.0.0.1 --port 8545`.
Use the same browser profile and origin each time. In Purchase Ensemble or
Violet Plus chat, choose **Change category** on an item. Totals update immediately.
Choose **Remember for next time** and confirm the displayed text to persist it.
Use **Saved corrections** in the sidebar to inspect or forget individual items.

The server stores the normalized model input (which may contain sensitive context),
original and chosen categories, update time and a hashed profile identifier in
`private/feedback.sqlite3`. Override the path with `VIOLET_FEEDBACK_DB`.
The file is ignored by Git and unencrypted. Protect it and any backups.
A browser-generated bearer token in local storage identifies the profile.
Anyone sharing that browser profile can view and edit corrections. Forget saved
items before clearing site data, which loses access without deleting server rows.
Keep this service on localhost. It has no user accounts or public hosting safeguards.

The personal classifier uses saved examples directly. Exact normalized matches
override the category while preserving amount and currency. Two or more distinct
character TF-IDF neighbors with cosine similarity at least 0.75 must agree for
a suggestion. Suggestions require a user choice. Explicit ambiguity prompts
remain manual. Shared model weights, CSV runs and anonymous predictions stay unchanged.

The API uses a 64-character lowercase hexadecimal random X-Violet-Profile header
on /api/analyze and /api/feedback. GET feedback lists items. POST accepts
`{"item":"coffee grinder","original":"Food","category":"Shopping","consent":true}`.
DELETE accepts `{"item":"coffee grinder"}` or `{"all":true}`. Each profile
supports 1,000 distinct items. Re-saving the same normalized text replaces its label.

Run `python -m unittest tests.test_feedback` and `node tests/feedback_controls.test.cjs`.
