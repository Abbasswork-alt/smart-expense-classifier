# Smart Expense Classifier / Violet — complete project handoff

## Work log

- **28 December 2026** — GitHub `main` was still at the review commit `52b2fbf`. Pushed the missing Studio redesign `41e9a28` and verified the remote branch. In a clean temporary copy of the published app and source files, Starlette TestClient found the new welcome screen and Shuffle button. Both scripts, CSS, receipt illustration, DM Sans and the models endpoint returned HTTP 200. Added instructions to `README.md` for updating an existing checkout and starting the full Studio on port 8544.

- **28 December 2026** — Prepared all remaining Studio, Streamlit and Expense Lab design changes, bundled artwork and font license, feedback documentation and dictation notes for commit on `main`. All 49 targeted Python tests and four Node tests passed, including the mixed speech test with Whisper installed. The local speech weights and private feedback database remain ignored by Git.

- **28 December 2026** — Saved the review site and cost calculator in `reports/deployment_review/` with its two measurement reports and replay scripts. Added a link and local serving instructions to `README.md`. Verified the local report links and four budget presets. The report runs in a browser without the Studio backend. Hosting it publicly remains a separate step.

- **28 December 2026** — Added an engineering review and interactive budget in `reports/deployment_review/index.html`, served locally on 127.0.0.1:8550. From the repo root ran `..\.venv\Scripts\python.exe -X utf8 -m reports.deployment_review.measure --wav tmp/voice-check-20261228/short.wav` and `..\.venv\Scripts\python.exe -X utf8 -m reports.deployment_review.check_review`. Saved results in `measurements.json` and `clarifications.json`. Current PE without Groq or personalization reached 479/560 v4 (4 corrections vs original, no regressions), macro-F1 0.8548 and 115/124 exact notes. The 0.75 threshold flags 123 notes including 56 errors. Text median 12.6 ms, warm mixed speech median 14.7 s on one 5.26 s synthetic clip, local peak process working set 881 MiB with speech. The live 8544 speech route took about 15 s. Checked four budget presets, store totals and mobile layout. Example monthly budgets for 30,000 notes with 20% voice are $48.15 with a proposed hosted speech API and $78.55 for self-hosted CPU speech. Next decisions are whether to persist expenses across devices and whether to trial external speech on consented recordings. No public deployment, retraining or production changes.

- **28 December 2026** — Restored **EN + عربي** dictation. Used the README speech setup with `..\.venv\Scripts\python.exe -m pip install faster-whisper==1.2.1` and `huggingface_hub.snapshot_download` for the four local files from `Systran/faster-whisper-small` (revision `536b0662742c02347bc0e980a01041f333bce120`). Verified the model.bin SHA-256 against the publisher. The weights under `models/speech/whisper-small/` stay local and are ignored by Git. No expense model changes. Both live menus (8543 and 8544) picked up Whisper on a fresh visit. Selected mixed in a new 8544 tab to preserve the prior chat. `python -m unittest -v tests.test_dictation` passed 4/4 and `node --test tests/voice_input.test.cjs tests/local_recorder.test.cjs` passed 3/3. Local scripts in `tmp/voice-check-20261228/` used Windows synthetic English with the published Piper ar_JO/kareem/medium speech sample. `check_composer.cjs` fed test audio through Studio’s recorder and composer with a simulated mic. `check_mixed.py 8544 8543` exercised the live API. On 8544 and 8543, both language orders worked with a pause, silence returned an empty draft, and a short mixed note preserved twenty dollars but rendered قوس قزح as قوس وقوزة. Physical mic, Lebanese pronunciation and continuous switching remain unverified.

- **28 December 2026** — Investigated microphone startup on Studio port 8544. A synthetic 16 kHz mono English WAV posted to `/api/dictate?language=en` returned HTTP 200 and “I bought a pizza for $20.00”. The open tab had populated its microphone selector after starting a recording and showed no current error. Windows allowed microphone access and the default Realtek input was unmuted at 27%. The parent `..\.venv` lacks `faster_whisper` and the local Whisper Small files are absent, so the server advertises only English. No physical audio was recorded or permissions changed. The reported startup issue remains unconfirmed. Try the Realtek Microphone Array and check the status below the composer.

- **28 December 2026** — Refreshed the shared Violet Studio interface in `app/violet_v3_web/` for desktop and Android WebView. Added a locally bundled DM Sans font, original receipt illustration, light/dark themes, sidebar and model picker, shuffled multilingual examples, simpler category confirmation, category bars, transitions and reduced-motion support. Updated the Streamlit and Expense Lab demos and aligned the feedback instructions. Verified both Studio ports in Chrome, 16 widths from 320 to 1536 px, real English and Arabic analysis with Groq off, CSV classification, totals, navigation, dialogs, theme and reduced motion. Used simulated label saves to check corrected totals. Node UI tests passed 4/4. Python attachment, conversation, Phase 1, feedback, dictation, clarification and Plus tests passed 48 with one optional Whisper test skipped. Streamlit returned Bills for an electricity payment. Expense Lab showed its unavailable state because `models/comparison_top3.joblib` is absent. Verified its charts with test responses. Physical Android and microphone testing remain open.

- 2026-12-27 — Prepared the current Studio, feedback, dictation, Android and evaluation changes for delivery to `origin/main`. Checked the configured remote, Git LFS tracking and the expense breakdown in the web workspace.

- 2026-12-27 — Checked Git status for push instructions. Local `main` was one commit ahead of its tracking ref with additional unstaged changes. Provided commands for pushing the existing commit and selectively staging the expense breakdown. No commit or push performed.

- 2026-12-27 — Checked `docs/feedback-learning.md` and the review handler in `app/violet_v3_web/workspace.js`. Confirmed that approving a structured category answer starts candidate training and comparison, while approved free-text notes await preparation. Live deployment is separate. Explanation only.

- 2026-12-27 — Fixed English and Arabic mixed-price attachment in `src/conversation.py` for additional purchase verbs, comma lists with a priced middle entry, and payments referring back to an item. Added 24 bilingual scenarios in `tests/test_attachment.py`, including all eight price-presence combinations per language, and verified each with both parsers. Restarted Studio on 8543 and 8544. All 12 live API checks passed across Purchase Ensemble and Plus. Full suite: 61/62 passed; the unrelated scenario audit still requires missing `data/unified_expenses.csv`.

- 2026-12-27 — Fixed quiet Arabic and pause-separated EN + Arabic dictation in app/speech.py. Mixed mode detects Arabic or English per phrase. workspace.js now explains when the mixed recorder is unavailable. Added coverage in tests/test_dictation.py and tests/voice_input.test.cjs. Four Python tests and both Node voice suites passed. Restarted ports 8543 and 8544 and verified both with synthesized Arabic coffee/$5, quiet Arabic book/$10, mixed “I bought coffee. بخمسة دولارات.” and an English control. At 0.1% of original amplitude the book recording still mistranscribed. Physical microphones, Lebanese accents and switches without a pause remain unverified.

- 2026-12-27 — Updated purchase boundaries and item extraction in `src/conversation.py` for sentence-initial “And” and shopping-for clauses. Added mixed-price, bundle and payment-detail regressions in `tests/test_conversation.py`. Verified the reported note on both live Studio APIs (8543/8544): pizza USD 5, coffee unpriced, books USD 30. All 17 conversation tests passed. Full suite: 59/60 passed; the scenario audit requires missing `data/unified_expenses.csv`.

- 2026-12-27 — Checked `app/feedback.py`, `app/violet_v3.py` and `app/learning_comparison.py` to explain personal category corrections and retraining from approved labels. Source review only. Live model promotion and purchase-splitting fixes remain separate work.

- 2026-12-27 — Reproduced the screenshot’s pizza, coffee and books note with `src/conversation.py`: coffee and books share one row and one category prompt. Checked `docs/feedback-learning.md` for submission and approval behavior. Explanation only. Separating the two purchases remains open.

- 2026-12-27 — Restored the missing adb reverse mapping on emulator-5554 for port 8544 and tapped Retry. Verified HTTP 200 on the host and Purchase ensemble, Groq, dictation and feedback controls in the emulator. Reapply the mapping after emulator restarts if needed.

- 2026-12-27 — Verified the full Violet web studio returned HTTP 200 on localhost:8544 for emulator-free use. Reviewed Android virtual-device storage relocation. No runtime changes or disk migration.

- 2026-12-27 — Made mobile/studio an Android Studio Gradle project and rebuilt Violet-8544.apk v1.3. StudioActivity enables origin-scoped mic permission, CSV open/save and Back navigation for the shared full studio. Updated the manifest, build script, web CSV download and README Android instructions. Verified offline Gradle build, APK signature, install/launch on a Pixel 7 emulator over adb reverse, recording through server transcription to a silent result, and a Groq-enabled Purchase Ensemble coffee note showing USD 5 and Food clarification. Voice, recorder, feedback UI checks and six feedback backend tests passed. Physical speech, CSV round trip and a device-specific feedback submission remain unverified. The previous packaged APK had a different signing key; use its original key to retain an existing installation.

- 2026-12-27 — Connected sub-75% category answers in Purchase Ensemble and Plus to structured pending review records in app/feedback.py, app/violet_v3.py and the web composer/review UI. Approval triggers app/learning_comparison.py to update a private copy of the Purchase Ensemble NB head with only this profile’s approved labels and compare both ensembles on disjoint v4 benchmark items. Added docs/feedback-learning.md usage and tests/test_feedback.py coverage. Verified full Edge flow on ports 8543 and 8544 with isolated test profiles: coffee grinder predicted Food at 63.21%, confirmed Shopping, approved, current and candidate each 478/560 (85.36%). Removed fixture rows and candidate files. Six feedback tests and JS checks passed. No genuine approved structured examples at verification time; real-user accuracy gains and promotion remain open.

- 2026-12-27 — Added /review on both Studio ports with browser-scoped pending, approved and rejected chat feedback, reversible decisions, and an approved_learning_notes SQLite view for offline training preparation. Updated app/feedback.py, app/violet_v3.py, web UI, docs/feedback-learning.md and tests/test_feedback.py. Verified in Edge on 8543 and 8544 from chat submission through approval, refresh and rejection. Removed synthetic test rows. Five Python feedback tests and the voice and feedback JavaScript checks passed. Training on approved material remains an offline step.

- 2026-12-27 — Added an opt-in feedback checkbox and feedback types under the Violet composer, a retry-safe SQLite learning_notes queue in app/feedback.py and app/violet_v3.py, and an offline accept-or-ask policy experiment in experiments/retrain_v2/feedback_policy.py. Setup in docs/feedback-learning.md. Restarted both local servers. Verified actual Edge submissions on 8543 and 8544, queue contents, no analyze request for checked text, automatic reset and subsequent Food prediction. Removed synthetic live test rows. Four Python feedback tests and existing JS checks passed. Verified policy reward math on fixture CSVs and overlapping-group rejection. Human review, real-data evaluation and live reward logging remain open.

- 2026-12-27 — Enabled live Groq assistance using the ignored project .env and cleared the credential from the working copy of .env.example. Tested Purchase Ensemble through /api/analyze on ports 8543 and 8544. Both used Groq for coffee and corrected “capuccino” to “cappuccino”, returning Food on all four requests. Rotate the previously exposed key and update .env.

- 2026-12-27 — Compared live ports 8543 and 8544 via /api/models and /api/analyze. Both returned Food for the same coffee note in Purchase Ensemble and Plus. Enabling Groq in Purchase Ensemble produced the same local-fallback notice on both. No runtime changes. Live Groq success remains unverified.

- 2026-12-27 — Installed faster-whisper 1.2.1 and verified the local Whisper Small weights. Updated English dictation context and isolated numeral handling in app/speech.py, and price-first comma handling in src/conversation.py. On ports 8543 and 8544 all three noisy synthetic recordings retained the full sentence and both item/price pairs (coffee $5/book $3, book $5/coffee $2, sandwich $8/bus ticket $2). Clean controls passed on 8543. Edge simulated microphone → editable draft → Analyze also passed for noisy coffee/book, and silence returned an empty draft. Fixtures and driver in tmp/voice-check-20261227/. The price-first recording was used to tune the prompt. Independent human speech and the user's microphone remain unverified.

- 2026-12-27 — Tested Groq assistance through POST /api/analyze on live Studio port 8543 and in-process via app/violet_v3.py. Both returned HTTP 200 and Food for “I paid $5 for coffee” with assistance off and on. With assistance on, both explicitly reported Groq unavailable and used original descriptions. app/grok_review.py returned the missing-configuration message in this checkout. Port 8545 was offline. No successful provider response verified; retest with active local credentials.

- 2026-12-27 — Diagnosed Groq assistance in app/grok_review.py and the Violet web UI. Reproduced the missing-configuration response locally: no project .env or shell GROQ_API_KEY. Plus disables Groq. The tracked .env.example contains a credential-shaped value; replace it with a placeholder and rotate the key if genuine. Live authentication remains unverified.

- 2026-12-27 — Checked the SQLite correction store in app/feedback.py and its API and prediction hooks in app/violet_v3.py. Confirmed the default private/feedback.sqlite3 file was absent in this checkout and VIOLET_FEEDBACK_DB can override it. Documentation review only. A running server’s database location was not verified.

- 2026-12-27 — Removed the low-score checkbox from app/violet_v3_web/index.html and made category confirmation automatic in workspace.js for Purchase Ensemble and Plus. Verified prompts at 74.99%, no score-triggered prompt at 75% or 75.01%, and preservation of existing clarification questions. Feedback and voice control tests passed. No remaining implementation work.

- 2026-12-27 — Reviewed feedback learning in app/feedback.py and hybrid_expense.py. Verified browser-specific correction reuse and a separate CSV queue of fallback predictions in source. Recommended separate opt-in for shared training, human label review and offline evaluation on independent notes. No training or runtime changes. Gains remain unmeasured.

- 2026-12-27 — Added standalone hybrid_expense.py with the seven labels from models/expense_classifier_final.joblib, a 0.85 raw-text router, validated Groq JSON fallback and a locked CSV review queue. Ignored queue files in .gitignore. Verified real local Food prediction at 0.9945, exact threshold routing, invalid response rejection and 16 concurrent mocked fallback writes. Live Groq behavior and the checkpoint’s training-row count remain unverified.

- 2026-12-27 — Assessed Grok API uses for Violet. Checked xAI’s Responses API documentation and confirmed the Purchase Ensemble baseline of 4,583/5,000 synthetic notes in reports/live_complex_5k/ranking.csv. Recommended offline error analysis and a selective fallback benchmark on independently labeled human notes. No API calls or runtime changes. Grok quality, cost and latency remain unmeasured.

- 2026-12-27 — Tested voice input and fixed app/windows_dictation.ps1 reading past a completed WAV, which discarded a valid transcript and caused HTTP 503. Verified real headless Edge MediaRecorder → local dictate endpoint → editable draft with synthesized microphone speech: “Coffee for five dollars” became “Coffee for $5.00”; Analyze enabled. Silence returned empty text; three Node checks and three Python dictation checks passed. Evidence in reports/voice_input_20261227/README.md and tmp/voice-check-20261227/. Studio left running on 8543. Physical microphone/human speech and Arabic browser recognition remain unverified; multilingual Whisper is not installed.

- 2026-12-27 — Ran fixed five-per-category diagnostic using experiments/retrain_v2/five_per_category.py: 35 assistant-authored single-expense notes, seven categories, two English/two Arabic/one mixed each. Reports in reports/five_per_category_20261227/ include all examples, 560 outcomes, per-category ranking, unavailable versions and checkpoint hashes. PE and Plus tied 35/35; Lebanon-v2 SVM/LR/RF/hard vote/soft vote tied 31/35; LightGBM/XGBoost 30, CatBoost 29, Gradient Boosting 28, NB 26, AdaBoost 25, Bagging 23; mixed app 22. Bilingual pilot 22/35 includes 13 dependency errors, not a clean accuracy result. Verified 16 entries × 35 cases, five per category and ranking sums. Restored encoder tokenizer from SHA-256-identical local source and downloaded the three missing Lebanon-v2 checkpoints; all 12 v2 classifiers ran. Older scaled-v1 checkpoints and several app dependencies remain LFS pointers or absent; broader fetch stalled and was stopped. No training, tuning or runtime source changes. Small authored diagnostic only; independent real-note evaluation and testing blocked versions remain open.

- 2026-12-27 — Compared Reem Osama's provided 13 November, 20 November and 11 December DOCX reports with current Violet source, handoff, reports/retrain_v2/plus/README.md and reports/live_complex_5k/ranking.csv. Extracted all three report bodies, including the open December file using shared read access. Violet has broader documented purchase parsing, clarification, voice and correction-memory work; Reem reports API-key security and spelling fallback. Her universal model and public deployment were still planned on 11 December. Different dates, test sets and report-only evidence prevent an accuracy or overall quality winner; recommend a shared independent benchmark. Review only, no runtime/model changes or new performance tests.

- 2026-12-27 — Recovered interrupted GitHub pull. Preserved partial checkout in external git-recovery-20261227 backup and existing stashes. Resolved documentation conflicts, retaining current instructions and archiving local handoff in docs/history/HANDOFF_LOCAL_20261209.md. Verified origin/main is an ancestor of HEAD, clean working tree, no conflict markers, and Python syntax in app/violet_v3.py and src/violet_v3_models.py. Original one-space Python edit remains in stash because restoring it would break syntax. Git LFS assets total about 1.27 GB; download is still in progress and stalling. All 543 backed-up paths exist in the updated checkout; backups and stashes retained.


- 2026-12-27 — Added browser-specific SQLite learning in app/feedback.py, app/violet_v3.py and app/violet_v3_web. Purchase Ensemble and Plus chat remember opt-in corrections and suggest similar labels. Updated README and .gitignore. Verified 14 Python tests including tests/test_feedback.py, Node feedback_controls and voice tests, and live save/replay/forget on port 8545 with a changed price. Shared weights unchanged. Browser walkthrough and accuracy on independent user notes remain open.

- 2026-12-26 — Built data/pe_item_pilot/{contrasts.psv,expanded.csv} and offline supplement via experiments/retrain_v2/{item_data,item_conversations}.py. Verified 11,588 unique rows, model reload and reports/item_data/ scores. V4 active/control/expanded 478/475/493 of 560. Synthetic complete notes improved from 4,583 to 4,607 of 5,000 across all languages. Live model unchanged. Review nine regressions and evaluate independent real notes before rollout.

- 2026-12-26 — Tested seven itemized modes on both live ports using the same 5,000 held-out synthetic conversation notes. Verified 70,000 scored responses, zero HTTP errors and identical predictions across ports. Purchase Ensemble led at 4,583/5,000 complete notes, followed by Plus at 4,543. Scripts and results in reports/live_complex_5k/. Independent real-note accuracy remains open.

- 2026-12-26 — Compared Hugging Face Transformers ASR and Whisper documentation with Violet’s recorder.js and app/speech.py. Violet already prepares 16 kHz mono audio. The last verified English path used Windows dictation. Multilingual transcription still needs testing. Review only.

- 2026-12-26 — Checked Git push setup. main tracks origin/main on Abbasswork-alt/smart-expense-classifier. Verified .env is ignored and reviewed pending source, model and Gradle changes. Provided staging and push instructions. Commit and push pending.

- 2026-12-26 — Fixed English dictation in the live Violet studio. The web recorder captures a selectable microphone and posts mono WAV to the local endpoint in app/violet_v3.py. app/speech.py and app/windows_dictation.ps1 transcribe it with the installed Windows recognizer. Verified twice in Edge on port 8543 with simulated microphone audio: “Coffee for five dollars” produced the editable draft “Coffee for $5.00”. Recorder and existing voice tests passed. Port 8544 also serves the updated configuration. Physical mic unverified. The optional multilingual Whisper download failed, so Arabic still uses browser dictation.

- 2026-12-25 — Tested app/violet_v3_web/workspace.js on live localhost:8543 in headless Edge with a synthesized expense supplied as fake microphone input. Recognition started, then reported no speech and left the draft empty. tests/voice_input.test.cjs passed with mocked transcripts. Physical microphone and normal browser-profile behavior remain unverified. No app changes.

- 2026-12-25 — Compared README.md and app/violet_v3.py with live ports 8543 and 8544. Both served the full studio marker and accepted purchases, Plus and Unified. Both returned Food, USD 5 for coffee. Live 8544 differs from its documented purchase-only setup; launch configuration remains unverified.

- 2026-12-25 — Reviewed reports/intelligence_v1/ranking.csv and reports/retrain_v2/comparison.csv. Plus led V1 (2,875/3,000), CatBoost led Lebanon v2 (73.01%). Verified port 8543 served the UI, listed 12 available candidates and returned Food, USD 5 for coffee in purchases and Plus. Voice tests passed. Python suite passed 48/49; the scenario audit needs data/unified_expenses.csv. Mobile build and independent real-note accuracy unverified.

- 2026-12-25 — Verified V1 run instructions and regenerated reports/intelligence_v1/ranking.csv and cases.csv from saved results via intelligence_report. Plus led at 95.83%. V1 remains offline, Plus is selectable in full web chat. No deployment changes.

- 2026-12-25 — Built offline Violet Intelligence V1 in experiments/retrain_v2/intelligence*.py and reports/intelligence_v1/. Two runs of eight approaches matched. Plus led ordered categories 2,875/3,000 vs PE 2,501. Router led complete notes 59/63 vs Plus and PE 58. Verified no normalized full-note matches in Lebanon v2 train/validation and unchanged PE/Plus model and source hashes. Synthetic evaluation only. Collect independent human notes and speech before deployment.

- 2026-12-25 — Strategy review of PE_HANDOFF.md, reports/pe_seven and reports/retrain_v2/plus/README.md. Recommended testing weighted PE and Plus against the default on independent typed and spoken notes, measuring whole-expense accuracy and corrections by language. No app changes. Real-note evaluation remains open.

- 2026-12-25 — Ran experiments/retrain_v2/seven.py and seven_rank.py on 46,376 reconstructed PE rows, verified NB feature counts and ranked 8,135 weight rows in reports/pe_seven/. LR/NB/MLP 50/20/30 and 60/20/20 tied at 528/560 v2+v3 and 483/560 v4 vs equal 521 and 478. No deployment changes. Validate on fresh notes.

- 2026-12-25 — Added optional local Violet Plus, three multilingual vocabulary files, src/plus_parser.py, src/violet_plus.py, shared features, API/web integration, five NN and twelve classifier/voting experiments, tests/test_violet_plus.py and evaluation scripts. Full details in reports/retrain_v2/plus/README.md. Final disjoint synthetic test sample: ordered categories 2,592/3,000 vs 2,505 active (Arabic 806 vs 825, mixed 866 vs 817). Authored complete-note challenge 48/49 vs 44/49. Verified 48 checkout tests plus one isolated legacy test with its historical fixture, JS syntax and voice tests. Keep default unchanged. Arabic regression, sub-90% category results and independent real-note evaluation remain open.

- 2026-12-25 — Checked Purchase Ensemble selection in experiments/retrain_v2/purchases.py and src/violet_v3_models.py against reports/retrain_v2/report.md. Replayed weighted_v4.py scoring in memory on 560 parsed notes. Equal 478, without Bayes 479, without LR 478, MLP alone 479, 40/15/45 blend 482. No model changes. Compare CatBoost and blends on fresh identical notes before choosing weights.

- 2026-12-25 — Added browser dictation (English and Lebanese Arabic) to Violet web chat in app/violet_v3_web/{index.html, workspace.css, workspace.js}. Editable drafts use Analyze as usual. Node syntax and tests/voice_input.test.cjs passed with simulated speech, permission denial, chat switching and edited submission. Verify live mic and language support in target browsers.

- 2026-12-25 — Checked reports/retrain_v2/comparison.csv, after/catboost.json and experiments/retrain_v2/train.py. CatBoost led all 12 Lebanon v2 candidates overall (284,720/390,000 validation purchases, 73.01% accuracy, 72.02% macro-F1) and in each language group. Purchase Ensemble MLP excluded. Review only, no test-set or deployment changes.

- 2026-12-25 — Fixed payment-only endings in src/conversation.py to retain purchase subjects. Added tests/test_conversation.py coverage. All 28 conversation, attachment and phase1 tests passed. Reran experiments/retrain_v2/weighted_v4.py into reports/pe_phase1/weighted_v4_parser.csv. Equal 478/560, experimental 40/15/45 voting 482/560 (+3 each). App still uses equal weights. Validate on independent notes.

- 2026-12-25 — Ran experiments/retrain_v2/weighted_v4.py and verified both votes via analyze on purchase_unseen_v4. LR/NB/MLP 40/15/45 scored 479/560 vs 475 equal (9 fixes, 5 regressions). Reviewed all 85 misses in reports/pe_phase1/weighted_v4.csv. 36 unanimous errors and some lost purchase context. App unchanged. Validate on fresh notes before deployment.

- 2026-12-25 — Reviewed PE_HANDOFF.md and prior model scores. Recommended checking parser errors and testing voting weights on separate validation data before a fresh evaluation. No model changes. Gains remain unverified.

- 2026-12-22 — Ran src/violet_v3_models.py analyze with each purchases.joblib classifier isolated in memory on data/benchmark/purchase_unseen_v4.txt. Correct English/Arabic out of 280 each were Logistic Regression 234/239 (84.46% overall), ComplementNB 217/235 (80.71%), MLP 232/244 (85.00%). Full ensemble 234/241 matched the saved 475/560 baseline (84.82%). No model changes or pending work.

- 2026-12-22 — Confirmed experiments/retrain_v2/purchases.py defines three classifiers and saves them with the vectorizer in models/retrain_v2/purchases.joblib. Verified the file exists. No follow-up needed.

- 2026-12-22 — Traced Purchase ensemble category scoring to experiments/retrain_v2/pe_phase1_audit.py. Verified reports/pe_phase1/baseline.json matches the current model hash and records 475/560 correct (84.82%) on purchase_unseen_v4. Reviewed saved results only. No pending changes.

- 2026-12-22 — Reviewed app/violet_v3.py and app/api.py. Prediction routes do not append expenses to CSV. V3 returns batch CSV content to the browser. No code changes or pending work.

- 2026-12-22 — Verified the Lebanon v2 CSV layout, tmp/retrain_v2 training files, and model saving in experiments/retrain_v2/{data,purchases}.py. Confirmed page-only chat history in app/violet_v3_web/workspace.js. Explanation only. No follow-up needed.

- 2026-12-22 — Compared experiments/retrain_v2/purchases.py sampling with reports/retrain_v2/counts.json. Current English/Arabic single-purchase filter admits 1.28M of 2.4M training notes before sampling. Exact 12k-per-language rationale undocumented. Full-data impact remains untested in this review.

- 2026-12-22 — Checked experiments/retrain_v2/purchases.py against models/retrain_v2/purchases.joblib. Confirmed 46,376 rows including repeats × 36,682 features (32,000 character and 4,682 word features), with 52 passes. No documented comparison establishing 32 hidden units as optimal found. Explanation only. No changes pending.

- 2026-12-22 — Explained Purchase Ensemble training and scoring in experiments/retrain_v2/purchases.py and src/violet_v3_models.py. Verified models/retrain_v2/purchases.joblib has a 36,682 → 32 → 7 MLP trained for 52 epochs. Tested pizza (Food, 99.66% NN and 96.35% ensemble). Explanation only. No follow-up needed.

- 2026-12-22 — Added lesson_2.py to demonstrate all 12 functions in src/conversation.py. Ran the script and all 15 conversation tests passed. No parser changes. The ticket example correctly totals $24 but retains “for each” in model_text.

- 2026-12-22 — Added VIOLET_WALKTHROUGH.md with the purchase flow, Groq, spelling, training, score calculations and review behavior. Verified 34 link targets and both demo notes against the saved checkpoint locally. No runtime changes or live Groq call. Fresh independent validation remains open.

- 2026-12-22 — Updated src/conversation.py to apply the stated price to each item in “paid 10 for both X and Y” and recognize “payed” and “coffe”. Added tests/test_purchase_clarification.py coverage. All 19 purchase clarification and conversation tests passed. Verified coffee 10 Food and doctor 10 Health via local API on port 8545 without Groq. Existing servers on 8543 and 8544 may need a restart.

- 2026-12-22 — Added Groq typed replies to the مسخن meaning question in app/grok_review.py, app/violet_v3.py, src/violet_v3_models.py and the studio workspace.js. Live API tests resolved English, Arabic and mixed replies and left “Not sure” unresolved. Headless Edge confirmed both buttons with Groq off and a mixed typed reply with Groq on, preserving 14 USD. Added endpoint regression coverage in tests/test_purchase_clarification.py. Tested a fresh local server; existing studio process reload unverified.

- 2026-12-22 — Moved Sum expenses into sidebar navigation and added per-currency category tables with totals in app/violet_v3_web/{index.html,workspace.js,workspace.css}. Tested in headless Edge against purchase_app. Health 25 + Food 8 gave USD 33, deleting Food gave 25. Verified multi-item decimals, separate LBP, missing amounts and empty new chat via mobile drawer. No pending fixes.

- 2026-12-22 — Added the Sum expenses control to app/violet_v3_web/index.html and workspace.js. Current-chat Purchase ensemble amounts are grouped by confirmed or predicted category, with a total per currency and a count of missing amounts. Verified JS syntax and exercised aggregation with two currencies, a corrected category and a missing amount. Browser interaction remains unverified.

- 2026-12-22 — Added per-item clarification for bare مسخن in src/violet_v3_models.py and meaning buttons plus optional below-75% score prompts in app/violet_v3_web/{index.html,workspace.js}. Verified both answers, preserved 14 USD, clear coffee and opt-in threshold in headless Edge on a temporary local server. Both API regression tests in tests/test_purchase_clarification.py and all 24 novel notes passed (23 direct answers, one question). No free-text answer interpretation; existing running studio reload unverified.

- 2026-12-22 — Evaluated 24 authored novel English, Arabic and mixed notes (data/purchase_novel_notes.tsv, reports/purchase_novel_notes.csv, experiments/retrain_v2/novel_note_check.py). Target tokens absent from catalog. Baseline 17/24; two development item fixes gave 12/12 development and 7/12 untouched holdout. Added four reviewed holdout fixes to the alias builder and generated data/purchase_aliases.json; replay 23/24. Ambiguous مسخن remains unresolved. Verified 2,499 catalog labels, identical scores on extracted items from 1,852 previous notes and exact rows on 16 spelling cases. Fresh validation after final tuning remains open.

- 2026-12-22 — Screened 2,499 catalog and spelling-pilot item forms. Added reproducible builder experiments/retrain_v2/purchase_aliases.py, exact-item aliases in data/purchase_aliases.json and shared inference in src/violet_v3_models.py. All catalog predictions now match their labels (79 raw checkpoint mismatches, including previously fixed shirt). Verified unchanged category outputs on 1,852 benchmark/development notes and 16/16 exact spelling-pilot notes with and without spelling correction. Results in reports/purchase_vocabulary.csv and reports/local_spelling_pilot.csv. Wider unseen wording and live service reload remain unverified.

- 2026-12-22 — Traced Purchase ensemble text input, item extraction, score averaging and review output in src/violet_v3_models.py and checked the three classifiers in experiments/retrain_v2/purchases.py. Explanation only, verified by source inspection. No pending changes.

- 2026-12-22 — Traced “a shirt” to LR/MLP favoring Other while “a shrit” weakly favors Shopping. Updated shared Purchase Ensemble scoring in src/violet_v3_models.py to supply garment context only for standalone shirt/a shirt/the shirt. Compared old/new category outputs on extracted items from 1,680 category, 124 complete and 48 development notes: no changes. Verified shirt repair, typo and multi-item behavior. Refreshed reports/local_spelling_pilot.csv: 15/16 raw, 16/16 with experimental spelling. Running web service reload and wider real-user validation remain unverified.

- 2026-12-22 — Added src/purchase_spelling.py and experiments/retrain_v2/local_spelling.py. Ran the deployed Purchase Ensemble checkpoint locally on 16 authored English, Arabic and mixed notes before/after dictionary correction (reports/local_spelling_pilot.csv). Exact rows fell from 14/16 to 13/16: coffee fixed once, shirt regressed twice; one merchant name rewritten. Kept pilot outside the default pipeline. Broader independent evaluation and name protection remain open.

- 2026-12-22 — Reviewed app/violet_v3.py and reports/retrain_v2/spelling_scorecard/{scores,pairs}.csv. Studio review is opt-in and the scorecard measures classification under text edits. One inspected clean/typo pair is reversed. Audit pair direction before using these data to evaluate correction or select a fallback threshold.

- 2026-12-22 — Prioritized gaps against Reem’s weekly reports after reviewing README.md, app routes, spelling artifacts, and earlier audit entries. First address cash/change extraction and clarification on ambiguous notes, then evaluate on independent multilingual examples. Voice/mobile parity, automatic spelling and fallback, and hosted delivery remain follow-up areas. Evaluation only.

- 2026-12-22 — Built and signature-verified `mobile/studio/Violet-8544.apk` from the Android client in `mobile/studio`. It opens the live Purchase Ensemble over USB via `adb reverse tcp:8544 tcp:8544`. Updated `app/grok_review.py`, `app/violet_v3.py`, `src/violet_v3_models.py`, and the web controls to simplify extracted item text before category prediction, preserving original amounts and using original text on provider failure. Restarted 8544 and verified live “7 USD for a cofee” → “a coffee”, Food, 7 USD. No Android device attached for installation or launch testing.

- 2026-12-22 — Compared Reem Osama’s 11 and 18 December reports with README.md, the scaled comparison results, mobile project and existing handoff. Both projects cover multilingual expenses. Reem reports a universal model and hosted delivery, while Violet documents a 12-model benchmark and a local purchase ensemble. Different evaluation sets and metrics prevent a performance ranking. No shared benchmark or live deployment check was performed.

- 2026-12-22 — Reproduced the Groq 403 in Chrome, restarted the local Violet server on port 8544 to load `app/grok_review.py`, and refreshed. Verified the browser displayed a live Groq review for one coffee at 7 USD. Browser verification complete.

- 2026-12-22 — Updated `app/grok_review.py` to identify the expense app in Groq requests and report provider-specific 403 details. Verified a live review of a synthetic 5 USD coffee expense with the configured model. Browser retry remains unverified.

### 22 December 2026 — Live Groq review test

Restarted the purchase studio on 8544 and confirmed the Groq checkbox is served. A synthetic note reached the review path, but Groq returned HTTP 403 with edge error 1010. No Groq interpretation was received. Local rows had correct sandwich and shirt amounts but treated cash tendered and change as purchases. Provider access and local cash handling remain open.

### 22 December 2026 — Project-local Groq configuration

Created ignored .env and shareable .env.example, removed embedded credential from app/grok_review.py, switched the review endpoint and studio wording to Groq, and updated README.md. Verified missing-key handling, a mocked project-config request and JavaScript syntax. Rotate the exposed key, populate .env and test live.

### 22 December 2026 — Provider configuration review

Found an embedded Groq credential and incorrect environment lookups in app/grok_review.py. A dummy configuration reproduced the setup error without a network call. The studio and server target xAI. Rotate the exposed key and align provider, model and configuration before live testing.

### 21 December 2026 — Optional Grok review

Added per-note xAI review in app/grok_review.py, the Violet v3 endpoint and studio composer. README.md covers server configuration. Checked JavaScript syntax and the missing-configuration response. Live model verification requires a configured account.


### 21 December 2026 — Shared studio design on port 8544

The dedicated app in app/violet_v3.py now serves the Violet studio template and assets from app/violet_v3_web, with the standby switch hidden and disabled. Restarted port 8544 and verified its studio markup, stylesheet, and a $12 Food result.

### 21 December 2026 — Dedicated Purchase Ensemble service

Use http://127.0.0.1:8544 for everyday model work. README.md documents the startup command. app/violet_v3.py serves the dedicated app and app/violet_v3_web/purchases.html provides its input form. Verified the live page, a $12 Food prediction, and rejection of other modes on note and batch endpoints. The earlier benchmark measured 475/560 correct categories and 115/124 complete notes. Refund and change handling still needs work. Continue updating this log automatically under AGENTS.md.

- **21 December 2026 — Repository handoff.** Resume with Purchase ensemble active in Violet (475/560 category, 115/124 complete notes). The separate [pilot checkpoint](models/pe_item_pilot/purchases.joblib) scored 477/560 and tied the active model on the 48 authored development notes. See the [paired results](reports/pe_item_pilot/summary.json) and [collection kit](reports/pe_phase2/README.md). Next steps are to recover the original training samples and collect independent development notes before evaluating a full refit. The six paid-plus-free cases pass with the parser fix. The falafel unit total and missing dataset-audit fixture remain open.

- **21 December 2026** — Ran `..\.venv\Scripts\python.exe -m experiments.retrain_v2.pe_item_pilot`. Created 81 assistant-authored training notes (27 families) and 48 separately authored development notes (16 disjoint families), in English, Lebanese Arabic and mixed. Screened against prior purchase benchmarks and excluded overlapping families. The original prepared English/Arabic sample files are absent, so this offline candidate updated only ComplementNB, with weight three per example, keeping features, other heads, parser and blend frozen. The deployed checkpoint hash was verified unchanged. [Scores and hashes](reports/pe_item_pilot/summary.json): 477/560 on v4 versus 475 (+2 English corrections, zero losses), 115/124 exact for both, 42/48 development for both. Shopping 5/9 in development; goods near leisure or food contexts remain a weakness. All 27 targeted tests passed. Candidate saved separately under `models/pe_item_pilot/`. Keep current default. Next experiment: recover the original training sample and test a data-only refit of all heads, with separately collected evaluation notes before promotion.

- **21 December 2026** — Updated `src/conversation.py` to separate an explicitly free trailing item from a preceding paid purchase at a weak clause boundary. Added attachment and wholly free regressions in `tests/test_attachment.py`. All six paired probes now preserve their paid-only row, including English, Arabic and mixed inputs; all free-only controls remain empty. Checked all 24 variants and 18 default API requests ([after traces](reports/pe_phase2/authored_probes/paid_free_pairs_after.json)). Exact complete notes in the 15 authored probes rose from 9 to 10. V4 remained 475/560 and complete-note sets 115/124. Targeted attachment/conversation/phase1 tests passed. Full unittest discovery: 39/40; the dataset audit lacks `data/unified_expenses.csv` and the archived entry could not be restored. Falafel wrap unit-price handling remains open. No retraining.

- **21 December 2026** — Ran `..\.venv\Scripts\python.exe -m experiments.retrain_v2.paid_free_probe` on six authored English, Lebanese Arabic and mixed pairs with two controls each. Paid-only produced one row in 6/6 (5/6 exact). Appending a free item with a natural conjunction dropped the paid row in 6/6: each whole clause was marked no_spend and discarded before classification. Semicolon separation restored the paid-only output in 6/6; free-only returned zero in 6/6. Falafel's missing price also occurs on the paid-only input. [Per-note outputs and traces](reports/pe_phase2/authored_probes/paid_free_pairs.json). Next suggested parser experiment: restrict a trailing free-item cue to its own item while checking free purchases still return zero.

- **21 December 2026** — Saved 15 assistant-authored complex probes and ordered gold rows before inference in [authored_probes](reports/pe_phase2/authored_probes/cases.jsonl). Ran `src.violet_v3_models.analyze(note, "purchases")` locally with one math thread. Exact matches: English 2/5, Lebanese Arabic 2/5, mixed 5/5. All five shuffled warm replays agreed per case; first call 1.075 s, warm median 6.61 ms and p95 13.18 ms. [Results](reports/pe_phase2/authored_probes/results.json) include each timing and output. Free or third-party clauses alongside real spending, unit totals, price corrections and distracting context merit follow-up. Kept these cases separate from independent collection.

- **21 December 2026** — Prepared the [PE Phase 2 evaluation kit](reports/pe_phase2/README.md) with intake and independent-review CSV templates, ordered gold-label rules, family-level split and overlap checks, and blind-set custody. Proposed 120 development and 120 blind notes across English, Lebanese Arabic and mixed. First milestone is 15 independently contributed development notes. Collection, human adjudication and snapshot freezing are pending. No inference, retraining or model replacement in this phase.

- **21 December 2026** — Completed PE Phase 1 with `..\.venv\Scripts\python.exe -m experiments.retrain_v2.pe_phase1_audit`. Reproduced 475/560 v4 category hits and 115/124 exact complete notes. Reviewed all 85 misses: 47 still wrong on the selected item phrase, 34 corrected by removing surrounding wording, 3 lost purchase wording, 1 ambiguous. All nine complete-note misses matched the ordered monetary values. See [Phase 1 review](reports/pe_phase1/README.md), its row-level CSV and checkpoint/input hashes. Next decision: approve Phase 2 evaluation preparation. Recommended future experiment is a training-data-only candidate focused first on Shopping and Entertainment. Training and promotion require separate approval.

- **21 December 2026** — Violet v3 now shows only Purchase ensemble in the chat picker by default. “Enable standby models for this session” restores the other choices. Turning it off returns the composer to PE. Updated `app/violet_v3_web/index.html` and `workspace.js`. Checked default, enable, select and disable behavior in a JavaScript DOM harness. All 25 targeted parser tests passed. Replayed all 560 v4 notes through `analyze` in purchases mode: English 234/280, Arabic 241/280, exactly one row for every note. Largest miss counts were Shopping (19) and Entertainment (16). No retraining. Next, diagnose category errors and prepare independently labeled development and blind evaluation sets before selecting changes.

- **21 December 2026** — Reviewed the handoffs and confirmed that the Violet v3 API and web chat default to Purchase ensemble. Reran `tests.test_attachment`, `tests.test_conversation`, and `tests.test_phase1` with the parent-directory virtual environment. All 25 tests passed. The next evaluation remains fresh, independently labeled short notes.

- **21 December 2026** — Established the ongoing handoff rule in `AGENTS.md`. Continue with Purchase ensemble as the default. On 560 labeled notes PE classified 475 correctly versus 420 for Encoder + NN + Unified. On 124 complete notes the modes matched 115 and 110 respectively. The Arabic cinema fixes passed the 25 targeted tests and all ten live examples matched expectations. See [PE handoff](PE_HANDOFF.md) for the parser changes, benchmark method, run command, and next steps.

## Historical snapshot

**Snapshot: 9 December 2026, Asia/Beirut.** This is the current handoff for another device or developer. It covers the original assignment, each development phase, current models and interfaces, data, experiments, Android, verification, unresolved issues, and how to continue. Use [DEVICE_SETUP.md](DEVICE_SETUP.md) for the installation sequence.

Repository: [Abbasswork-alt/smart-expense-classifier](https://github.com/Abbasswork-alt/smart-expense-classifier), branch `main`. The requested **“mix model update”** is published as commit `effe59c4348656aa4889e8956ecc32dd03d565e3`, verified against GitHub on 9 December. The user chose to **keep this new handoff local**: the subsequent documentation commit and transfer inventory are not published. Copy the full device ZIP to bring them across. A Git-only clone contains the project update and its earlier documentation. Verify the remote revision with `git ls-remote origin refs/heads/main`.

The chronology was reconstructed from Git, saved notebooks/reports, previous handoffs, and the project's earlier chats. Some intermediate work is grouped into phases because it was not committed separately. Dates on Git commits and dated reports are evidence; historical scores are identified by their actual model and data. A dated report can contain an old next-step statement that later work superseded.

## 1. Current state before changing anything

The task is expense text classification into **Bills, Entertainment, Food, Health, Other, Shopping, Transport**. Inputs can be English, Arabic, or mixed Arabic–English. Violet also offers an experimental pipeline for splitting a message into purchases and classifying each purchase.

| Interface / mode | Actual model and behavior | Main code / artifact |
|---|---|---|
| Violet Multiple Unified | Rule/connector splitter, then existing standalone Unified on each segment in order | `src/violet_v3_models.py`, `models/unified.joblib` |
| Violet Unified, Streamlit Unified, basic prediction API | Word/character TF-IDF + Logistic Regression | `src/language_predict.py`, `src/unified_review.py`, `models/unified.joblib` |
| Violet Top 3, comparison chat | Expanded-data Linear SVM, Logistic Regression, Voting (Hard), in validation rank order | `src/model_comparison.py`, `models/comparison_top3.joblib` |
| Violet All 12 models | Twelve saved candidates and shared fitted features | `models/scaled_v1_candidates/` |
| English specialist | Classical calibrated SVM; ordinary notes blend classical and frozen MiniLM semantic probabilities | `src/predict.py`, `src/semantic_encoder.py` |
| Arabic specialist | Calibrated Linear SVM, word/character features | `models/arabic.joblib` |
| Mixed specialist | Word/character TF-IDF + Logistic Regression | `models/mixed.joblib` |
| Flutter Android 1.1.0+2 | Standalone Unified exported to TFLite, with Dart text features; offline and one label per input | `mobile/assets/unified.tflite`, `mobile/assets/unified_features.json` |

**Multiple Unified and Android do not automatically use the top-ranked comparison SVM.** The 1 December deployment replaced the comparison bundle; it preserved standalone Unified and Android. Ranking measured validation classification quality, not latency, RAM, size, or mobile compatibility. Reusing Unified for the splitter was an implementation choice, not evidence that it is the best possible segment classifier.

The latest audits generated diagnostic copies and recommendations without repairing production code or replacing production weights. This delivery task documents and packages the state; it does not retrain or implement the audit backlog.

## 2. Development history, in order

### Step 1 — Understand the internship assignment

The brief asked for a seven-category supervised expense classifier: exploratory analysis, preprocessing, TF-IDF/Logistic Regression baseline, at least two additional models, tuning, accuracy/precision/recall/F1, confusion matrix, saved model, prediction function, and Streamlit demonstration. Submission also included a 2–4 page report and a 5–10 minute presentation. Explanation, multilingual support, and a transformer comparison were pursued as additional work. The preserved brief summary does not specify a numerical passing accuracy.

The original PDF was referenced on an earlier device as `C:\Users\user\Downloads\AI & machineLearning-internTask.pdf`; that external file is not supplied in this repository. Keep it separately if the exact assignment is needed. The user's later aspiration of 90–95% on everyday expenses is not a verified production score.

### Step 2 — Create the environment and Git repository, 13–14 November

Created `data/`, `notebooks/`, `src/`, `models/`, `app/`, and `.venv`. Installed pandas, NumPy, scikit-learn, Matplotlib, Seaborn, JupyterLab, Streamlit, and joblib. Retried an initial package-download timeout with longer timeout/retries. Checked imports and dependencies, then recorded versions in `requirements.txt`.

Initialized Git and `.gitignore` to exclude environments, caches, editor files, and local secrets. An ownership warning caused by different Windows accounts was resolved by trusting the specific checkout path. That machine-specific exception should not normally be needed for a new clone owned by the new user. First commit: `afa0020`, **Set up project environment and dependencies**, 14 November.

### Step 3 — Define categories and labeling policy, 14 November

Recorded [labeling_rules.md](labeling_rules.md), commit `787f555`, **Define expense categories and labeling rules**. Classify what was purchased rather than the store/location: airport parking → Transport, airport meal → Food, appliance → Shopping, Netflix → Entertainment, internet subscription → Bills, unspecified payment → Other.

The original whole-message rule for several categories without a main purpose was Other. The later extraction task returns several purchases. Audit A20 identifies this policy conflict; whole-message labels and per-purchase labels need an explicit distinction.

### Step 4 — Inspect and prepare synthetic bank data

Loaded **68,000 synthetic transactions** from `data/raw/transactions-synthetic.csv` in `01_data_inspection.ipynb`. Inspected schema, missing values, duplicates, category counts, description lengths, and common words. Excluded income, transfers, and non-debit records. Mapped source categories and applied purpose rules to Travel and Subscription descriptions.

Preparation produced **38,314 labeled expenses** in `data/raw/processed/expenses_labeled_v1.csv`. An early 12-label taxonomy was reduced to the required seven labels by folding extra labels into Other. Later normalized-description conflict removal left **38,215 usable bank rows** in the common training workflow. These are different filtering stages. Preserve the raw CSV.

### Step 5 — Train the original English models

Built the English pipeline in `notebooks/02_final_project.ipynb.ipynb` — the doubled extension is intentional historical naming. Compared Logistic Regression, Naive Bayes, and Linear SVM on TF-IDF text. Selected/tuned SVM with GridSearchCV, calibrated confidence, and evaluated accuracy, precision, recall, F1, and a confusion matrix.

Saved `models/expense_classifier.joblib` and `models/expense_classifier_final.joblib`; added reusable prediction and a Streamlit demo. Commit `ad34a55`, **Add expense classifier models, notebooks, and Streamlit demo**, dated 21 November, records the initial delivery. Earlier summaries quote about **99.18% test accuracy / 0.990 macro-F1** on synthetic bank data. Those historical results do not describe today's entire served application.

### Step 6 — Clean notebooks, improve the demo, and connect GitHub

Around 19–21 November, removed repeated notebook cells and separated model loading into `notebooks/03_model_recovery.ipynb`. Added violet/yellow/blue styling and 20 selectable examples across the categories. Checked interface interactions and data splits; styling work did not retrain the model.

Connected `origin` to `https://github.com/Abbasswork-alt/smart-expense-classifier.git`. An early repository-not-found error required checking URL, repository existence, and account access. Old references to notebook backups describe earlier local work; a separate backup directory is not present in this snapshot.

### Step 7 — Diagnose everyday failures and repair labels, around 23–24 November

The original diagnostic got only **12/28 newly authored everyday probes** correct despite the high bank score. All **47 airport-parking** examples were labeled Other. The original cleaner discarded Arabic letters, and punctuation alone could receive a normal category. Evidence: `reports/classifier_audit.pdf`.

A demo screenshot also exposed an example-selector mismatch: “Uber ride to airport” was selected while “ride” remained in the input box. The complete phrase itself also failed in the original model. Both interface state and model quality required attention.

Fixed the Travel labeling rule, regenerated the processed bank CSV, and preserved raw input. Added **343 authored English everyday notes: 252 train / 35 validation / 56 test**. `src/dataset.py` groups bank rows by normalized description, excludes label conflicts, and preserves authored partitions. Known related notes must stay in one partition.

### Step 8 — Add semantic understanding to the English path

Compared a frozen multilingual MiniLM encoder plus fitted classifier with classical features. A head trained on everyday training notes performed better for those notes than one trained on bank-dominated examples. The English serving path now averages semantic/classical probabilities on ordinary notes; marked debit/credit statements use the classical path.

Encoder: quantized ONNX `Xenova/paraphrase-multilingual-MiniLM-L12-v2`. Fitted head: `models/semantic_encoder/english_notes_head.joblib`. The two large assets are Git-ignored; `models/semantic_encoder/restore.ps1` downloads them and validates expected SHA-256 hashes. Their current exact copies are in the transfer ZIP.

Word-removal score changes explain the blended result. A no-recognized-classical-feature guard remains. See `src/predict.py`, `src/semantic_encoder.py`, `experiments/semantic_comparison.py`. Classical notebook metrics omit the served blend; audit A27 remains open.

### Step 9 — Add Unicode preprocessing, Arabic, and mixed text

Changed cleaning to retain Unicode letters, normalize NFC, and remove optional Arabic vowel marks and elongation. Arabic data: **2,128 rows = 2,016 train + 56 validation + 56 test**. Training includes 315 authored scenario families with variants; `data/arabic_expense_sources.csv` tracks translations/terminology provenance. Word plus character TF-IDF outperformed the initial word-only alternative.

Arabic specialist: calibrated Linear SVM, word weight 0.5, character weight 1, C=2. The tested Arabic transformer alternative performed worse on validation. Mixed specialist: **126 rows = 84 / 21 / 21**, word/character TF-IDF + LR. It was selected after earlier test inspection; reserve a fresh holdout before a final mixed benchmark claim.

Added English, العربية, and Arabic + English demo pages, examples, confidence, and explanation. `src/language_predict.py` routes modes. All 26 suggestions were exercised after the update. Stale Streamlit imports previously produced import and no-feature errors, establishing the need to restart the real server after updates.

`experiments/train_language_models.py` overwrites **both** Arabic and mixed models. Running the app/mobile does not require rerunning it. Commit `c073f90`, **Update smart expense classifier model**, 24 November, records this period. The previously edited 26 November handoff is archived at [docs/history/HANDOFF_20261126.md](docs/history/HANDOFF_20261126.md).

### Step 10 — Train standalone Unified, by 26 November

Combined usable bank data, English everyday, Arabic, mixed, and both languages of the 56-pair training supplement into `data/unified_expenses.csv`: **40,924 rows**, split **25,152 train / 8,044 validation / 7,728 test**. Preserved partitions, normalized bank groups, and known translation/paraphrase families. Same-split bank repeats remain and affect weighting.

`experiments/train_unified.py` builds word 1–2-gram and `char_wb` 3–5-gram TF-IDF features, then LR with SAGA. Tried C=2 and C=8, selecting **C=8** by mean validation macro-F1 across bank, English everyday, Arabic, and mixed, giving each source equal weight. Fit features on train, select on validation, report selected test results.

Saved `models/unified.joblib` and `reports/unified_metrics.json`. This became default Streamlit and mobile inference. One multilingual classifier accepts all supported languages without a separate language detector.

### Step 11 — Export and test offline Android, by 26 November

Early mobile work used the Arabic specialist. Android **1.1.0+2** switched to Unified. The export script still has its historical name `mobile/export_arabic.py`; use `--model unified`. Dart's `ArabicFeatures` class also retains its name while encoding current multilingual features.

Export creates paired `unified.tflite` and `unified_features.json` containing the vocabulary/IDF settings and class order. Dart reproduces features; TFLite scores float32 input. The loader verifies tensor shapes/types; blank or unrecognized descriptions are rejected. Mobile inference runs locally and does not call the Python backend.

The original scorer-export check covered **7,728 held-out descriptions plus a bill example** with maximum probability difference approximately **0.000000775**. Offline emulator integration and a release cold launch passed. Known outputs: “paid the electricity bill” → Bills 86.7%; “دفعت فاتورة الإنترنت” → Bills 99.9%; “طلبت pizza للبيت” → Food 88.2%.

Verified tooling: Flutter **3.29.2**, Dart **3.7.2**; minimum Android **API 26 / Android 8.0**. Current source pins AGP 8.9.1, Gradle 8.13, Kotlin plugin 1.8.22, `tflite_flutter` 0.11.0. Added TensorFlow Lite GPU Java API because the plugin bundled its delegate without that API. Release signing remains debug/development signing.

An earlier build moved to `D:\ExpenseMobileBuild-20261126` for space and used SDK/NDK on D:. Those are machine-specific workarounds, not required paths. Recreate local SDK/Flutter configuration on the new device. Later Unicode probes qualify the original ordinary-input parity result; see Step 17/A04.

### Step 12 — Build the original 12-model comparison, late November

Created notebook 04, shared comparison scoring, and a separate web frontend. Trained Logistic Regression, Naive Bayes, calibrated Linear SVM, Random Forest, Gradient Boosting, AdaBoost, Bagging, Soft Voting, Hard Voting, XGBoost, LightGBM, and CatBoost on legacy unified data.

Ranked by unweighted mean source validation macro-F1. Saved a top-three bundle with `features`, decoded `classes`, and `models` in rank order. Integer classifier IDs index `classes`; model-specific reducers belong inside fitted pipelines.

`app/comparison.py` and `app/comparison_web/` display three replies and seven-category score graphs. Hard Voting displays **vote share**, not calibrated probability. Supporting words measure predicted-score reduction after removing a word; some models have no individually positive word. `COMPARISON_HANDOFF.md` contains historical intermediate assignments; notebook 04 preserves the original experiment. Later root metrics/bundle describe the expanded run.

### Step 13 — Generate 300,000 multilingual scenarios, 1 December

Built a procedural release from **168 curated purchase meanings**, synonyms, narratives, contexts/payment notes, spelling variation, and controlled typos. Generated **100,000 Arabic + 100,000 English + 100,000 mixed** descriptions, each exceeding five whitespace-separated words. All are synthetic, not collected social-media posts or verified real purchases.

There are **240,000 single-category** records and **60,000 multi-purchase** records with two to four distinct categories. Canonical JSONL preserves event category, subcategory, concept, original/canonical text, and exact spans. Offsets use zero-based Unicode code points, end-exclusive: `description[start:end] == event.text`. Future JavaScript consumers must account for UTF-16 offsets when needed.

Each language uses **80,000 train / 10,000 validation / 10,000 test**. Concepts, translations/synonyms, context families, and narrative frames stay within a partition. `parallel_id` links languages of a latent purchase plan. Seed **20261201**; 11,818 duplicate renderings rejected. Shared generator/language structure still limits semantic independence.

`data/scaled/v1/` holds canonical JSONL, three language CSVs, single-category CSV, training export, preview, catalog snapshot, schema, references, manifest, card, and quality report. `training_unified.csv` combines 240,000 generated single-category rows with 40,924 legacy rows: **280,924 total**. Multi-category `target_category` is intentionally blank; do not relabel those rows Other or feed them to the one-label trainer.

Created full-release and three-CSV-only ZIPs under `data/scaled/`. Git preserves code/catalog/metadata; large generated files remain ignored and are supplied in the device archive. Research references informed broad spending/language coverage; they are not provenance for fictional events or independently reviewed labels.

### Step 14 — Retrain and deploy the expanded comparison, 1 December

Executed notebook 05 using **217,152 train / 32,044 validation / 31,728 test** rows. Excluded the 60,000 multi-category scenarios. TF-IDF caps: 60,000 word / 90,000 character features; actual fitted total **128,173**. Tree candidates retain 1,500 training-selected features; Gradient Boosting uses 400 features and 60 depth-2 stages. This compares specified configurations, not exhaustive tuning.

Selection: mean source validation macro-F1; ties by overall macro-F1, then model name. Saved 12 checkpoints/shared features in `models/scaled_v1_candidates/`, selected bundle in `models/comparison_top3_scaled_v1.joblib`, and detailed metrics in `reports/scaled_v1_comparison/`.

| Rank | Candidate | Mean source validation macro-F1 |
|---:|---|---:|
| 1 | Linear SVM | 92.88% |
| 2 | Logistic Regression | 92.75% |
| 3 | Voting (Hard) | 92.74% |
| 4 | Voting (Soft) | 88.53% |
| 5 | Naive Bayes | 80.38% |
| 6 | Random Forest | 67.97% |
| 7 | LightGBM | 67.94% |
| 8 | XGBoost | 66.45% |
| 9 | CatBoost | 54.29% |
| 10 | Gradient Boosting | 49.72% |
| 11 | Bagging | 40.87% |
| 12 | AdaBoost | 34.88% |

Verified checkpoints/reload and atomically deployed the new top-three bundle to `models/comparison_top3.joblib`. Backups remain in `models/archive/pre_scaled_v1/`. Live port 8520 passed multilingual predictions, score/supporting-word parity, invalid-input recovery, and reload verification. Candidate preview supports port 8521.

New SVM improved expanded validation mean source macro-F1 from the old best's **83.27% to 92.88%**, about **9.60 percentage points**. It regressed on original English test notes: **51/56** versus old **53/56**. Expanded LR/Hard Voting retained 53/56. SVM still called an English ceramic plate bought in a supermarket Food; Arabic/mixed versions were Shopping. These limitations are recorded in the deployment review and probe files.

Standalone Unified and Android were preserved. A discussed command for a separate expanded Unified candidate was not evidence of deploying it. `deployment_review.json` records both standalone/mobile replacement flags as false.

### Step 15 — Complete five audit workflows, 6 December

1. **Batch CSV:** upload UTF-8 CSV, select any description column, preview/classify/download. Preserve values and order, including leading-zero IDs, literal `NA`, whitespace, quoted commas. Append category/confidence/review columns; collision suffixes include `confidence_2`. Browser verification exercised six rows, third-column selection, multilingual examples, blank/punctuation, actual download, and a low-confidence single prediction.
2. **Needs review:** chose **0.60**, the lowest tested threshold reaching at least 95% accepted everyday validation accuracy while flagging no more than half. Validation: 37/112 flagged, 13/15 errors captured, 73/75 accepted correctly. Blank/unrecognized inputs always need review. Recorded the model hash in the policy; runtime hash enforcement is still missing.
3. **Authentic benchmark:** built collection/import, normalized duplicate/overlap screening, digest freezing, and evaluation. Disposable synthetic workflow checks passed; their scores were discarded rather than described as authentic results. **Zero verified authentic notes**. Proposed pilot: 60 consented/redacted single-purchase notes from at least five contributors, ideally 25 Lebanese Arabic, 25 naturally mixed, 10 English, with two reviewers and bilingual overlap review.
4. **Error analysis:** compared Unified and three winners on bank, original everyday, and generated everyday. Saved figures, per-category metrics, descriptions of actual errors, and interpretations; reproduced nine numeric/figure hashes. **4,591 model disagreements**. Focused examples include tram/cinema tickets, airport meals/rides, and household objects/groceries.
5. **Offline Android benchmark:** drove the actual release UI with separate instrumentation in airplane mode, Wi-Fi/mobile data off and no active default network. Six inputs passed once cold and six times warm: **6 cold + 36 warm = 42**. Fixed device-name metadata failure and saved raw runs before metadata so completed measurements survive reporting failures.

Evidence: [reports/expense_audit/STATUS.md](reports/expense_audit/STATUS.md), verification/review JSON, validation/test CSVs, `analysis.md`, `interpretation.md`, `errors.csv`, `android.json`, `android_runs.json`, and instrumentation text.

Review test results: everyday **26/133 flagged**, **7/12 errors captured**, accepted **102/107 = 95.33%**; bank **52/7,595 flagged**, **19/28 errors captured**, accepted **7,534/7,543 = 99.88%**. Accepted is not a correctness guarantee.

Pixel_7 emulator, Android 16, x86_64: cold median/p95 **7,942.31 / 10,196.55 ms**, warm **101.36 / 201.91 ms**. Cold includes app/model load, clipboard setup plus 450 ms wait, text entry, activation, and result observation. Warm starts at activation after entry and includes rendering/accessibility polling. These are emulator UI measurements, not isolated inference or physical-phone performance. p95 uses nearest rank; six cold runs make it the maximum.

### Step 16 — Build Violet v3 and Multiple Unified, 7 December

Built `app/violet_v3.py` and `app/violet_v3_web/`, unifying specialist/Unified selection, Top 3, All 12, model guide, conversations, and CSV. Chrome checks covered comparison/ranking, history, mobile navigation, and download. Scores/explanations expand on demand; history disappears on reload.

After user acceptance, implemented **Multiple Unified**, now the frontend default. The API's missing-mode default remains `unified`; callers must explicitly send `mode=multiple` for splitting.

`purchase_boundary()` loads `data/multiple_unified_connectors.json`: recurring training inter-event gaps seen at least ten times, excluding bare `also`. Combines connectors with English/Arabic purchase-verb patterns and semicolon/newline separators. A comma/conjunction can split before a purchase verb. Periods alone are not general boundaries. `purchase_segments()` cleans fragments; `analyze()` sends each segment to the unchanged Unified LR and returns ordered results with text, category, scores, supporting words, and review state.

Added Delete message and confirmed Clear current chat, preserving other conversations. Fixed the demonstrated “payed for Netflix” boundary and a specific pasted trailing `Scores` fragment. “Bought groceries, took a taxi, and purchased headphones” now produces **Food, Transport, Shopping**. “Bought bread and milk” should remain one purchase; “Bought bread and took a taxi” has two.

On fixed synthetic test notes, correct count: **5,595/6,000 multi-purchase = 93.25%**, **23,195/24,000 single-purchase = 96.65%**. These are count measurements, not correct boundaries/categories. Later audits show much lower complete category sequence accuracy. Shared-verb lists such as “paid for Netflix and coffee” remain problematic.

The mobile app, basic `/predict`, and CSV classification do not implement this splitter, detail extraction, or learning from corrections.

### Step 17 — Perform model-health diagnostics, 7 December

Created `model_health/` scripts and saved a separate run at `model_health/run-20261207T131419867806Z/`. Examined 21 diagnostic areas without replacing production artifacts. Scanned all 300k canonical and 280,924 export rows: no invalid spans, conflicting labels, duplicate record IDs, or checked-key split crossings; **14,756 repeated normalized bank descriptions** remained within source/split groups.

Bounded balanced smoke data: **3,080 train / 1,120 validation**. Tiny fit 56/56; smoke macro-F1 about **0.821**, Naive Bayes **0.752**, shuffled-label controls **0.123–0.184**. SAGA converged in **56/500 iterations**; three seeds varied by **0.00234 macro-F1**; weakest Shopping recall **52.5%**. Finite-difference gradient error approximately **7.81e-12**; checkpoint reload scores/labels matched.

Classifier fit after features took **2.27 seconds CPU**; solver process memory peaked about **732 MiB**. This did not establish full-scale time/RAM. All 21 authored probes matched HTTP/direct scores; 20/21 labels correct. These are diagnostic probes, not independent authentic evaluation.

On **300 synthetic validation multi-purchase messages**, count correct **293/300 = 97.7%**, but complete ordered categories correct **178/300 = 59.3%**, below the audit's 90% engineering gate. Verdict: conditional go for bounded single-expense experiments; hold full-scale training aimed at fixing Multiple Unified. More single-label data cannot train a boundary detector.

Read [model-health REPORT.md](model_health/run-20261207T131419867806Z/REPORT.md), training/inference/stress JSON and diagnostics figure. Smoke, CLI smoke, and production checkpoints are separate models.

### Step 18 — Complete the technical audit, 7–8 December

Generated [AUDIT_REPORT.html](reports/technical_audit_20261207/AUDIT_REPORT.html), text version, findings JSON, probes, and fixtures. Found **28 issues: 4 High, 22 Medium, 2 Low**. All 12 validation results and three test-winner results reproduced exactly. Seven unit tests and bounded training/reload checks passed. Another **180-message validation reservoir** got count right **174/180**, but ordered categories **112/180 = 62.2%**. This differs from the 300-example audit's sample.

The audit verified **313 original files** remained unchanged. Recommendations were proposed, not implemented. Main risks include incomplete validation, stale caches, policy/model binding, resumed feature identity, and mobile normalization. Full finding register below.

On 97 mobile probes there were no label mismatches, but `İSTANBUL coffee` exposed different Dart/Python Unified feature indices: max feature delta **0.2906**, probability delta with Dart vectors **0.0171**. Python-vector TFLite delta stayed below **3.6e-7**. Existing APK assets matched checkout. No Android device run or rebuild occurred in that audit.

### Step 19 — Clarify backend and API/mobile tests, 8 December

Confirmed backend **Python + Starlette + Uvicorn**, scikit-learn joblib inference. Mobile uses **Flutter/Dart/TFLite offline**, without backend calls. Exercised the basic API on English/Arabic/mixed notes, blank input, punctuation, and invalid JSON.

Clarified Postman tests Python, while a phone/emulator tests actual Dart/mobile behavior. Discussed why Multiple Unified retained LR and why validation rank does not establish efficiency. No migration to the comparison winner was made.

### Step 20 — Package and document for transfer, 9 December

Reviewed Git/history/remote, latest code, artifacts, previous chats, and reports. Included all **12 candidate checkpoints plus shared features** in Git because All 12 mode needs them. Excluded local transfer ZIPs, temporary logs, and unrelated personal resume outputs. The staged-payload scan found no common credential-pattern matches or sensitive key filenames; this describes the performed scan, not a universal security guarantee.

Created and successfully pushed **`effe59c` — `mix model update`**, 239 changed files. Automatic review initially required exact repository/payload approval; the user explicitly approved it. GitHub's `main` was verified at that commit. When approval was separately requested for publishing the new handoff, the user selected **Keep handoff local**. Its local documentation commit therefore remains unpublished; use the full transfer ZIP to move it to the new device.

Re-ran seven unit tests, `pip check`, and saved-model/in-process API checks. All 12 checkpoints were available; multilingual basic predictions, invalid inputs, all Violet model modes, top-three names, multiple-expense example, and CSV value preservation passed. Evidence: `reports/device_handoff_20261209/verification.json`. These are not fresh browser or Android-device tests.

Archived the old handoff, wrote this chronology and setup guide, and prepared an exact-file transfer manifest and full ZIP. No production retraining or audit repair was performed.

## 3. Current measured results and how to interpret them

### Standalone Unified — used by Multiple Unified and Android

Source: `reports/unified_metrics.json`, original 40,924-row data.

| Source | Validation accuracy | Test correct / total | Test accuracy |
|---|---:|---:|---:|
| Bank | 97.81% | 7,567 / 7,595 | 99.63% |
| English everyday | 91.43% | 53 / 56 | 94.64% |
| Arabic | 82.14% | 50 / 56 | 89.29% |
| Mixed | 90.48% | 18 / 21 | 85.71% |
| Overall | 97.65% | 7,688 / 7,728 | 99.48% |

Combined everyday groups: **121/133 = 90.98%**. Overall is dominated by synthetic bank rows. Authored cohorts are small and were explored during development. Independent authentic accuracy remains unmeasured.

### Expanded comparison winners

Source: `reports/scaled_v1_comparison/comparison_metrics.json` and README.

| Model | Overall test | English everyday | Arabic | Mixed |
|---|---:|---:|---:|---:|
| Linear SVM | 93.94% | 93.82% | 91.47% | 91.19% |
| Logistic Regression | 93.68% | 93.28% | 91.72% | 90.45% |
| Voting (Hard) | 93.90% | 93.71% | 91.97% | 90.67% |

These language cohorts include expanded synthetic scenarios. The standalone 99.48% and expanded SVM 93.94% use different test sets and cannot be directly ranked. Historical specialist test results were English bank 99.13%, served English notes 53/56, Arabic 50/56, mixed specialist 12/21. Mixed specialist 57.1% and Unified mixed 85.7% belong to different models.

## 4. Project file and responsibility map

| Location | Purpose |
|---|---|
| `01_data_inspection.ipynb` | Raw-bank EDA, filtering, mapping and prepared-data generation |
| `notebooks/02_final_project.ipynb.ipynb` | Original English comparison, tuning, evaluation |
| `notebooks/03_model_recovery.ipynb` | Loading and recovery |
| `notebooks/04_unified_model_comparison.ipynb` | Original legacy-data 12-model experiment |
| `notebooks/05_scaled_unified_model_comparison.ipynb` | Executed expanded-data 12-model experiment |
| `src/text_processing.py`, `src/dataset.py` | Cleaning, category constants, grouped legacy data |
| `src/predict.py`, `src/semantic_encoder.py` | English classical/semantic prediction and explanation |
| `src/language_predict.py` | Language specialist/Unified loading and explanation |
| `src/unified_review.py` | Review policy, CSV parsing, value-preserving batch output |
| `src/model_comparison.py` | Bundle loading, probabilities/votes, word-removal explanation |
| `src/scenario_generation.py` | Scenario generation machinery |
| `src/violet_v3_models.py` | Mode catalog, checkpoints, purchase boundaries/segments, ordered analysis |
| `app/main.py` | Streamlit single and batch interface |
| `app/api.py` | Basic single-description prediction API |
| `app/comparison.py`, `app/comparison_web/` | Top-three API and frontend |
| `app/violet_v3.py`, `app/violet_v3_web/` | Latest studio, model modes, CSV endpoints, frontend |
| `data/raw/`, language CSVs, `data/unified_expenses.csv` | Raw synthetic bank, authored data, editable unified legacy data |
| `data/scenario_catalog.tsv`, `scenario_schema.json`, `scenario_sources.json` | Purchase meanings, schema, source/reference registry |
| `data/multiple_unified_connectors.json` | Saved training-derived splitter connectors |
| `data/scaled/v1/` | Complete 300k release and 280,924-row training export |
| `data/benchmark/` | Authentic collection/review guide and empty import template |
| `models/*.joblib` | Saved production/specialist/baseline models and top-three bundles |
| `models/scaled_v1_candidates/` | Twelve estimators, shared features and metadata |
| `models/archive/pre_scaled_v1/` | Previous deployment backup; in transfer ZIP |
| `models/semantic_encoder/` | English head, restore script, optional large encoder assets |
| `mobile/lib/`, `mobile/assets/` | Flutter UI, Dart feature/score code, paired model assets |
| `mobile/integration_test/arabic_expense_test.dart` | Current Unified mobile integration despite historical filename |
| `mobile/benchmark/` | Separate release UI instrumentation |
| `reports/expense_audit/` | Five workflows, policy, figures, errors, Android benchmark |
| `reports/scaled_v1_comparison/` | Ranking, deployment review, parity checks, ambiguity probes |
| `reports/technical_audit_20261207/` | Full audit report/findings/probes/fixtures |
| `model_health/` | Reusable bounded training/learning/stability diagnostics and saved run |
| `reports/device_handoff_20261209/` | Current delivery verification |
| `reports/Weekly Report Abbass Hamadi 27 November 2026.docx` | Dated weekly report; not a current final submission report |
| `reports/weekly_report_work/` | Historical document scripts/QA; rebuilding may need the external original Word template |
| `expense-classifier-updates.zip`, `reports/classifier_audit.pdf` | Historical artifacts predating latest work |
| `tests/` | Seven current unit tests plus historical classifier/UI audit |

### Training, generation, and checking scripts

All paths below are under `experiments/` unless otherwise stated.

| Script | Use and side effects |
|---|---|
| `train_unified.py` | Validate/refit LR; default outputs overwrite active Unified/metrics |
| `train_language_models.py` | Overwrites both Arabic and mixed specialists |
| `arabic_features.py`, `semantic_comparison.py` | Specialist feature/semantic alternatives |
| `build_comparison_notebook.py`, `build_scaled_comparison_notebook.py` | Generate experiment notebooks; unnecessary for startup |
| `build_scaled_dataset.py` | Generate a new release directory; refuses existing output |
| `validate_scaled_dataset.py` | Structural and optional sampled similarity audit |
| `package_scaled_dataset.py` | Package a release; validate current files first (A12) |
| `compare_expansion_baseline.py` | Old comparison bundle on expanded validation |
| `run_scaled_comparison.py` | Execute/resume expanded comparison; heed A07 feature-identity risk |
| `serve_scaled_comparison.py` | Candidate preview, default port 8521 |
| `verify_scaled_comparison.py` | Verify artifacts; `--publish` also replaces active comparison files |
| `verify_comparison.py` | Live port-8520 score/reload checks; writes evidence |
| `expense_audit.py` | Reproduce errors/figures and review selection/results |
| `authentic_benchmark.py` | Screen import, then digest-approved evaluation |
| `verify_authentic_benchmark.py` | Disposable synthetic workflow checks |
| `benchmark_android.py` | Install/drive release, modify emulator connectivity, record UI timing |
| `verify_streamlit_batch.cjs`, `verify_violet_v3.cjs` | Chrome/Playwright checks against running apps |
| `verify_device_transfer.py` | Standard-library file-size/hash checks on the transfer snapshot |
| `package_device_transfer.py` | Generate the reviewed file inventory; `--archive` packages it and verifies every archived file hash |
| `mobile/export_arabic.py`, `mobile/verify_dart.py` | Mobile model export and historical Dart feature parity |

## 5. Device transfer and local startup

Follow [DEVICE_SETUP.md](DEVICE_SETUP.md) in order. Recommended: clone GitHub for history, then extract the full device ZIP over that clone to restore large ignored assets exactly. A ZIP-only extraction also provides runnable files but has no `.git` history. Recreate Python/Flutter/Android tooling locally.

The archive includes the generated data and its two ZIP distributions, English encoder, previous model backup, APK, current source/models/reports, and documentation. It excludes `.venv`, `.git`, SDK/build caches, credentials/signing keys, temporary logs, and unrelated personal resume output. `DEVICE_TRANSFER_MANIFEST.json` records payload files, sizes and SHA-256 hashes. The verifier supports core binary checks for a Git-only checkout and complete byte checks after ZIP extraction. `transfer/` is ignored to prevent recursive inclusion.

Run each desired service in a separate PowerShell terminal at the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.violet_v3:app --host 127.0.0.1 --port 8543
.\.venv\Scripts\python.exe -m streamlit run app/main.py --server.address=127.0.0.1 --server.port=8517
.\.venv\Scripts\python.exe -m uvicorn app.comparison:app --host 127.0.0.1 --port 8520
.\.venv\Scripts\python.exe -m uvicorn app.api:app --host 127.0.0.1 --port 8000
```

These are local development services. No production authentication, durable user storage, public hosting, or automatic background startup is supplied. In-memory browser conversations disappear on reload. The old device's running servers do not transfer.

## 6. Safe future training and model promotion

Saved models already run; installation does not require retraining. Future training should write explicit candidate files, preserve production artifacts, preserve frozen families/partitions, and reserve a new independent final holdout.

Legacy Unified training rows need `description`, `target_category`, source (`bank`, `everyday`, `arabic`, `mixed`), `split`, and `family`. For a translation/paraphrase, copy the parent's family and partition. A standalone note may leave family empty. Do not add independent evaluation notes into training. Current checks catch normalized/family conflicts but do not fully enforce per-split class/source coverage (A03).

```powershell
.\.venv\Scripts\python.exe -X utf8 experiments/train_unified.py --validate-only
.\.venv\Scripts\python.exe -X utf8 experiments/train_unified.py --output-model models/unified_candidate.joblib --output-metrics reports/unified_candidate_metrics.json
# Separate expanded candidate; this does not promote it:
.\.venv\Scripts\python.exe -X utf8 experiments/train_unified.py --dataset data/scaled/v1/training_unified.csv --output-model models/unified_scaled_candidate.joblib --output-metrics reports/unified_scaled_candidate_metrics.json --max-word-features 100000 --max-char-features 150000
```

For new scenarios, edit the catalog and generate into a new directory. Adding concepts can alter ranked deterministic assignments. Preserve old concept/family partitions when extending a release rather than re-splitting held-out data.

```powershell
.\.venv\Scripts\python.exe -X utf8 experiments/build_scaled_dataset.py --output data/scaled/v2
.\.venv\Scripts\python.exe -X utf8 experiments/validate_scaled_dataset.py --dataset data/scaled/v2 --similarity
```

Comparison retraining uses notebook 05 or `run_scaled_comparison.py`. Existing output locations are tied to the saved run, so archive/version them first. Mitigate A07 before trusting resume after changing features. Freeze validation-selected winners before test. `verify_scaled_comparison.py --publish` is a deployment action; individual replacements are atomic but the whole model/report publication is not one transaction (A23).

A later approved Unified promotion must bind model and review policy, restart all relevant servers, verify each serving path, export matching mobile assets, rebuild/retest Android, and record hashes. Caches do not automatically reload every standalone checkpoint (A06). Promoting the comparison bundle does not promote Unified/mobile.

Authentic benchmark collection, screening, and digest-approved evaluation are documented in `data/benchmark/README.md`. Labels should precede seeing predictions, reviewers must be distinct, and bilingual overlap candidates need human review. Explicit disagreement adjudication needs strengthening (A18). Store sensitive imports/outputs deliberately outside the published repository.

## 7. All 28 latest audit findings — still open

Full problem, exact evidence/location, cause, impact, recommendation, proposed code where supplied, and verification tests: `reports/technical_audit_20261207/findings.json`, HTML report and text report. These are **findings/recommendations, not completed repairs**.

| ID | Severity | Finding / next action |
|---|---|---|
| A01 | High | Authentic generalization unverified; collect permissioned independent contributor/event-grouped holdout. |
| A02 | High | Multiple Unified misses purchases/ordered labels; evaluate boundaries, gold-span classification and integrated output separately. |
| A03 | High | Training preflight accepts invalid class/source coverage; validate schema and every split's required coverage before fitting. |
| A04 | Medium | Dart/Python Unicode lowercasing differs; define one contract and expand parity fixtures. |
| A05 | Medium | Legacy UI audit fails on current default; update its page/selector intent. |
| A06 | Medium | Standalone cache stays stale after artifact replacement; bind to identity or clear/restart explicitly. |
| A07 | High | Resume checkpoints lack feature identity binding; verify feature/configuration hashes, not only dimensions/data hash. |
| A08 | Medium | Review policy does not verify recorded model hash; enforce artifact/policy pairing. |
| A09 | Medium | Review semantics differ across interfaces; specify and test the intended web/API/mobile contract. |
| A10 | Medium | SVM calibration fold sees held-out TF-IDF statistics; refit features inside calibration folds. |
| A11 | Medium | Dataset audit can skip mismatched legacy lineage; fail clearly instead of silently omitting a check. |
| A12 | Medium | Packaging trusts potentially stale quality report; recheck current content/hashes. |
| A13 | Medium | Synthetic volume overstates semantic diversity; report 168 meanings and add independent coverage. |
| A14 | Medium | Repeated bank descriptions affect weighting/headline metrics; report grouped results and explicit weights. |
| A15 | Medium | Legacy tests were exposed during development; freeze a new final holdout. |
| A16 | Medium | Calibration/accepted-error rates need stronger evidence on independent data. |
| A17 | Medium | Small cohorts need counts, intervals and cluster-aware paired comparisons. |
| A18 | Medium | Reviewer disagreement can lack explicit adjudication; require a recorded resolved state. |
| A19 | Medium | Multi-purchase generation excludes repeated categories; add same-category purchases and separate count/set measures. |
| A20 | Medium | Multi-category policy conflicts with extraction; define whole-message versus per-purchase labels. |
| A21 | Medium | Historical provenance incomplete; record sources, permission, versions, configuration, lineage and hashes. |
| A22 | Medium | Input/resource budgets differ and are unmeasured at scale; define and benchmark limits per interface. |
| A23 | Medium | Training defaults overwrite active files; publication is not one transaction; use versioned candidate/release artifacts. |
| A24 | Low | Android uses development signing; configure a private release key/application ID before wider distribution. |
| A25 | Medium | Recognized character features do not prove a valid expense; evaluate invalid/OOD inputs. |
| A26 | Low | CSV preserves formula-capable cells; decide raw-preserving versus separately spreadsheet-safe export. |
| A27 | Medium | English notebook scores omit the served blend; evaluate the actual serving path. |
| A28 | Medium | Basic API lacks controlled missing-artifact handling; test missing/corrupt models and return unavailable responses. |

Verdict: conditional readiness for controlled single-label experiments; not ready for unattended deployment. Do not describe audits passing selected checks as closure of this register.

## 8. Finished work, remaining work, and continuation preferences

Finished: original ML pipeline/demo; data repairs; English semantic route; Arabic/mixed specialists; Unified; offline Android export/release; both 12-model comparisons and expanded comparison deployment; 300k data; CSV/review workflows; authentic benchmark tooling; error analysis; emulator timing; Violet; experimental Multiple Unified and chat deletion; model-health/technical audits; this handoff and transfer preparation.

Open: independent authentic performance; robust event extraction; audit remediation; extracting amount/currency/date/merchant per purchase; capturing/reviewing corrections for retraining; clarification dialogue; broader contextual understanding; choosing a better segment classifier; synchronized standalone/mobile promotion; production storage/security/hosting/signing; physical-phone benchmarks. A current final internship report/presentation/submission is not verified; the historical PDF and weekly report are not substitutes for a current comprehensive submission.

Previous workflow preference: implement future suggestions **one accepted item at a time**. Multiple Unified was later accepted and implemented, superseding the 6 December note that it had not started. Do not restart that same initial demo as if absent. Explain its limitations and let the user choose the next feature/remediation task. The current push/handoff request does not authorize the entire backlog.

Suggested technical discussion before expensive retraining: A03/A07/A08, a bounded event-extraction pilot, and a newly frozen independent evaluation set. Increasing single-label volume cannot teach the rule splitter.

## 9. Troubleshooting and operational memory

| Symptom | Check / recovery |
|---|---|
| Import/version errors | Use the new local `.venv` interpreter and matching requirements; joblib depends on compatible package versions. |
| `No module named src` | Run at repository root and use documented module commands. |
| All 12 unavailable | Check 12 estimators, `features.joblib`, metadata, XGBoost/LightGBM/CatBoost libraries. Checkpoints are now in Git. |
| English encoder absent | Extract ZIP or run `models/semantic_encoder/restore.ps1`; bank routing may still work separately. |
| Missing large dataset after clone | Restore transfer ZIP or rebuild into a new directory; small metadata is not the full release. |
| Stale predictions after model replacement | Restart all actual servers and verify correct process/port; A06 remains open. |
| Wrong/old UI | Check app and port, reload, then exercise the exact phrase through the live service. |
| One result for several purchases | Explicitly choose mode `multiple`; inspect missed boundaries/shared verbs. Semicolons/newlines help but cannot guarantee labels. |
| Postman/mobile differ | Compare exact model/feature hashes and Unicode behavior; Python and Dart are different runtimes. |
| SDK path points to old device | Regenerate `local.properties` and SDK settings; run `flutter doctor`. |
| Android build fills C: | Use a larger build/SDK location with correctly recreated paths; old D: paths are historical. |
| APK update signing mismatch | Manage existing installation/data and consistent signing deliberately; development keys differ by machine. |
| Git ownership error | If needed, trust only the actual known checkout path, never a wildcard. |
| Browser checks cannot find Playwright | Install `playwright-core` in a local ignored tools directory, set `NODE_PATH`, and install Chrome. Old Codex cache paths are not portable. |
| Accuracy numbers conflict | Match model, source cohort, split and date; standalone, specialist, expanded and smoke results are different experiments. |

## 10. Message to paste into a new chat on the new device

> Continue Smart Expense Classifier / Violet from this checkout. Read HANDOFF.md and DEVICE_SETUP.md first, inspect Git status, and run experiments/verify_device_transfer.py against DEVICE_TRANSFER_MANIFEST.json. The project update is “mix model update.” Multiple Unified and Android use models/unified.joblib, word/character TF-IDF + Logistic Regression; comparison modes use separate expanded winners. All 12 checkpoints are supplied. The full synthetic data, encoder, backup models and APK are in the transfer ZIP. Do not retrain or overwrite deployed artifacts just to open the app. Read the 28-finding technical audit; its recommendations have not been implemented. Authentic independent accuracy is unmeasured. Recreate the environment, verify saved-model startup, report the checks, and wait for my next chosen improvement.

## 11. Evidence and older documents

Use this handoff for current state/sequence, DEVICE_SETUP for setup, exact JSON/reports for metrics, and README for the shorter user guide. `docs/history/HANDOFF_20261126.md`, `COMPARISON_HANDOFF.md`, and `CONTINUE_EXPENSE_AUDIT.md` retain prior assignments and can contain stale next steps.

Earlier chats consulted: “Break down PDF into learning steps (Phase 1),” “Project step summaries,” “Read HANDOFF.md,” “Read comparison handoff,” “Generate 300K multilingual records,” “Read expense audit handoff (6/121/2026),” “Checking progeam Classification (8/12/2026),” and “Explain mobile setup and API testing.” Those are historical titles; actual files and execution evidence take precedence over title dates and short summaries.
