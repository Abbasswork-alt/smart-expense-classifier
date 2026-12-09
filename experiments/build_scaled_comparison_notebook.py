"""Create the expanded-data comparison notebook, preserving the original run."""
from pathlib import Path
import nbformat

ROOT = Path(__file__).resolve().parents[1]
nb = nbformat.read(ROOT / "notebooks/04_unified_model_comparison.ipynb", as_version=4)
for cell in nb.cells:
    if cell.cell_type != "code":
        continue
    cell.outputs = []
    cell.execution_count = None
    text = cell.source
    text = text.replace("rows = read_dataset()", """DATASET = ROOT / 'data/scaled/v1/training_unified.csv'
RUN_DIR = ROOT / 'reports/scaled_v1_comparison'
CHECKPOINTS = ROOT / 'models/scaled_v1_candidates'
RUN_DIR.mkdir(parents=True, exist_ok=True)
CHECKPOINTS.mkdir(parents=True, exist_ok=True)
dataset_sha256 = hashlib.sha256(DATASET.read_bytes()).hexdigest()
rows = read_dataset(DATASET)""")
    text = text.replace("[25152, 8044, 7728]", "[217152, 32044, 31728]")
    text = text.replace("(ROOT/'data/unified_expenses.csv')", "DATASET")
    text = text.replace("ngram_range=(1,2), dtype=np.float32", "ngram_range=(1,2), dtype=np.float32, max_features=60000")
    text = text.replace("ngram_range=(3,5), dtype=np.float32", "ngram_range=(3,5), dtype=np.float32, max_features=90000")
    text = text.replace("def reduced(estimator):", "def reduced(estimator, k=1500):")
    text = text.replace("k=min(1500, x_train.shape[1])", "k=min(k, x_train.shape[1])")
    text = text.replace("GradientBoostingClassifier(n_estimators=100, max_depth=3, random_state=SEED)",
                        "GradientBoostingClassifier(n_estimators=60, max_depth=2, subsample=.6, max_features=.3, random_state=SEED), k=400")
    # Full fitted candidates are checkpointed individually; rerunning skips only
    # checkpoints with matching dataset, features, and model parameters.
    text = text.replace("model.fit(x_train, y)", """checkpoint = CHECKPOINTS / (name.lower().replace(' ', '_').replace('(', '').replace(')', '') + '.joblib')
    checkpoint_meta = checkpoint.with_suffix('.json')
    expected_meta = dict(dataset_sha256=dataset_sha256, feature_count=x_train.shape[1],
                         parameters={k:repr(v) for k,v in model.get_params(deep=True).items()})
    progress_path = RUN_DIR / 'progress.json'
    progress_path.write_text(json.dumps(dict(current_model=name, completed=records, status='training'), indent=2), encoding='utf-8')
    if checkpoint.exists() and checkpoint_meta.exists() and json.loads(checkpoint_meta.read_text(encoding='utf-8')) == expected_meta:
        model = joblib.load(checkpoint)
        candidates[name] = model
        print('  reused verified checkpoint', flush=True)
    else:
        model.fit(x_train, y)
        temp_checkpoint = checkpoint.with_suffix('.joblib.tmp')
        joblib.dump(model, temp_checkpoint, compress=3)
        os.replace(temp_checkpoint, checkpoint)
        checkpoint_meta.write_text(json.dumps(expected_meta, indent=2), encoding='utf-8')""")
    text = text.replace("records.sort(key=", """(RUN_DIR / 'progress.json').write_text(json.dumps(dict(current_model=None, completed=records, status='ranking'), indent=2), encoding='utf-8')
records.sort(key=""")
    text = text.replace("print('Mixed test has only'", "print('Mixed test has'")
    text = text.replace("'rows; interpret its metrics cautiously.'", "'rows; most new examples are procedural synthetic data.'")
    text = text.replace("dataset_sha256=hashlib.sha256(DATASET.read_bytes()).hexdigest(),", """dataset_sha256=dataset_sha256, dataset=str(DATASET),
    feature_limits=dict(words=60000, characters=90000),
    limitations=['New rows are synthetic augmentations of 168 meanings; this is not independent real-world validation.',
                 'Gradient Boosting uses 400 selected features, 60 depth-2 stages, stochastic subsampling; other tree models use 1500 features.'],""")
    text = text.replace("ROOT/'reports/comparison_metrics.json'", "RUN_DIR/'comparison_metrics.json'")
    text = text.replace("ROOT/'reports/comparison_leaderboard.csv'", "RUN_DIR/'comparison_leaderboard.csv'")
    text = text.replace("ROOT/'models/comparison_top3.joblib'", "ROOT/'models/comparison_top3_scaled_v1.joblib'")
    text = text.replace("results = compare_expense(description)", "results = compare_expense(description, bundle=bundle)")
    # Report legacy and generated notes separately so synthetic volume cannot hide
    # performance on the original everyday-note evaluation subsets.
    if "test_results[name] = evaluate(test, predictions)" in text:
        text = text.replace("test_results = {}", "test_results = {}\ntest_by_origin = {}")
        text = text.replace("test_results[name] = evaluate(test, predictions)", """test_results[name] = evaluate(test, predictions)
    test_by_origin[name] = {}
    for origin, prefix in [('legacy', 'legacy-'), ('synthetic', 'scv1-')]:
        mask = test.record_id.str.startswith(prefix).to_numpy()
        subset, guessed = test.loc[mask], predictions[mask]
        source_metrics = {}
        from sklearn.metrics import accuracy_score, f1_score
        for source in ['overall', *sorted(subset.source.unique())]:
            local = np.ones(len(subset), dtype=bool) if source == 'overall' else subset.source.eq(source).to_numpy()
            source_metrics[source] = dict(rows=int(local.sum()), accuracy=float(accuracy_score(subset.target_category[local], guessed[local])),
                macro_f1=float(f1_score(subset.target_category[local], guessed[local], labels=classes, average='macro', zero_division=0)))
        test_by_origin[name][origin] = source_metrics""")
    text = text.replace("winners=winner_names, test=test_results)", "winners=winner_names, test=test_results, test_by_origin=test_by_origin)")
    if "print('Sparse feature shape:'" in text:
        text += "\njoblib.dump(features, CHECKPOINTS/'features.joblib', compress=3)\n"
    cell.source = text
nb.cells[0].source = """# Expanded-data unified comparison: 12 models

Train all 12 candidate algorithms on the 217,152 training rows of the combined
280,924-record single-category dataset. Keep 32,044 validation and 31,728 test
rows held out. The 60,000 multi-category records are excluded. Rank by validation
mean source macro-F1; freeze three winners before evaluating them on test data.

All TF-IDF vocabulary, IDF, feature selection, and SVM calibration use training
rows only. Calibration folds group related families. Features are limited to
60,000 word and 90,000 character features. Trees use 1,500 selected features;
stochastic Gradient Boosting uses 400 features and 60 depth-2 stages to bound CPU
cost. Every candidate sees the full training partition through its fit method.
Voting members are independently refitted Logistic Regression, Naive Bayes,
and calibrated Linear SVM. Parameters and training times are recorded.

All 12 fitted candidates are saved individually with resumable checkpoints.
The selected bundle is saved separately before deployment verification. The
original notebook and active bundle remain intact while training runs.

Generated rows are procedural synthetic augmentations of 168 meanings. Report
legacy and synthetic test results separately; no fresh authentic benchmark or
multi-category extraction accuracy is claimed.
"""
nbformat.write(nb, ROOT / "notebooks/05_scaled_unified_model_comparison.ipynb")
print("Created notebooks/05_scaled_unified_model_comparison.ipynb")
