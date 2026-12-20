# Lebanon v2 / 12-model validation comparison

Each purchase has one vote. All 300,000 validation descriptions supply 390,000 annotated purchase clauses. Single covers 240,000 single-purchase descriptions. Multi covers 150,000 clauses from 60,000 multi-purchase descriptions. The category boundaries were supplied, so these scores exclude extraction and speech recognition.

|Model|Before|After|Change (pp)|Before single|After single|After multi|After macro-F1|
|---|---:|---:|---:|---:|---:|---:|---:|
|catboost|32.88%|73.01%|+40.12|32.91%|72.89%|73.18%|72.02%|
|voting_soft|70.27%|71.44%|+1.17|70.14%|71.31%|71.66%|70.43%|
|voting_hard|70.30%|70.73%|+0.43|70.11%|70.63%|70.90%|69.53%|
|logistic_regression|70.15%|70.31%|+0.16|69.96%|70.18%|70.51%|69.18%|
|xgboost|47.31%|70.09%|+22.77|47.34%|69.99%|70.23%|69.62%|
|lightgbm|52.71%|70.00%|+17.29|52.59%|69.89%|70.19%|69.55%|
|linear_svm|66.86%|69.87%|+3.01|66.66%|69.75%|70.07%|68.34%|
|naive_bayes|63.36%|69.63%|+6.27|63.29%|69.51%|69.82%|69.73%|
|random_forest|50.68%|68.87%|+18.19|50.60%|68.71%|69.14%|67.87%|
|gradient_boosting|34.24%|67.54%|+33.31|34.17%|67.47%|67.66%|67.31%|
|adaboost|17.51%|65.96%|+48.45|17.52%|65.86%|66.12%|66.66%|
|bagging|21.36%|58.18%|+36.82|21.43%|58.00%|58.45%|57.85%|

## Interpretation

Before uses the backed-up v1 classifiers with their fitted TF-IDF features. After uses Lebanon v2 training only, a training-derived list of common words, and the existing frozen multilingual ONNX encoder. Tree models use a 32-component training PCA. The linear models use positive and negative channels centered on the training mean. The regularization of Logistic Regression and Linear SVM was scaled for frequency weights. The SVM uses three training folds grouped by cleaned phrase. Hard and soft voting reuse the three refitted member models.

Every one of 3,120,000 training purchases contributes through a frequency weight over 9,869 distinct cleaned phrases. Weighted training is not identical to fitting expanded rows for all algorithms, particularly bootstrap and tree stopping rules. The gain measures the entire pipeline. Repeated synthetic wording limits generalization. No test data was evaluated. No active deployment was replaced.

The CSV includes English, Arabic, mixed and macro-F1 comparisons. Per-class F1 is in the before and after folders. For reproduction run the modules experiments.retrain_v2.data, metrics, features, encode, train and compare in that order using python -m with the project environment.
