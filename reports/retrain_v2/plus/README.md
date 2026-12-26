# Violet Plus experiment, 25 December 2026

Violet Plus is available through Enable standby models in the full Violet web app or mode `plus` at POST /api/analyze. Purchase Ensemble remains the default. CSV, the purchase-only server and Android keep their previous behavior.

## Changes

- Added three authored phrase lists in data/violet_plus.psv, violet_terms.psv and violet_services.psv. They cover dialect, romanized spelling, services and products across seven categories. The first file supplements the semantic reference vocabulary. The latter two supply inference cues. Some entries reflect development errors.
- Trained 12 classifier or voting configurations plus five MLP architectures in experiments/retrain_v2/plus_train.py and plus_trees.py. Reused the frozen multilingual encoder. Combined semantic, word and character similarity to 754 anchors into 42 features. The training cache represents 3,120,000 purchases in 9,869 phrase-label pairs. Square-root frequency weighting limits the influence of repeated phrases. Rotating the seven category channels and targets gives 69,083 training rows. See models.json and trees.json for scores, configurations in the scripts, timing and model sizes. Five neural candidates used a 60-epoch cap. The strongest new standalone model was XGBoost at 96.12% validation accuracy, below the earlier fusion hard vote at 96.72%. The 64-unit MLP led the neural variants at 94.25%. The deepest configuration scored 87.69%.
- src/plus_parser.py preserves source offsets through Arabic normalization, separates contextual locations and abandoned intentions from payments, and handles Arabizi conjunctions, prices and mixed lists. src/violet_plus.py combines the purchase classifiers with semantic LR, NB and XGBoost and contextual phrase matching. Longer phrases distinguish products such as coffee tables from drinks. Existing share, correction and currency handling is reused.
- Added opt-in routing in src/violet_v3_models.py, app/violet_v3.py and the web workspace. The Plus request stays local. Model files live under models/retrain_v2/plus. The shared similarity-feature implementation is src/plus_features.py.
- Kept source datasets intact. The full test used for raw-note samples contains synthetic text. No independent human expense diary or speech benchmark was available. Mobile inference and live browser interaction were not evaluated.

## Evaluation history

Each raw sample has 1,000 notes per language, 800 single and 200 multiple. Exact success requires all ordered categories and the right purchase count. Monetary amounts are scored only on fixtures with annotated amounts. Per-class F1 uses ordered item positions, including missing or extra predictions.

| Raw-note sample | Active | Plus | Interpretation |
|---|---:|---:|---|
| Validation, latest version | 2,868/3,000 | 2,966/3,000 | Development data |
| Test sample A, first version | 2,534/3,000 | 2,584/3,000 | Later inspected for diagnostics |
| Test sample B, final version | 2,505/3,000 | 2,592/3,000 | Different rows from the same synthetic test families |

Final sample B exact scores were English 920/1,000 versus 863, Arabic 806 versus 825, and mixed 866 versus 817. For multiple purchases alone, Arabic was 127/200 versus 133 and mixed 139/200 versus 119. Correct purchase count improved from 2,941 to 2,962 overall. Ordered category prediction remains the larger obstacle. Inspect raw_test_b.json for each language’s confusion matrix, precision, recall and F1. The observed gap between synthetic validation and test limits conclusions about unseen concepts.

The 49 authored challenge notes include 39 priced notes and 10 negatives. Plus achieved 48/49 complete records versus 44/49. Results include 17/18 Arabic, 18/18 mixed, 6/6 English and 7/7 Arabizi. The challenge was authored by the same engineer and contains familiar item vocabulary. Its first evaluation preceded the later services vocabulary expansion. The final replay also yielded 48/49. The 560-note v4 development set improved from 478 to 528. Phase 1 fresh improved from 92/100 to 99/100, follow-up from 23/24 to 24/24 and readiness from 95/98 to 98/98. Development error inspection influenced phrase choices. These scores should not be presented as independent field accuracy.

## Reproduction and checks

From the repository root, run the following modules with the project Python environment, in order. Training requires the prepared Lebanon v2 caches. The two training scripts regenerate candidate checkpoints. The evaluation scripts use raw notes and local models.

~~~powershell
.venv/Scripts/python.exe -m experiments.retrain_v2.plus_train
.venv/Scripts/python.exe -m experiments.retrain_v2.plus_trees
.venv/Scripts/python.exe -m experiments.retrain_v2.plus_eval
.venv/Scripts/python.exe -m experiments.retrain_v2.plus_eval --complex
.venv/Scripts/python.exe -m experiments.retrain_v2.plus_raw
.venv/Scripts/python.exe -m experiments.retrain_v2.plus_raw --split test_b
~~~

The original raw_test.json is historical. Using --split test with the final vocabulary measures a different version. The two row samples share the generator and test concepts. Further training on examples revealed by these samples requires fresh concept families for independent evaluation.

Verified the four new regression tests, existing API and parsing checks, JavaScript syntax and the voice tests. The Python suite passed 48 of 49 in the project checkout. The legacy scenario test requires a historical CSV omitted from this checkout. It passed separately in an isolated fixture with the original CSV restored from Git history and verified against its manifest. Keep the optional mode in evaluation while collecting independently labeled complex Arabic and mixed notes with prices, including service-versus-product contrasts.
