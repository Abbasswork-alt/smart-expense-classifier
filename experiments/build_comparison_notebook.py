"""Build the reproducible notebook; training code lives in its visible cells."""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
nb = nbf.v4.new_notebook()
cells = []
def md(text): cells.append(nbf.v4.new_markdown_cell(text))
def code(text): cells.append(nbf.v4.new_code_cell(text))

md('''# Unified expense model comparison
Train 12 independent candidates on the canonical fixed training split. Select three using validation **mean source macro-F1** (unweighted bank, everyday English, Arabic, mixed). Resolve ties by overall validation macro-F1, then display name alphabetically. Test data is used only after freezing the winners.

All vocabulary, IDF, supervised feature selection and SVM calibration use training rows only. SVM calibration uses family-aware folds. Percentages are model estimates, not guarantees; hard voting uses vote shares. Supporting words describe score changes when a word is removed, not causal explanations.

Tree candidates use 1,500 training-selected features for practical CPU training; linear and Naive Bayes candidates retain the full baseline word and character features. This compares the documented configurations, not exhaustive hyperparameter searches. Voting components are independently refitted logistic regression, Multinomial Naive Bayes, and calibrated Linear SVM.''')
code('''import os, sys, json, time, platform, shutil, hashlib
from pathlib import Path
ROOT = Path.cwd()
if not (ROOT / 'data/unified_expenses.csv').exists():
    ROOT = ROOT.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault('OMP_NUM_THREADS', '4')
import joblib, numpy as np, pandas as pd, sklearn
from IPython.display import display
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.feature_selection import SelectKBest, chi2
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.ensemble import (RandomForestClassifier, GradientBoostingClassifier,
    AdaBoostClassifier, BaggingClassifier, VotingClassifier)
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier
from experiments.train_unified import read_dataset, evaluate, SOURCES
from src.text_processing import clean_text
SEED = 42
free_gb = shutil.disk_usage(ROOT).free / 2**30
assert free_gb > 1, 'Free at least 1 GiB before training.'
print(f'Python {platform.python_version()}, sklearn {sklearn.__version__}; free disk {free_gb:.2f} GiB')
rows = read_dataset()
train, validation, test = [rows[rows.split.eq(s)].reset_index(drop=True)
                            for s in ['train', 'validation', 'test']]
classes = sorted(rows.target_category.unique().tolist())
y = np.array([classes.index(label) for label in train.target_category])
display(pd.crosstab(rows.split, rows.source))
assert [len(train), len(validation), len(test)] == [25152, 8044, 7728]
print('Dataset SHA256:', hashlib.sha256((ROOT/'data/unified_expenses.csv').read_bytes()).hexdigest())''')
code('''features = FeatureUnion([
    ('words', TfidfVectorizer(preprocessor=clean_text, ngram_range=(1,2), dtype=np.float32)),
    ('chars', TfidfVectorizer(preprocessor=clean_text, analyzer='char_wb', ngram_range=(3,5), dtype=np.float32)),
])
started = time.perf_counter()
x_train = features.fit_transform(train.description).tocsr()
x_validation = features.transform(validation.description).tocsr()
feature_seconds = time.perf_counter() - started
folds = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=SEED)
             .split(x_train, y, groups=train.family))
for fit_idx, calibration_idx in folds:
    assert not set(train.family.iloc[fit_idx]) & set(train.family.iloc[calibration_idx])
    assert len(np.unique(y[fit_idx])) == len(classes)
print('Sparse feature shape:', x_train.shape, 'Feature fit seconds:', round(feature_seconds, 2))

logistic = LogisticRegression(C=8, solver='saga', max_iter=500, tol=.001, random_state=SEED)
nbayes = MultinomialNB(alpha=.5)
svm = CalibratedClassifierCV(LinearSVC(C=2, random_state=SEED), cv=folds, method='sigmoid', n_jobs=1)
def reduced(estimator):
    return Pipeline([('selection', SelectKBest(chi2, k=min(1500, x_train.shape[1]))), ('classifier', estimator)])
components = [('logistic_regression', clone(logistic)), ('multinomial_nb', clone(nbayes)), ('calibrated_linear_svm', clone(svm))]
candidates = {
    'Logistic Regression': logistic,
    'Naive Bayes': nbayes,
    'Linear SVM': svm,
    'Random Forest': reduced(RandomForestClassifier(n_estimators=160, max_features='sqrt', n_jobs=4, random_state=SEED)),
    'Gradient Boosting': reduced(GradientBoostingClassifier(n_estimators=100, max_depth=3, random_state=SEED)),
    'AdaBoost': reduced(AdaBoostClassifier(estimator=DecisionTreeClassifier(max_depth=2, random_state=SEED), n_estimators=100, learning_rate=.5, random_state=SEED)),
    'Bagging': reduced(BaggingClassifier(estimator=DecisionTreeClassifier(max_depth=30, random_state=SEED), n_estimators=40, max_samples=.8, n_jobs=4, random_state=SEED)),
    'Voting (Soft)': VotingClassifier(estimators=[(n, clone(e)) for n, e in components], voting='soft', n_jobs=1),
    'Voting (Hard)': VotingClassifier(estimators=[(n, clone(e)) for n, e in components], voting='hard', n_jobs=1),
    'XGBoost': reduced(XGBClassifier(n_estimators=180, max_depth=5, learning_rate=.12, subsample=.9, colsample_bytree=.9, tree_method='hist', n_jobs=4, random_state=SEED, eval_metric='mlogloss')),
    'LightGBM': reduced(LGBMClassifier(n_estimators=180, num_leaves=31, learning_rate=.1, n_jobs=4, random_state=SEED, verbosity=-1, deterministic=True, force_col_wise=True)),
    'CatBoost': reduced(CatBoostClassifier(iterations=180, depth=5, learning_rate=.15, loss_function='MultiClass', thread_count=4, random_seed=SEED, verbose=False, allow_writing_files=False)),
}
assert len(candidates) == 12
print('Voting components:', [name for name, _ in components])''')
md('## Fit every candidate and freeze the validation ranking\nTraining times include each candidate’s feature selection and calibration; shared TF-IDF fitting is recorded separately. No test scores enter selection.')
code('''records = []
for name, model in candidates.items():
    print('Training', name, flush=True)
    started = time.perf_counter()
    model.fit(x_train, y)
    seconds = time.perf_counter() - started
    guesses = np.asarray(classes)[np.asarray(model.predict(x_validation)).astype(int).reshape(-1)]
    metrics = evaluate(validation, guesses)
    score = float(np.mean([metrics[source]['macro_f1'] for source in sorted(SOURCES)]))
    records.append(dict(model=name, validation_mean_source_macro_f1=score,
                        validation_macro_f1=metrics['overall']['macro_f1'],
                        training_seconds=seconds, validation=metrics,
                        parameters={k: repr(v) for k,v in model.get_params(deep=True).items()}))
    print(f'  mean source macro-F1={score:.6f}; {seconds:.1f}s', flush=True)
records.sort(key=lambda r: (-r['validation_mean_source_macro_f1'], -r['validation_macro_f1'], r['model']))
winner_names = [r['model'] for r in records[:3]]
leaderboard = pd.DataFrame([{k:v for k,v in r.items() if k not in ['validation','parameters']} for r in records])
leaderboard.index = np.arange(1,13)
leaderboard.index.name = 'rank'
display(leaderboard)
print('Frozen winners:', winner_names)''')
code('''# Only the frozen winners access the test set.
x_test = features.transform(test.description).tocsr()
test_results = {}
for name in winner_names:
    predictions = np.asarray(classes)[np.asarray(candidates[name].predict(x_test)).astype(int).reshape(-1)]
    test_results[name] = evaluate(test, predictions)
display(pd.DataFrame([dict(model=name, source=source, **metrics)
                      for name, sources in test_results.items() for source, metrics in sources.items()]))
print('Mixed test has only', len(test[test.source.eq('mixed')]), 'rows; interpret its metrics cautiously.')
import matplotlib.pyplot as plt
ax = leaderboard.iloc[::-1].plot.barh(x='model', y='validation_mean_source_macro_f1', legend=False, figsize=(9,5), xlim=(0,1), color='#6950c3')
ax.set_xlabel('Validation mean source macro-F1'); ax.set_ylabel(''); plt.tight_layout(); plt.show()''')
code('''import importlib.metadata
report = dict(selection_rule='Descending validation mean source macro-F1; descending overall validation macro-F1; alphabetical model name',
    seed=SEED, classes=classes, split_sizes=rows.split.value_counts().to_dict(),
    split_source_sizes=pd.crosstab(rows.split,rows.source).to_dict(),
    dataset_sha256=hashlib.sha256((ROOT/'data/unified_expenses.csv').read_bytes()).hexdigest(),
    versions={p:importlib.metadata.version(p) for p in ['scikit-learn','numpy','pandas','xgboost','lightgbm','catboost']},
    feature_fit_seconds=feature_seconds, feature_count=x_train.shape[1],
    validation_leaderboard=records, winners=winner_names, test=test_results)
(ROOT/'reports').mkdir(exist_ok=True)
(ROOT/'reports/comparison_metrics.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\\n', encoding='utf-8')
leaderboard.to_csv(ROOT/'reports/comparison_leaderboard.csv')
bundle = dict(features=features, classes=classes, models={name:candidates[name] for name in winner_names})
destination = ROOT/'models/comparison_top3.joblib'
temporary = destination.with_suffix('.joblib.tmp')
joblib.dump(bundle, temporary, compress=3)
os.replace(temporary, destination)
print('Saved:', destination, f'({destination.stat().st_size/2**20:.1f} MiB)')
from src.model_comparison import compare_expense
print(json.dumps(compare_expense('طلبت pizza للبيت', bundle=bundle), ensure_ascii=False, indent=2))''')
md('## Try your own expense\nEdit the text below and rerun this cell. The same helper supplies the web chat. Each result includes all seven scores and up to three positive supporting words.')
code('''description = 'Paid for pizza delivery'
results = compare_expense(description)
display(pd.DataFrame([dict(model=r['model'], category=r['category'], percentage=round(100*r['confidence'],2), supporting_words=', '.join(r['words']), score_type=r['score_type']) for r in results]))''')
nb['cells'] = cells
nb['metadata']['kernelspec'] = dict(display_name='Python (project .venv)', language='python', name='python3')
nb['metadata']['language_info'] = dict(name='python', version='3.13.3')
path = ROOT/'notebooks/04_unified_model_comparison.ipynb'
nbf.write(nb, path)
print(path)

