# Phase 6 · Frozen bilingual pilot

10,000 synthetic conversations, 13,000 purchases, 1,000 cancellations. Each language and scenario combination has 250 unique texts. The 134 retained concepts have English, Lebanese Arabic and Arabizi forms. Mixed examples switch scripts. Prices are illustrative.

## What failed first

Each conversation counts once. Separation takes precedence over price, then category. Category-only failures have correct item coverage, amounts and currencies. Attached requires the ordered purchase and exact effective price offsets. Fixed-span F1 uses the original annotated clause with app focusing. Exact match uses extracted purchases, values, currencies and categories. Strict match also checks price offsets.

|Slice|Macro-F1|Exact|Strict|Separation|Price|Category only|Attached|
|---|---:|---:|---:|---:|---:|---:|---:|
|overall|62.10%|54.32%|54.32%|1019|250|3299|10957/13000|
|language/arabizi|22.95%|10.24%|10.24%|999|250|995|1252/3250|
|language/english|72.40%|67.12%|67.12%|0|0|822|3250/3250|
|language/lebanese_arabic|76.03%|71.36%|71.36%|14|0|702|3217/3250|
|language/mixed|74.13%|68.56%|68.56%|6|0|780|3238/3250|
|scenario/cancellation|—|75.00%|75.00%|250|0|0|0/0|
|scenario/correction|62.27%|55.70%|55.70%|0|250|193|750/1000|
|scenario/distraction|61.11%|59.90%|59.90%|0|0|401|1000/1000|
|scenario/mixed_currency|62.14%|41.70%|41.70%|256|0|327|1488/2000|
|scenario/negation|61.06%|59.80%|59.80%|0|0|402|1000/1000|
|scenario/repeated|64.51%|45.40%|45.40%|252|0|294|1496/2000|
|scenario/shared_verb|64.26%|31.50%|31.50%|261|0|424|2223/3000|
|scenario/simulated_asr|60.06%|59.40%|59.40%|0|0|406|1000/1000|
|scenario/single|62.60%|61.70%|61.70%|0|0|383|1000/1000|
|scenario/typo|54.00%|53.10%|53.10%|0|0|469|1000/1000|

## Fixed purchase clauses

|Gold|Support|Recall|F1|Largest confusion|
|---|---:|---:|---:|---|
|Shopping|1863|39.61%|44.30%|Food (549)|
|Food|1856|72.36%|52.22%|Shopping (170)|
|Other|1847|54.63%|52.24%|Food (347)|
|Bills|1872|56.89%|63.41%|Other (358)|
|Health|1848|61.74%|63.87%|Food (310)|
|Transport|1857|72.91%|78.77%|Food (250)|
|Entertainment|1857|70.81%|79.91%|Food (228)|

## Clean item names

These are the same 134 retained concepts per language without surrounding context, simulated errors or prices. Mixed conversations have no separate translation. Scores are concept-balanced within language, so the difference from conversation scores is descriptive.

- english — 73.85% macro-F1
- lebanese_arabic — 76.85% macro-F1
- arabizi — 26.09% macro-F1

## Limits and reproduction

The benchmark is authored, templated and unreviewed. Some phrases are artificial. Simulated ASR changes spacing only. Distraction uses a pharmacy location. Exact normalized overlap screening covers v3 train and validation item strings only. It cannot establish novel meanings or exclude prior exposure through pretraining. No original test rows were loaded. Retain this run as a development baseline once errors have been inspected.

From the project root run the following commands with the original local snapshot and environment. The freeze and build commands are intentionally one-time. The model and benchmark manifests record the input hashes. scores.jsonl contains all failures by ID and predictions.jsonl contains all outputs.

~~~
python -m experiments.phase6_score
python -m experiments.phase6_probe
python -m experiments.phase6_report
~~~
