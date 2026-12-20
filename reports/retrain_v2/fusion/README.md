# Pure ML comparison

Run from the project root with the prepared Lebanon v2 train and validation caches.

    .venv/Scripts/python.exe -m experiments.retrain_v2.fusion
    .venv/Scripts/python.exe -m experiments.retrain_v2.top3_predict --profile fusion "coffee" "شاحن موبايل"

The baseline is diverse. Fusion fits word and character TF-IDF on labeled reference phrases including 154 new contrasts. Together with frozen multilingual embeddings these supply nearest and top-three mean similarities by category. CatBoost, multinomial NB, logistic regression and linear SVM learn from 3,120,000 training purchases weighted by square root of repeated counts. An 80/20 grouped split by normalized phrase separates fitting and sigmoid calibration before class rotation. Soft voting uses 1/2/2 weights. Hard voting breaks ties using soft scores. No keyword overrides.

| Model | Validation before | After | Arabic before | After | New vocabulary before | After |
|---|---:|---:|---:|---:|---:|---:|
| CatBoost |89.56%|95.24%|83.32%|91.41%|57.55%|54.72%|
| Soft voting |90.23%|96.36%|83.53%|94.41%|58.49%|52.83%|
| Hard voting |90.49%|96.72%|84.12%|94.39%|59.43%|54.72%|

Validation covers 390,000 annotated synthetic purchase clauses. Prior validation errors informed reference vocabulary. The 374,240 unseen-phrase rows exclude exact normalized training and reference phrases but may share words and concepts. The separate 106-item author-created challenge excludes tokens found in the expense training corpus or reference vocabulary after normalization. It is mostly single words, sometimes ambiguous, with only four Bills examples. Pretraining vocabulary is unknown. All three regress on this challenge. Keep the deployment unchanged pending broader evaluation.

Metrics are fractions in metrics.json. food_fp counts non-Food purchases predicted as Food. No test split is used.
