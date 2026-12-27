# Five examples per category — 27 December 2026

Same 35 assistant-authored notes for every model: seven categories × five examples (two English, two Arabic, one mixed per category). Labels were fixed before inference. Correct means exactly one predicted category matching the expected category; missing/extra rows and abstentions count as incorrect. Amounts and currencies are not scored. No training or tuning. This small diagnostic is not an independent field benchmark; wording may overlap existing vocabulary/training families. Language-specific models are exposed to all three languages. Ties share a rank; alphabetical display within ties has no performance meaning.

Lebanon v2 uses its saved focus/encoder/projection/classifier pipeline. App entries use analyze() with no Groq simplification or correction memory. Scaled v1 and Lebanon v2 are different trained versions of the same classifier families. All/Top 3 are display groups, excluded as duplicate rankings. Unloadable models are listed separately, never assigned zero accuracy. Errors in partially runnable modes count as failures and reflect missing dependencies, not classification quality; exclude those modes when selecting a model. KeyError: 118 means joblib attempted to load a Git LFS pointer instead of checkpoint bytes.

| Rank | Model | Correct | Accuracy | Errors | Bills | Entertainment | Food | Health | Other | Shopping | Transport |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | App / Purchase ensemble | 35/35 | 100.0% | 0 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| 1 | App / Violet Plus (experimental) | 35/35 | 100.0% | 0 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| 3 | Lebanon v2 / linear_svm | 31/35 | 88.6% | 0 | 5/5 | 5/5 | 5/5 | 5/5 | 2/5 | 4/5 | 5/5 |
| 3 | Lebanon v2 / logistic_regression | 31/35 | 88.6% | 0 | 5/5 | 5/5 | 5/5 | 5/5 | 2/5 | 4/5 | 5/5 |
| 3 | Lebanon v2 / random_forest | 31/35 | 88.6% | 0 | 5/5 | 5/5 | 5/5 | 5/5 | 2/5 | 4/5 | 5/5 |
| 3 | Lebanon v2 / voting_hard | 31/35 | 88.6% | 0 | 5/5 | 5/5 | 5/5 | 5/5 | 2/5 | 4/5 | 5/5 |
| 3 | Lebanon v2 / voting_soft | 31/35 | 88.6% | 0 | 5/5 | 5/5 | 5/5 | 5/5 | 2/5 | 4/5 | 5/5 |
| 8 | Lebanon v2 / lightgbm | 30/35 | 85.7% | 0 | 4/5 | 5/5 | 5/5 | 4/5 | 3/5 | 4/5 | 5/5 |
| 8 | Lebanon v2 / xgboost | 30/35 | 85.7% | 0 | 5/5 | 5/5 | 5/5 | 5/5 | 1/5 | 4/5 | 5/5 |
| 10 | Lebanon v2 / catboost | 29/35 | 82.9% | 0 | 5/5 | 5/5 | 5/5 | 5/5 | 1/5 | 3/5 | 5/5 |
| 11 | Lebanon v2 / gradient_boosting | 28/35 | 80.0% | 0 | 4/5 | 4/5 | 5/5 | 4/5 | 2/5 | 4/5 | 5/5 |
| 12 | Lebanon v2 / naive_bayes | 26/35 | 74.3% | 0 | 3/5 | 4/5 | 5/5 | 5/5 | 2/5 | 3/5 | 4/5 |
| 13 | Lebanon v2 / adaboost | 25/35 | 71.4% | 0 | 3/5 | 3/5 | 5/5 | 4/5 | 2/5 | 4/5 | 4/5 |
| 14 | Lebanon v2 / bagging | 23/35 | 65.7% | 0 | 3/5 | 3/5 | 4/5 | 4/5 | 1/5 | 3/5 | 5/5 |
| 15 | App / Arabic + English | 22/35 | 62.9% | 0 | 5/5 | 3/5 | 2/5 | 5/5 | 3/5 | 2/5 | 2/5 |
| 15 | App / Bilingual pilot | 22/35 | 62.9% | 13 | 3/5 | 1/5 | 4/5 | 4/5 | 2/5 | 4/5 | 4/5 |

## Examples (expected category)

- **Bills** (english): I paid 38 USD for my home electricity bill.
- **Bills** (english): I paid 22 USD for the monthly internet connection.
- **Bills** (arabic): دفعت ١٨ دولار فاتورة المي للبيت
- **Bills** (arabic): دفعت ٢٧ دولار اشتراك المولد
- **Bills** (mixed): دفعت 14 USD for my mobile data bundle
- **Entertainment** (english): I paid 17 USD for admission to a comedy show.
- **Entertainment** (english): I spent 9 USD renting a movie online.
- **Entertainment** (arabic): دفعت ١٢ دولار تذكرة سينما
- **Entertainment** (arabic): دفعت ٢٠ دولار لنلعب بولينغ
- **Entertainment** (mixed): دفعت 16 USD for concert admission
- **Food** (english): I bought a lentil soup for 6 USD.
- **Food** (english): I paid 11 USD for apples and bananas.
- **Food** (arabic): اشتريت منقوشة زعتر بخمسة دولار
- **Food** (arabic): دفعت ٨ دولار سندويشة شاورما
- **Food** (mixed): اشتريت a chicken sandwich for 7 USD
- **Health** (english): I paid 45 USD for a dental checkup.
- **Health** (english): I bought prescription eye drops for 13 USD.
- **Health** (arabic): دفعت ٣٠ دولار فحص دم بالمختبر
- **Health** (arabic): اشتريت دواء للسعال بعشرة دولار
- **Health** (mixed): دفعت 25 USD for physiotherapy
- **Other** (english): I paid 8 USD to have a spare key cut.
- **Other** (english): I paid 19 USD for dry cleaning my coat.
- **Other** (arabic): دفعت ١٥ دولار لتقصير البنطلون عند الخياط
- **Other** (arabic): دفعت ٢٤ دولار رسوم تحويل بالبنك
- **Other** (mixed): دفعت 35 USD for school tuition
- **Shopping** (english): I bought a winter jacket for 48 USD.
- **Shopping** (english): I bought a frying pan for 21 USD.
- **Shopping** (arabic): اشتريت حذاء رياضة بأربعين دولار
- **Shopping** (arabic): اشتريت مكنسة كهربائية بستين دولار
- **Shopping** (mixed): اشتريت a phone charger for 12 USD
- **Transport** (english): I paid 7 USD for a taxi ride to work.
- **Transport** (english): I spent 32 USD filling my car with petrol.
- **Transport** (arabic): دفعت ٣ دولار اجرة الباص
- **Transport** (arabic): دفعت ٦ دولار رسم موقف السيارة
- **Transport** (mixed): دفعت 10 USD for a train ticket

## Unavailable models

- Scaled v1 / Linear SVM: Missing checkpoint/features or Git LFS pointer
- Scaled v1 / Logistic Regression: Missing checkpoint/features or Git LFS pointer
- Scaled v1 / Voting (Hard): Missing checkpoint/features or Git LFS pointer
- Scaled v1 / Voting (Soft): Missing checkpoint/features or Git LFS pointer
- Scaled v1 / Naive Bayes: Missing checkpoint/features or Git LFS pointer
- Scaled v1 / Random Forest: Missing checkpoint/features or Git LFS pointer
- Scaled v1 / LightGBM: Missing checkpoint/features or Git LFS pointer
- Scaled v1 / XGBoost: Missing checkpoint/features or Git LFS pointer
- Scaled v1 / CatBoost: Missing checkpoint/features or Git LFS pointer
- Scaled v1 / Gradient Boosting: Missing checkpoint/features or Git LFS pointer
- Scaled v1 / Bagging: Missing checkpoint/features or Git LFS pointer
- Scaled v1 / AdaBoost: Missing checkpoint/features or Git LFS pointer
- App / Encoder + NN + Unified: KeyError: 118
- App / Learned bilingual: KeyError: 118
- App / Phase 5 pilot: KeyError: 118
- App / Multiple Unified: KeyError: 118
- App / Unified: KeyError: 118
- App / English: KeyError: 118
- App / Arabic: FileNotFoundError: [Errno 2] No such file or directory: 'C:\\Users\\MOH\\OneDrive\\Desktop\\Abbass Work\\InterShip Ai\\models\\arabic.joblib'

See predictions.csv for every model/example prediction, ranking.csv for category totals, cases.json for fixed inputs and model_hashes.json for scored Lebanon-v2 checkpoints.

Recovery for this run: restored the encoder tokenizer from the local semantic-encoder copy after matching SHA-256 b60b6b43406a48bf3638526314f3d232d97058bc93472ff2de930d43686fa441. Downloaded and restored the three missing Lebanon-v2 RF/LightGBM/Bagging checkpoints, so all 12 Lebanon-v2 classifiers ran. Broader checkpoint fetching stalled and was stopped. Missing older versions remain unranked. Verified 560 recorded outcomes across 16 entries, five per category, and consistent ranking totals. Bilingual pilot had 13 dependency errors and is an incomplete run.
