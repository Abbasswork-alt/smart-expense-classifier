# Purchase training data experiment

Run `python -m experiments.retrain_v2.item_data` from the project root, then
`python -m experiments.retrain_v2.item_conversations` with the saved port 8543
Purchase Ensemble results available.

The control trains a supplemental logistic regression on the original generated
purchase examples. The expanded run adds existing Violet vocabulary, pilot
training notes and 69 new authored examples in contrasts.psv. Both refit TF-IDF
and use the same equal blend with the frozen Purchase Ensemble. The saved
supplement.joblib contains only the expanded vectorizer and logistic regression.
It requires the original ensemble for the reported results.

expanded.csv records each example's source. The builder excludes normalized
matches to development, purchase_unseen and phase1 notes and their parsed
descriptions, removes duplicates and drops conflicting labels. This check covers
the supplement only. Related phrases may overlap, particularly because existing
vocabularies were developed on this project. The 5,000 synthetic conversations
are a separate replay with no overlap filtering. All results measure familiar
synthetic or authored benchmarks. Independent real-world accuracy remains unknown.

In scores.json, gains and losses compare each run with the active model.
Complete matches require the ordered categories, amounts and currencies to agree.
