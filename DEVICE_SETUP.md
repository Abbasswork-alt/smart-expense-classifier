# Set up the project on a new device

Prepared 9 December 2026. [HANDOFF.md](HANDOFF.md) contains the complete project history, model map, evidence and unresolved issues. These commands use Windows PowerShell and the recorded development versions.

## 1. Copy the project and restore large assets

Copy `smart-expense-classifier-device-transfer-20261209.zip` to the new device using your chosen file transfer. This full snapshot includes source, models, notebooks, reports, complete generated data, semantic encoder, previous model backup and the tested APK. Paths inside it start at the project root; there is no enclosing directory.

For Git history, clone first:

```powershell
New-Item -ItemType Directory -Path C:\Projects -Force | Out-Null
Set-Location C:\Projects
git clone https://github.com/Abbasswork-alt/smart-expense-classifier.git
Set-Location smart-expense-classifier
git log -3 --oneline
```

Sign in with your GitHub account if access requires it. Confirm `mix model update` is present. The user intentionally kept the newer handoff local, so its documentation commit will not appear in GitHub history. Extract the snapshot over this matching clone to restore the local handoff and ignored files:

```powershell
# Replace this archive path with its actual copied location.
Expand-Archive -LiteralPath C:\Transfer\smart-expense-classifier-device-transfer-20261209.zip -DestinationPath (Get-Location).Path -Force
```

ZIP-only use is also possible: extract into a new empty folder and treat it as the root. It has no Git history. Preserve any newer work before overlaying this old snapshot.

Large contents before compression include about 905 MB of generated data/distribution ZIPs, a 135 MB encoder pair, and a 79 MB APK. Allow several GB for Python packages and more for Android/Flutter tooling. The snapshot excludes `.git`, `.venv`, SDK/dependency caches, emulator images, signing keys/credentials, temporary logs, and unrelated personal resume output. Recreate machine-specific configuration; do not transplant the old environment or `local.properties`.

## 2. Recreate Python

Recorded runtime: **Python 3.13.3, 64-bit**. Install Python 3.13 and Git, then run at the root:

```powershell
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --timeout 120 --retries 5 -r requirements-comparison.txt
.\.venv\Scripts\python.exe -m pip check
```

The comparison requirements include the base requirements and add XGBoost, LightGBM and CatBoost for all modes. Unified-only can use `requirements.txt`; optional-model modes need the comparison libraries. `requirements-dataset.txt` is a smaller dataset-tooling set, not the whole app. Activation is optional with explicit interpreter paths; otherwise run `.\.venv\Scripts\Activate.ps1`.

Saved joblib models depend on compatible package versions. Capture an exact install error rather than silently upgrading scikit-learn or overwriting production models. Non-Windows installation and a clean second-device build were not independently verified in this delivery.

## 3. Verify files and tests

After full snapshot extraction:

```powershell
.\.venv\Scripts\python.exe experiments/verify_device_transfer.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py'
```

Expect no missing/mismatched manifest files and seven unit tests passing. For a Git-only checkout without the extras, `verify_device_transfer.py --core-only` checks core tracked model binaries/current mobile assets only. This does not establish that the complete data, encoder and APK were transferred.

If English specialist notes need their encoder after a Git-only clone:

```powershell
.\models\semantic_encoder\restore.ps1
```

The script verifies pinned hashes. The full ZIP already contains both assets. Restore full data from the ZIP; generation is not required just to launch saved models.

## 4. Run the latest Violet studio

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.violet_v3:app --host 127.0.0.1 --port 8543
```

Open [Violet](http://127.0.0.1:8543), keeping that terminal running. In Multiple Unified, submit `Bought groceries, took a taxi, and purchased headphones`: expect **Food, Transport, Shopping** in order. In Unified, `طلبت pizza للبيت` should return Food about 88.2%. Try Top 3 and All 12 to confirm checkpoint availability. Initial all-model inference can take longer while libraries/models load.

Delete message removes one turn/result; Clear current chat confirms removal of that conversation. History disappears on reload; no persistent account/database is implemented.

## 5. Other apps and ports

Run each desired command in its own terminal at the root:

| App | Command | Address |
|---|---|---|
| Streamlit | `.\.venv\Scripts\python.exe -m streamlit run app/main.py --server.address=127.0.0.1 --server.port=8517` | `http://127.0.0.1:8517` |
| Top-three chat | `.\.venv\Scripts\python.exe -m uvicorn app.comparison:app --host 127.0.0.1 --port 8520` | `http://127.0.0.1:8520` |
| Candidate preview | `.\.venv\Scripts\python.exe experiments/serve_scaled_comparison.py` | `http://127.0.0.1:8521` |
| Basic Unified API | `.\.venv\Scripts\python.exe -m uvicorn app.api:app --host 127.0.0.1 --port 8000` | `http://127.0.0.1:8000/predict` |

Streamlit CSV: choose Unified, upload UTF-8 CSV with header, select description column, classify/inspect/download. Original values/order survive; appended columns use suffixes on name collisions. Blank/unrecognized descriptions and valid confidence below 0.60 require review.

Services bind to this machine's loopback. They have no production authentication/hosting configuration. Ctrl+C stops a server; restart after artifact changes because some caches remain stale.

## 6. Postman requests

Start the basic API above. Use POST `http://127.0.0.1:8000/predict`, No Auth, raw JSON, header `Content-Type: application/json`:

```json
{"description":"طلبت pizza للبيت"}
```

Expected:

```json
{"category":"Food","confidence":0.8819549083709717}
```

Confidence is 0–1. English electricity bill → Bills about 86.7%; Arabic internet bill → Bills about 99.9%. Blank or `!!!` → 422; invalid JSON → 400. This endpoint returns category/confidence, not the complete web review-policy response, and missing-artifact handling remains issue A28.

For Multiple Unified use Violet's separate POST `http://127.0.0.1:8543/api/analyze`:

```json
{"description":"Bought groceries, took a taxi, and purchased headphones","mode":"multiple"}
```

Other modes: `unified`, `english`, `arabic`, `mixed`, `top3`, `all`. `GET /api/models` lists modes/ranking. Omitted mode defaults to Unified on the server, despite the frontend's Multiple Unified default.

Violet CSV endpoints accept raw UTF-8 CSV: POST `/api/batch/preview` and POST `/api/batch?column=1` (zero-based column; 5 MiB limit). Dedicated comparison uses GET `http://127.0.0.1:8520/models` and POST `/compare` with a JSON description. Winners are Linear SVM, Logistic Regression and Voting (Hard); hard-vote scores are vote shares.

Postman tests Python, not the APK. Mobile runs a separate Dart feature implementation; a phone/emulator is necessary to test it.

## 7. Install the supplied offline Android APK

The archive includes `mobile/build/app/outputs/flutter-apk/app-release.apk`: **78,898,144 bytes**, SHA-256 **e34955f8af953efe25e43b96d3b5c5bc60048e7f5cca37582c3b39704fcbd399**. Transfer/open it on Android 8.0+, or install Android platform tools and run:

```powershell
adb devices -l
adb install -r mobile/build/app/outputs/flutter-apk/app-release.apk
```

It is development-signed for local testing. A differently signed existing installation can block updating; manage existing data before deliberately uninstalling. No private key is supplied. Test English/Arabic/mixed notes in airplane mode. The APK uses standalone Unified, not the comparison SVM or Multiple Unified splitter.

## 8. Build mobile only if needed

Install Flutter, Android Studio/SDK and compatible JDK. Recorded successful versions: Flutter **3.29.2**, Dart **3.7.2**. Start with that environment and use `flutter doctor` to establish local SDK/JDK configuration. Current source uses AGP 8.9.1 and Gradle 8.13. Old D: build paths in the historical handoff are not required constants.

```powershell
Set-Location mobile
flutter doctor
flutter pub get
flutter analyze --no-pub
flutter devices
# Replace emulator-5554 with an actual connected device ID.
flutter test --no-pub --timeout 30m integration_test/arabic_expense_test.dart -d emulator-5554
flutter build apk --release --no-pub
Set-Location ..
```

Output is the same APK path. The integration filename retains “arabic” but tests current Unified. Standard wrapper files are included in the ZIP when present; local SDK configuration must be generated. This task did not do a clean second-device build.

Only after an approved model update, regenerate the paired assets and rebuild/retest:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-mobile-export.txt
.\.venv\Scripts\python.exe -X utf8 mobile/export_arabic.py --model unified
```

The exporter verifies scores before writing. Review integration confidence expectations after changed weights. Do not retrain/export just to use the delivered APK.

## 9. Optional deeper verification

Use a separate report location to preserve historical evidence:

```powershell
.\.venv\Scripts\python.exe -X utf8 experiments/train_unified.py --validate-only
New-Item -ItemType Directory -Path transfer -Force | Out-Null
.\.venv\Scripts\python.exe -X utf8 experiments/validate_scaled_dataset.py --dataset data/scaled/v1 --similarity --report transfer/new-device-dataset-check.json
.\.venv\Scripts\python.exe -X utf8 -m experiments.verify_authentic_benchmark
```

The old `tests/audit_classifier.py` UI audit is known to fail on the current default page (A05); it is not today's acceptance check. Report generators can overwrite configured evidence files. `verify_scaled_comparison.py --publish` promotes artifacts; omit that option when only inspecting.

Browser checks require Node, Chrome and `playwright-core`:

```powershell
npm install --prefix .tools playwright-core
$env:NODE_PATH = Join-Path (Get-Location).Path '.tools/node_modules'
# Start Violet at 8543 first.
node experiments/verify_violet_v3.cjs
# Start Streamlit at 8517 first.
$env:EXPENSE_APP_URL = 'http://127.0.0.1:8517'
node experiments/verify_streamlit_batch.cjs
```

The old Codex runtime cache path is not portable. Use Android benchmark tooling only on a deliberate test emulator; it changes network settings/installs instrumentation. Emulator UI latency is not physical-device inference latency.

## 10. Continue from a verified snapshot

Confirm manifest bytes, package compatibility, seven unit tests, Violet/Unified predictions, all model availability, and APK behavior on the chosen device. Read HANDOFF's audit register before training/promotion. Authentic independent accuracy and 28 audit findings remain open. Ask the user which improvement to start after setup; do not overwrite active artifacts or implement the entire backlog automatically.
