# Top-three validation results

All three models cleared 85% accuracy and macro-F1 on Lebanon v2 validation. Keep the existing deployment. Accuracy fell on the separate Phase 6 item probe.

| Model | Accuracy before → after | Macro-F1 before → after | Arabic accuracy before → after | Shopping F1 before → after | Other F1 before → after |
|---|---:|---:|---:|---:|---:|
| Hard Voting | 70.73% → 90.28% | 69.53% → 90.49% | 64.45% → 83.52% | 45.42% → 82.51% | 43.52% → 91.40% |
| Soft Voting | 71.44% → 89.91% | 70.43% → 90.13% | 64.65% → 83.46% | 47.59% → 80.78% | 45.00% → 91.43% |
| CatBoost | 73.01% → 88.80% | 72.02% → 88.98% | 66.57% → 82.08% | 49.12% → 75.76% | 48.93% → 91.50% |

## How to interpret the change

The same 390,000 annotated purchases from 300,000 synthetic validation descriptions were scored in both runs, including 130,000 purchases per language group. This measures category prediction with purchase boundaries provided. Only prepared training and validation files were used.

The comparison CSV calls the prior retrained models after and the final candidates balanced. The latter remove common time expressions and compare each purchase with 28 English and Arabic descriptions per category using the frozen multilingual encoder. The two best matching descriptions per category supply similarity features. Training uses square-root frequency weights, with class positions and labels rotated together to reduce biases. Hard and soft voting use refitted Multinomial NB, Logistic Regression and calibrated Linear SVM. CatBoost uses shallower trees. Validation errors informed the descriptions and choice of feature settings. No keyword overrides are included in the table.

Much of the gain comes from the descriptions. Simply choosing the category with the highest average similarity across its two nearest descriptions scored 89.81% accuracy and 90.01% macro-F1. The remaining gain for Hard Voting is about 0.47 percentage points in accuracy. Optional keyword overrides appear separately in balanced_cues. The rules also reflect prior validation errors.

## Generalization check

Each saved candidate was run on the previously used Phase 6 clean-item probe, 134 concepts in English, Arabic and Arabizi. This is a synthetic diagnostic with no sentence context. It is not an independent human benchmark or the sealed test split.

| Model | Accuracy before → after | Macro-F1 before → after |
|---|---:|---:|
| Hard Voting | 57.96% → 51.00% | 59.27% → 51.47% |
| Soft Voting | 57.71% → 51.00% | 58.85% → 51.26% |
| CatBoost | 58.96% → 50.50% | 60.43% → 50.64% |

Hard Voting dropped from 64.18% to 50.75% on the Arabic probe. Its Arabizi accuracy was 27.61%. Retain the previous models and prioritize more diverse training vocabulary and speaker-independent Arabic evaluation before deployment.

## Reproduce from the project root

Use the existing prepared caches in tmp/retrain_v2 and the project Python environment. The first two commands regenerate optimized features and checkpoints. The last command verifies the stored predictions and recomputes the comparison.

~~~powershell
.venv/Scripts/python.exe -m experiments.retrain_v2.optimized_features
.venv/Scripts/python.exe -m experiments.retrain_v2.optimize
.venv/Scripts/python.exe -m experiments.retrain_v2.top3_report
~~~

Run one purchase through all three candidates with the following command.

~~~powershell
.venv/Scripts/python.exe -m experiments.retrain_v2.top3_predict "I paid for a taxi"
~~~
