# Unfamiliar vocabulary experiment

Run from project root with prepared training and validation caches.

    .venv/Scripts/python.exe -m experiments.retrain_v2.context
    .venv/Scripts/python.exe -m experiments.retrain_v2.top3_predict --profile context "قهوة" "سندويش طاووق"

The baseline is fusion. All three phrase models were refitted separately. The context profile combines them with single-word classifiers trained on 1,514 tokens associated with only one training category, derived from training phrases and existing reference vocabulary. Labels are inferred from phrase labels and may be noisy. The specialist uses centered embeddings of each word, its definite form and a payment context. CatBoost learns from five-fold out-of-fold class similarities. Soft voting combines CatBoost, logistic regression and a linear SVM with the phrase ensemble. CatBoost and soft voting weight the specialist 70%. Hard voting pools three specialist and three phrase votes, resolving ties by blended scores. No keyword-to-label overrides.

| Model | Validation before → after | Unfamiliar before → after | Arabic unfamiliar before → after |
|---|---|---|---|
| CatBoost | 95.235 → 95.234% | 58 → 63 / 106 | 25 → 27 / 62 |
| Soft voting | 96.357 → 96.233% | 56 → 65 / 106 | 25 → 30 / 62 |
| Hard voting | 96.719 → 96.603% | 58 → 67 / 106 | 26 → 32 / 62 |

The frozen fusion challenge was used for development and selection, never for fitting. 105 of 106 examples are single words. The specialist applies only to single tokens outside the training vocabulary after preprocessing. It ran on 4,500 of 390,000 validation purchases, including zero of 130,000 Arabic split purchases. Arabic validation accuracy therefore stays unchanged. Results do not establish generalization to unfamiliar multiword notes. No test data was used.

metrics.json contains the selected profile. first.json and single.json record the earlier short-phrase and single-word variants. Accuracy and F1 are fractions. The short field counts eligible rows.
