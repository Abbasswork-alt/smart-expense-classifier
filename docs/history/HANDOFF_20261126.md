# Smart Expense Classifier handoff — 26 November 2026

## Resume here

The main model for future data and training work is `models/unified.joblib`. It takes a description directly and predicts one of the seven categories for English, Arabic, or mixed text. Android 1.1.0 bundles the unified classifier for offline use. Streamlit opens on the Unified page and also offers the previous language-specific models. Restart Streamlit after replacing the saved model.

Edit `data/unified_expenses.csv` to add examples. Its starting rows come from the cleaned, labeled bank data, English everyday notes, Arabic notes, mixed notes, and both languages of the 56-pair training supplement. The original fixed splits and normalized bank groups are preserved. Known translations and paraphrases share a family. Bank transactions can repeat within a split.

For a new training note, append its description, category, source (`bank`, `everyday` for English notes, `arabic`, or `mixed`), and split (`train`). Leave `family` empty for a standalone note. For a translation or paraphrase, copy its parent's family and split. Reserve independently collected notes for future evaluation. From the root run `.venv/Scripts/python.exe experiments/train_unified.py` to refit and save the model and `reports/unified_metrics.json`. The script rejects normalized descriptions and known families crossing partitions or labels. It chooses the regularization setting using the mean of the four sources' validation macro-F1 scores and then evaluates the selected model on the test partition.

## Unified mobile release

After retraining, run the export command below from the repository root. It writes the matching `mobile/assets/unified.tflite` and `mobile/assets/unified_features.json`. The exporter requires `ai-edge-litert==2.4.0`. Rebuild and install the APK to deliver new weights and vocabulary to the device.

The exported scorer matched Python on all 7,728 held-out descriptions and one extra bill example (maximum absolute probability difference 0.000000775). The Pixel 7 Android 16 emulator ran the Flutter integration tests offline. The form and Streamlit both returned Bills at 86.7% for “paid the electricity bill”, Bills at 99.9% for “دفعت فاتورة الإنترنت”, and Food at 88.2% for “طلبت pizza للبيت”. The release APK was installed and cold-launched separately.

From the mobile directory, run:

```powershell
flutter pub get
flutter analyze --no-pub
flutter test --no-pub --timeout 30m integration_test/arabic_expense_test.dart -d emulator-5554 --reporter expanded
flutter build apk --release --no-pub
```

Use the device ID from `flutter devices`. The installable APK is `mobile/build/app/outputs/flutter-apk/app-release.apk`. The release APK was installed separately and cold-launched offline. The Arabic input field and classify button were enabled. Minimum Android version is 8.0 (API 26). This APK uses the project's development signing key for local installation.

On the build machine the clean mobile build ran under `D:\ExpenseMobileBuild-20261126\mobile` for disk space. For this Flutter installation, set `ANDROID_HOME` and `ANDROID_SDK_ROOT` to `D:\ExpenseMobileBuild-20261126\android-sdk` to select the working Android 35 build tools. The NDK installed for this build is stored on D: and linked from its original SDK path. Flutter reported an NDK 27 preference from the plugin. The build and device checks above used NDK 26.3.11579264.

From the project root in PowerShell:

```powershell
# Recheck the historical Arabic model’s Dart features. Run flutter pub get inside mobile first on a fresh checkout.
& '.venv/Scripts/python.exe' -X utf8 mobile/verify_dart.py --dart 'C:/Flutter/src/flutter/bin/cache/dart-sdk/bin/dart.exe'
# Rebuild and verify the unified mobile assets after retraining.
& '.venv/Scripts/python.exe' -X utf8 mobile/export_arabic.py --model unified
# Run the desktop/web demo.
& '.venv/Scripts/python.exe' -m streamlit run app/main.py --server.address=127.0.0.1 --server.port=8517
```

## Project history and model decisions

- **Brief.** The assignment PDF is at `C:\Users\user\Downloads\AI & machineLearning-internTask.pdf`. Seven labels: Food, Transport, Bills, Shopping, Health, Entertainment, Other. Core work includes EDA, preprocessing, TF-IDF/logistic regression baseline, two additional models, tuning, accuracy/precision/recall/F1, confusion matrix, saved model, prediction function and Streamlit demo. No numerical passing accuracy is specified.
- **Original diagnosis.** The shipped project did well on synthetic statements but got only 12/28 newly authored everyday probes correct. All 47 airport-parking expenses were labeled Other. The original English cleaner removed Arabic letters, and the original classifier could assign Food to punctuation alone. The original 3-page diagnostic is `reports/classifier_audit.pdf`.
- **English data repair.** Fixed the Travel labeling rule in `01_data_inspection.ipynb` and regenerated the processed CSV. The raw bank file is preserved. There are 38,215 usable bank records after removing label conflicts. Added 343 everyday notes (252 train, 35 validation, 56 test). `src/dataset.py` groups bank splits by normalized text and keeps the authored partitions fixed. Final notebook is literally named `notebooks/02_final_project.ipynb.ipynb`. It compares logistic regression, Naive Bayes and Linear SVM, tunes and calibrates the SVM, and saves the classical English model. Notebook 03 is for loading/recovery.
- **English transformer bonus.** A frozen multilingual MiniLM encoder with a classifier trained on everyday training notes performed better for notes than one trained on bank-dominated data. The live English notes prediction averages the semantic and classical probabilities. Marked debit/credit statements use the classical path. Word-removal effects explain the combined prediction. English remarks with no recognized classical features still trigger the insufficient-detail guard. See `src/predict.py`, `src/semantic_encoder.py`, and `experiments/semantic_comparison.py`. On a fresh checkout, run `models/semantic_encoder/restore.ps1` for the two git-ignored encoder assets. The fitted everyday head is in that folder; the comparison script writes candidate heads into its supplied encoder directory.
- **Arabic.** The cleaner now retains Unicode letters, normalizes NFC, and strips optional Arabic vowel marks and elongation. `data/arabic_expenses.csv` has 2,128 notes: 2,016 train, 56 validation, 56 test. Training includes 315 authored scenario families with variants. `data/arabic_expense_sources.csv` tracks translations, source-informed terminology and paraphrases. Word plus character TF-IDF beat words alone in the initial comparison. The deployed model uses a calibrated Linear SVM with word weight 0.5, character weight 1 and C=2. The tested Arabic transformer candidate performed worse on validation.
- **Mixed.** A separate Arabic–English code-switching dataset contains 126 notes (84/21/21). Its saved model uses word and character features with logistic regression. This was selected after an earlier test inspection, so reserve a fresh independent set before claiming a final mixed benchmark. `experiments/train_language_models.py` presently rebuilds and overwrites **both** Arabic and mixed artifacts. Mobile integration requires neither retraining nor running this script.
- **Demo.** `app/main.py` provides sidebar choices English, العربية and Arabic + English, each with separate examples, confidence and a “Why this category?” section. `src/language_predict.py` routes requests. All 26 suggestions were exercised after the model update. Stale Streamlit imports previously caused an import error and an Arabic no-features warning. When code or artifacts change, restart the actual local server and verify the user’s phrase through the live app.

## Latest recorded scores

| Active prediction path | Validation accuracy | Test accuracy |
|---|---:|---:|
| English bank statements | 96.91% (7,932 rows) | 99.13% (7,595 rows) |
| English everyday notes, via serving code | 32/35 · 91.4% | 53/56 · 94.6% |
| Arabic | 50/56 · 89.3% | 50/56 · 89.3% |
| Mixed | 13/21 · 61.9% | 12/21 · 57.1% |

The user’s aspiration is 90–95% on everyday expenses. These are small, authored benchmarks explored during development. Keep bank and everyday scores separate. Fresh independent English, Arabic and mixed samples would support stronger accuracy claims. Use `tests/audit_classifier.py`, `tests/test_text_processing.py`, and `experiments/arabic_features.py` for their respective checks; the historical audit alone does not measure every current serving path.

## After mobile

The explanation, multilingual interface and transformer-comparison bonuses have been implemented. The outstanding submission work is a setup README, a current 2–4 page report with the deployed-model results and limitations, a final Git commit/push, and the 5–10 minute presentation. The historical PDF and ZIP predate the latest work. Check the final contents before delivery. No remote submission or presentation has been verified.
