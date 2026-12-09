> Historical handoff. For the current state, full chronology, later Multiple Unified work and unresolved audits, start with [HANDOFF.md](HANDOFF.md) and [DEVICE_SETUP.md](DEVICE_SETUP.md). Earlier next-step statements below may have been superseded.

# Handoff for the unified model comparison chat

## Expanded-data run — current deployment

Completed 1 December 2026. `notebooks/05_scaled_unified_model_comparison.ipynb`
executed all 12 candidates on the combined single-category data: 217,152 train,
32,044 validation, and 31,728 test rows. The 60,000 multi-category records are
excluded. Every fitted candidate and the shared vectorizer are saved under
`models/scaled_v1_candidates`. Full results and checks are under
`reports/scaled_v1_comparison`; read its `README.md` for the measured tradeoffs.

Validation selected Linear SVM (92.88% mean source macro-F1), Logistic Regression
(92.75%), and Hard Voting (92.74%). The verified bundle is saved separately at
`models/comparison_top3_scaled_v1.joblib` and deployed to `models/comparison_top3.joblib`.
The active service on port 8520 reloaded it successfully; nine multilingual HTTP
samples, supporting words, seven scores, invalid-input recovery, and fresh-process
reload of all 12 candidates passed. The standalone `models/unified.joblib` and
Android assets were not replaced. Previous artifacts are preserved under
`models/archive/pre_scaled_v1`.

The old SVM scored 83.27% on the expanded validation split versus 92.88% for the
new SVM. New SVM test accuracy is 93.94% overall, 93.82% English notes, 91.47%
Arabic, and 91.19% mixed. Most new test rows are procedural synthetic examples;
these are not independently collected real-world accuracy estimates. On the
original 56 English test notes, SVM dropped from 94.64% to 91.07%; the new LR
and Hard Voting retained 94.64%. A ceramic-plate purchase in one English probe
still produces Food with SVM. Preserve these limitations for the next iteration.

## Previous run and historical notes

**Completed 1 December 2026.** The executed notebook is `notebooks/04_unified_model_comparison.ipynb`, with all 12 fitted candidates and recorded results. Validation mean source macro-F1 selected Linear SVM (0.934274), Voting (Hard) (0.923958), and Voting (Soft) (0.913464). Their overall test macro-F1 values are 0.994425, 0.993876, and 0.992190. The bundle is saved at `models/comparison_top3.joblib`; metrics, leaderboard, and verification samples are in `reports/comparison_metrics.json`, `reports/comparison_leaderboard.csv`, and `reports/comparison_verification.json`.

Fresh-process reload and real HTTP parity passed for English, Arabic, and mixed notes. The actual browser showed all three trained winners, matching percentages and supporting words, three graphs with seven category values each on the left at desktop width, preserved charts after punctuation input, and successful recovery with retained chat history. The comparison server runs at http://127.0.0.1:8520. README launch and notebook instructions are updated. The original handoff below is retained as historical context.

**Resume with the training notebook.** As of 1 December 2026, the separate web interface and its prediction backend exist. No comparison notebook, trained top-three bundle, or comparison leaderboard was present in the workspace at handoff. The three winners are unknown. The existing unified model is a working baseline.

## What the user wants

Train and compare **12 candidates** on the same data as the unified model: Logistic Regression, Naive Bayes, Linear SVM, Random Forest, Gradient Boosting, AdaBoost, Bagging, Soft Voting, Hard Voting, XGBoost, LightGBM, and CatBoost. The training code and results belong in an **executed Jupyter notebook**. In a **separate web chat**, each submitted expense should produce three predictions, one from each winner, with the category, percentage and top supporting words. Show **three graphs on the left**, one per model. The existing frontend plots all seven category scores for the latest successful message.

## Where to work

Use the existing Windows checkout at `C:\Users\MOH\OneDrive\Desktop\Abbass Work\InterShip Ai`. It contains uncommitted and untracked project work. A fresh clone or the old ZIP may omit the unified dataset, models and comparison app. Recheck the files before creating anything in case work has continued since this handoff.

| File | How to use it |
| --- | --- |
| [data/unified_expenses.csv](data/unified_expenses.csv) | Canonical labeled dataset with fixed train, validation and test partitions, source and family. |
| [experiments/train_unified.py](experiments/train_unified.py) | Working baseline. Reuse its dataset checks, source definitions, evaluation helper and TF-IDF setup. |
| [reports/unified_metrics.json](reports/unified_metrics.json) | Historical logistic regression baseline. The new experiment needs its own results. |
| [src/model_comparison.py](src/model_comparison.py) | Loads the winning models, computes category scores, and identifies supporting words. Use `compare_expense(description, bundle=None)` from the notebook and web app. |
| [app/comparison.py](app/comparison.py) | Separate Starlette app serving the chat at `/`, model names at `GET /models`, and predictions at `POST /compare`. |
| [app/comparison_web](app/comparison_web) | Existing HTML, CSS and JavaScript. Supports English, Arabic and mixed descriptions, chat history and three charts. |
| [requirements-comparison.txt](requirements-comparison.txt) | Dependencies for the experiment. Python 3.13.3 and XGBoost, LightGBM and CatBoost imports were verified in the project virtual environment. |

The original Streamlit demo, prediction API and offline Android release have their own entry points. Save the new experiment under distinct filenames so those apps keep working.

## Finish the experiment

1. Create `notebooks/04_unified_model_comparison.ipynb` (suggested name). Read the unified CSV using `read_dataset()`. The verified split is **25,152 train, 8,044 validation, 7,728 test**, across seven categories. No recorded family crosses partitions. Fit vocabulary, IDF, feature selection and any calibration using **training rows only**. Use family-aware folds if calibrating the SVM.
2. Fit each of the 12 candidates. Name the component estimators of each voting ensemble. Use a fixed seed where applicable and record hyperparameters and training times. If a tree model needs fewer features, fit its selector on training rows and package that selector with the classifier. Check free disk space before making large caches or dense matrices.
3. Rank all candidates by **validation mean source macro-F1**. Calculate macro-F1 separately for bank, English everyday, Arabic and mixed data, then take their unweighted mean. This follows the unified baseline and keeps the 7,932 bank validation rows from dominating the ranking. Set a deterministic tie-break before scoring. Freeze the top three, then report their test accuracy and macro-F1 overall and per source. The mixed test subset contains only 21 notes.
4. Keep the full validation leaderboard, parameters, split sizes, selection rule and winners' test results in the executed notebook and save a machine-readable copy to `reports/comparison_metrics.json`. Include a final editable cell that runs a sample expense through all three. Report the measured winners and scores to the user.
5. Save the three fitted winners together at **`models/comparison_top3.joblib`**, following the contract below. Verify reload from a fresh Python process. Write the completed bundle to a temporary file and replace the destination after serialization so a running server cannot load a partial artifact.

### Bundle expected by the existing app

```python
bundle = {
    "features": fitted_shared_vectorizer,  # transform(list[str]) -> sparse feature matrix
    "classes": category_names,            # decoded strings in integer-label order
    "models": winners_in_rank_order,      # dict: display name -> fitted estimator or pipeline
}
```

Train with integer class IDs `0..6` that index `classes`. A model-specific feature reducer belongs inside that model's fitted pipeline. The serving helper supports `predict_proba` and scikit-learn hard voting via `VotingClassifier.transform`. Use a probability-capable calibrated Linear SVM. Hard-voting percentages are **vote shares**. The frontend distinguishes them from estimated probabilities. Supporting words are ranked by the drop in the predicted category’s score when every occurrence of that word is removed. A model can have no individually positive word, especially when removing one word leaves the vote unchanged.

## Run and verify

Use PowerShell from the project root. The first command is for setting up an environment that lacks the dependencies. Select the project virtual environment as the notebook kernel and run all cells.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-comparison.txt
.\.venv\Scripts\python.exe -m jupyterlab notebooks
```

After the bundle is saved, launch the **comparison** server:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.comparison:app --host 127.0.0.1 --port 8520
```

Open [the comparison chat](http://127.0.0.1:8520). In another PowerShell window, check the model names and one prediction:

```powershell
Invoke-RestMethod http://127.0.0.1:8520/models
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8520/compare -ContentType 'application/json; charset=utf-8' -Body '{"description":"طلبت pizza للبيت"}' | ConvertTo-Json -Depth 6
```

**Already checked:** The frontend was exercised in headless Chrome using fixture responses. Desktop placed the three graphs on the left, each with seven values. A mixed-language submission showed three replies, an invalid submission preserved the last charts, and a 390-pixel viewport fit without horizontal overflow. The backend was checked with test estimators. Real trained winners have yet to be tested end to end.

**Completion check:** From a clean kernel, confirm the notebook executes, the bundle reloads, and the leaderboard contains all 12 candidates. Compare notebook, HTTP and actual browser results for an English note, an Arabic note and a mixed note. Verify all three model names match the ranking, the percentages match their returned scores, and each chart updates for the latest valid input. Submit punctuation, then a second valid expense to check recovery and chat history. Add the comparison launch instructions and notebook link to the main README, then give the user the notebook, leaderboard and working chat URL.
