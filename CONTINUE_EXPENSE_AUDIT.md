> Historical handoff. For the current state, full chronology, later Multiple Unified work and unresolved audits, start with [HANDOFF.md](HANDOFF.md) and [DEVICE_SETUP.md](DEVICE_SETUP.md). Earlier next-step statements below may have been superseded.

# Smart Expense Classifier handoff · 6 December 2026

**Completion update · 6 December 2026.** The five-item assignment has been finished
and verified in this checkout. Start with [the current status report](reports/expense_audit/STATUS.md)
and [verification record](reports/expense_audit/verification.json). The Android
benchmark passed and saved six cold plus 36 warm runs. Authentic benchmark workflow
checks passed with disposable synthetic fixtures; authentic accuracy remains
unmeasured until permissioned, reviewed notes arrive. README commands and persistent
error interpretation are complete. Serving weights were preserved.

**Next action:** wait for the user's explicit decision about future suggestion 1,
multiple expenses per message. Do not start it or another suggestion without that
item's approval. The prior assignment snapshot below records the earlier state;
its unfinished-work notes have been resolved by the linked status report.

## Historical assignment snapshot

## First checks

Run `git status --short` and inspect actual files, including untracked files. The checkout contains ongoing user work. Preserve it and the deployed weights. Read `README.md`, `reports/scaled_v1_comparison/README.md`, `reports/scaled_v1_comparison/deployment_review.json`, and `reports/expense_audit/`. Earlier project handoffs describe older states. Use `.venv/Scripts/python.exe -X utf8` from the project root.

| Entry point | Model serving it |
|---|---|
| Streamlit Unified single and batch | Standalone word/character TF-IDF logistic regression in `models/unified.joblib`. The selected review policy records its SHA-256. |
| Comparison chat | `models/comparison_top3.joblib` containing Linear SVM, Logistic Regression and Hard Voting. Hard Voting displays a vote share. The 12-model experiment and its deployment are complete. |
| Offline Flutter release | `mobile/assets/unified.tflite` and `mobile/assets/unified_features.json`, exported from standalone Unified. |

## Current five-item assignment

**1. Batch CSV on Streamlit Unified — implemented and browser-tested.** See `app/main.py`, `src/unified_review.py`, `experiments/verify_streamlit_batch.cjs` and the actual downloaded `reports/expense_audit/browser_download.csv`. Headless Chrome uploaded six rows, selected the third column, checked the preview and downloaded the result. The fixture includes English, Arabic, mixed text, a blank description and punctuation. Input IDs such as 001, literal NA, spaces, quoted commas, row order and the existing confidence field survived. The new score column became confidence_2. Blank and unrecognized rows have empty predictions and a review reason. Add these usage and repeat-test instructions to the main README.

**2. Needs review — implemented, selected on validation, evaluated on held-out test.** Blank inputs and inputs without recognized features require review. Valid inputs with standalone Unified confidence below 0.60 require review. The same decision applies to single and batch output. The browser test also exercised a low-confidence single prediction. `experiments/expense_audit.py` evaluated thresholds 0, .4, .5, .6, .7, .8 and .9. Selection used the lowest cutoff reaching 95% accepted accuracy on original everyday validation notes with at most half flagged. At .60 it flagged 37/112, caught 13/15 errors, and accepted 73/75 correctly. On original everyday test notes it flagged 26/133, caught 7/12 errors (58.33%), and accepted 102/107 correctly (95.33%). The full original test split flagged 78/7,728 and caught 26/40 errors. Read `review_validation.csv`, `review_policy.json`, `review_test.csv` and `review_generated_test.csv` in the audit directory. Keep everyday and bank results visible in the final report. The comparison chat has its original scoring behavior.

**3. Independent authentic benchmark — fallback prepared; real notes needed from the user.** The original notes and bilingual supplement were used in development. The 300k scenarios and source bank file are synthetic. No verified independent authentic notes were identified in the checkout. See `data/benchmark/README.md`, `data/benchmark/import_template.csv` and `experiments/authentic_benchmark.py`. The collection target is 60 consented, redacted, single-expense notes from at least five contributors, ideally 25 Lebanese Arabic, 25 naturally mixed Arabic–English and 10 English. The guide specifies permission, anonymous group IDs, two independent labels, adjudication and a search translation. The scanner screens exact normalized matches and retrieves possible paraphrases/translation matches for bilingual human review. **Remaining verification:** exercise the import, rejection of a duplicate and evaluation command on a clearly synthetic fixture in a temporary output location. Keep fixture results out of the authentic report. Fix any issues found. Authentic accuracy stays unmeasured until suitable data arrives. Finish the rest of the assignment without waiting for that input.

**4. Deployed-model error analysis — figures and metrics produced and reproduced; interpretation still needs finishing.** Run `.venv/Scripts/python.exe -X utf8 -m experiments.expense_audit`. The original rerun matched the recorded hashes in `reports/expense_audit/reproduced_hashes.json`. Three labeled figures cover legacy bank statements (7,595), legacy everyday notes (133), and generated everyday scenarios (24,000), each showing all four deployed classifiers. See `legacy_bank.png`, `legacy_everyday.png`, `generated_everyday.png`, `confusions.csv`, `per_category.csv`, `errors.csv` and `analysis.md`. The models disagreed on 4,591 held-out rows. On generated scenarios, standalone Unified classified 703 Food examples as Transport; comparison Logistic Regression classified 578 Shopping examples as Food. **Remaining work:** use actual descriptions from errors.csv to explain frequent confusions and recommend focused new examples. For instance, standalone Unified calls «قصّيت تذكرة الترام من الآلة» Entertainment; all three comparison models correctly call it Transport. Look at airport meals vs airport rides, tram vs cinema tickets and household objects vs groceries. Distinguish plausible explanations from measured counts. Put the added interpretation in a persistent report or in the generator so a rerun preserves it.

**5. Android offline release benchmark — resume here.** Current APK is `mobile/build/app/outputs/flutter-apk/app-release.apk` (78,898,144 bytes). A separate instrumentation helper in `mobile/benchmark/` drives the actual release UI and checks the exact input and expected Arabic category. `experiments/benchmark_android.py` installs it on the emulator, enables airplane mode, disables Wi-Fi and mobile data, and checks there is no active default network. It uses six English/Arabic/mixed samples, six force-stopped cold launches and 36 warm predictions. Timing is on-device and includes UI accessibility observation. The warm timer starts at button activation after text entry. The current cold timer includes scripted clipboard setup, its 450 ms wait, text clearing/entry, launch, model loading, submission and result observation. Describe this overhead explicitly or move clipboard preparation before the cold timer and remeasure.

The last attempt **completed the UI loop and APK asset comparison, then failed before saving** because `adb emu avd name` returned empty output and the script indexed its first line. No final latency file or trustworthy summary is on disk. The command `adb shell getprop ro.boot.qemu.avd_name` returned **Pixel_7** and Android release was **16**. Fix the reporting call to use that property with a safe fallback. Persist raw runs immediately after parsing instrumentation output so a metadata error cannot discard them. Rerun the benchmark and inspect the six cold and 36 warm rows, per-input outcomes, nearest-rank p95, medians, exact APK/model/vocabulary sizes and network state. Label results as emulator measurements. If useful, verify no default network after the run as well. Do not estimate numbers from previous logs.

## Repeat commands and remaining documentation

Use PowerShell from the checkout. Check existing servers and devices first. An earlier session used Streamlit port 8537 and a read-only Pixel_7 AVD with serial emulator-5554. Process/session IDs may have expired.

```powershell
.venv/Scripts/python.exe -m streamlit run app/main.py --server.headless=true --server.address=127.0.0.1 --server.port=8537
# In another terminal; this checkout's machine has playwright-core in this location.
$env:NODE_PATH="$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules"
node experiments/verify_streamlit_batch.cjs
.venv/Scripts/python.exe -X utf8 -m experiments.expense_audit
.venv/Scripts/python.exe -X utf8 -m experiments.authentic_benchmark --help
$env:ANDROID_HOME="$env:LOCALAPPDATA/Android/Sdk"
& "$env:ANDROID_HOME/platform-tools/adb.exe" devices -l
# Only when the AVD is absent; run the emulator in a separate terminal.
& "$env:ANDROID_HOME/emulator-2/emulator.exe" -avd Pixel_7 -read-only -no-window -no-audio -no-snapshot-save
$env:ANDROID_SERIAL="emulator-5554"
.venv/Scripts/python.exe -X utf8 experiments/benchmark_android.py
```

Add commands for each of the five workflows to the root README, including benchmark screening and evaluation of a reviewed import. Link the saved data and figures. Deliver a **five-row status table** identifying each workflow, serving model where applicable, evidence, measured result, and any outstanding user input. Verify that files and links exist. Report authentic benchmark readiness separately from measured authentic accuracy. Tell the user when the current assignment is finished.

## Future suggestions — one approval per item

After the five-row report, ask whether the user wants to start **item 1**, then wait. Only implement a suggestion after explicit acceptance of that item. Once an approved item is implemented, tested and reported, ask about the next item and wait again. Approval of one item does not authorize subsequent items. The user can skip or reorder items.

1. **Multiple expenses per message (highest priority).** Use the 60,000 prepared multi-category records and their event spans. “Bought groceries, took a taxi, and purchased headphones” should return Food, Transport and Shopping as three purchases.
2. **Extract expense details.** Associate amount, currency, date and merchant with the correct purchase when present.
3. **Add authentic, reviewed training data.** Collect permissioned notes, especially Lebanese Arabic and naturally mixed Arabic–English. Keep the independent benchmark held out.
4. **Improve multilingual context.** Address purchasing a ceramic plate (Shopping) versus purchasing a plate of pasta (Food).
5. **Learn from corrections.** Capture user corrections, review labels and include approved examples in versioned retraining.
6. **Ask for clarification when uncertain.** Add a useful follow-up question for vague inputs. The current assignment delivers the review flag.
7. **Update deployment across the project.** Evaluate and promote the chosen model to standalone Unified and rebuild/verify Android. The earlier deployment updated the three-model comparison chat.
