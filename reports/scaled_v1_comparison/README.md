# Expanded-data comparison results

Completed 1 December 2026. All 12 candidates were fitted, saved, and reloaded successfully. The executed notebook is `notebooks/05_scaled_unified_model_comparison.ipynb`.

The combined single-category dataset contains 280,924 rows: 217,152 training, 32,044 validation, and 31,728 test. It combines 240,000 new single-category synthetic descriptions and 40,924 legacy rows. The other 60,000 new multi-category descriptions were excluded. No validation or test rows were used to fit vocabulary, features, or classifiers.

## Validation ranking

Rank by the unweighted mean of source-specific macro-F1 across bank, English everyday, Arabic, and mixed. Break ties by overall validation macro-F1, then model name. Only the three frozen winners were evaluated on test.

| Rank | Candidate | Validation mean source macro-F1 | Fit/checkpoint seconds |
|---:|---|---:|---:|
| 1 | Linear SVM | 92.88% | 249.8 |
| 2 | Logistic Regression | 92.75% | 132.0 |
| 3 | Voting (Hard) | 92.74% | 405.2 |
| 4 | Voting (Soft) | 88.53% | 409.3 |
| 5 | Naive Bayes | 80.38% | 0.8 |
| 6 | Random Forest | 67.97% | 117.4 |
| 7 | LightGBM | 67.94% | 150.5 |
| 8 | XGBoost | 66.45% | 176.8 |
| 9 | CatBoost | 54.29% | 272.5 |
| 10 | Gradient Boosting | 49.72% | 73.8 |
| 11 | Bagging | 40.87% | 134.9 |
| 12 | AdaBoost | 34.88% | 183.7 |

## Test accuracy of the selected winners

| Model | Overall | English notes | Arabic | Mixed |
|---|---:|---:|---:|---:|
| Linear SVM | 93.94% | 93.82% | 91.47% | 91.19% |
| Logistic Regression | 93.68% | 93.28% | 91.72% | 90.45% |
| Voting (Hard) | 93.90% | 93.71% | 91.97% | 90.67% |

## Comparison with the previous deployment

On the same expanded validation split, the best preserved old winner (Linear SVM) scored 83.27%, compared with 92.88% for the new Linear SVM. This is a gain of 9.60 percentage points. These scores are macro-F1 averaged over sources, not accuracy.

The new SVM has a regression on the original 56 English test notes: 51/56 (91.07%) versus 53/56 (94.64%) previously. New Logistic Regression and Hard Voting each retain 53/56. New winners each score 20/21 (95.24%) on the legacy mixed test notes. Counts are small, and those notes were explored in prior development. See `comparison_metrics.json` under `test_by_origin` for all legacy and synthetic results, and `legacy_validation.json` for all 12 candidates on the original validation set.

A fresh English probe describing a ceramic plate bought in a supermarket is still predicted Food by SVM; Arabic and mixed versions of that probe are Shopping. Full outputs are in `plate_probes.json`. The expanded dataset does not resolve every semantic ambiguity.

## Deployment and verification

* The new three-model bundle is saved at `models/comparison_top3_scaled_v1.joblib` and copied atomically to the active `models/comparison_top3.joblib`.
* The live comparison service on port 8520 reloaded the new model names and passed nine multilingual prediction checks, supporting-word parity, seven category scores, and invalid-input recovery. See `http_verification.json` and `verification.json`.
* Previous comparison weights, standalone Unified weights, metrics, and leaderboard are retained under `models/archive/pre_scaled_v1`.
* `models/unified.joblib` and Android assets are unchanged. This update concerns the comparison app. It still predicts one category per submitted description.
* All 12 fitted candidates and a shared fitted vectorizer are under `models/scaled_v1_candidates`. Their numeric class IDs map to the `classes` list in `comparison_metrics.json`.

## Scope and limitations

New evaluation rows are procedural synthetic augmentations of 168 purchase meanings. These are development results, not independent real-world accuracy estimates. Word/character TF-IDF uses 128,173 actual features, bounded at 60,000 word and 90,000 character features. Tree models retain 1,500 training-selected features; stochastic Gradient Boosting uses 400 features and 60 depth-2 stages. This is a comparison of these configurations, not exhaustive hyperparameter optimization. All models fit the full training partition through their fit methods; bagging/boosting use their documented internal sampling.

The Windows joblib resource tracker emitted a temporary-folder cleanup warning after execution. The runner exited successfully, the notebook contains no cell errors, and all saved model artifacts reloaded and passed verification.

For the next data iteration, add independently annotated authentic expense notes and more purchase meanings, retain frozen evaluation families, and investigate the recorded ambiguity probes. Multi-category extraction needs a separate model and API change.
