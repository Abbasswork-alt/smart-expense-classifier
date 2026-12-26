# Seven classifiers on Purchase Ensemble data

Run from the repository root with the project virtual environment.

    python -m experiments.retrain_v2.seven
    python -m experiments.retrain_v2.seven_rank

The first script reconstructs purchases.py training rows (46,376 including repeats), verifies ComplementNB feature counts against purchases.joblib, reuses its vectorizer and three fitted classifiers, and trains four additional classifiers on the same matrix. The SVM uses three-fold calibration. The settings are fixed for this experiment. Tree performance may change with tuning or different features.

scores.npz stores probabilities in benchmark order. ranking.csv gives relative weights, then correct category counts out of 560 for each split. Divide each weight by its row sum. Zero excludes that model. The search includes every nonempty equal-weight subset and every allocation of ten units among seven classifiers. Some rows represent equivalent ratios.

Selection uses English and Arabic purchase_unseen_v2 and v3 combined. Ties favor fewer models then lexicographic weights. The separate check uses v4, previously used for project development. No exact raw notes overlap across the two splits. All classifiers use the same parsed text and aliases, with original text for two v3 notes that did not yield a single item. This measures category only. No external review or clarification. All three sets are historical benchmarks. Confirm on newly collected examples before deployment.

## Results

Two blends tied for the highest combined count (1,011/1,120). LR/NB/MLP at 50/20/30 or 60/20/20 scored 528/560 on selection and 483/560 on v4. Equal thirds scored 521 and 478. A third selection tie with 10% CatBoost scored 481 on v4. Selecting directly on v4 gives 484 for 23 rows, an exploratory upper bound within this grid.
