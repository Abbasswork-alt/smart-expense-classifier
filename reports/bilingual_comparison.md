# Bilingual pilot compared with focused Phase 5

Development data only. The 98,217 purchases contain just 134 distinct item strings. We inspected validation errors to write bilingual rules. The large gains reflect repeated vocabulary and do not estimate accuracy on unseen users.

Conversations fixed: 21,381. Newly incorrect: 4. Still incorrect: 2,222.

|Category|Recall before|Recall after|F1 before|F1 after|
|---|---:|---:|---:|---:|
|Bills|94.03%|100.00%|87.10%|99.97%|
|Entertainment|72.12%|100.00%|74.95%|100.00%|
|Food|85.35%|100.00%|76.19%|100.00%|
|Health|73.48%|99.94%|82.35%|99.97%|
|Other|72.21%|94.74%|64.13%|92.77%|
|Shopping|50.03%|95.45%|54.48%|95.26%|
|Transport|66.77%|95.67%|73.52%|97.79%|

|Slice|Macro-F1 before|Macro-F1 after|Exact before|Exact after|
|---|---:|---:|---:|---:|
|overall|73.25%|97.97%|60.66%|96.29%|
|language/english|74.25%|97.48%|62.63%|95.73%|
|scenario/personal_share|69.74%|98.86%|66.53%|98.07%|
|category/Transport|67.96%|97.23%|46.47%|93.54%|
|scenario/correction|75.31%|99.39%|72.60%|98.93%|
|category/Entertainment|69.58%|99.15%|50.00%|98.52%|
|scenario/long_context|76.14%|99.20%|74.50%|98.60%|
|category/Health|70.88%|99.21%|52.27%|98.35%|
|scenario/negation|75.65%|99.15%|75.68%|99.07%|
|category/Other|72.39%|97.76%|50.34%|93.39%|
|category/Bills|75.14%|99.15%|67.19%|98.39%|
|category/Shopping|66.96%|97.52%|35.21%|93.40%|
|scenario/shared_verb|75.70%|99.18%|38.88%|96.94%|
|category/Food|74.05%|99.18%|62.04%|98.80%|
|scenario/same_category|75.32%|99.22%|50.13%|97.92%|
|scenario/no_expense|n/a|n/a|100.00%|100.00%|
|scenario/simulated_asr|26.87%|80.41%|22.22%|71.31%|
|language/arabic|72.32%|98.51%|63.40%|97.60%|
|language/mixed|73.53%|97.93%|55.95%|95.53%|
|scenario/code_switch|75.51%|99.35%|51.11%|97.88%|

## Remaining failed conversations by scenario

- simulated_asr — 1,291
- shared_verb — 275
- long_context — 168
- code_switch — 159
- same_category — 125
- correction — 80
- negation — 70
- personal_share — 58

## Reproduction

Run these modules from the repository root with the project Python environment.

~~~
python -m experiments.category_compare
python -m experiments.bilingual_validation
python -m experiments.bilingual_pilot
python -m experiments.bilingual_summary
~~~

Phase 5 baseline uses batched inference. The new run uses the app classifier per distinct text, including its fallback for unrecognized words. Quantized batching can change marginal predictions. Both use the same extractor. Fixed spans are focused independently. Whole conversations use predicted segments. The v2 and v3 pilot samples were also used for development. Only the v3 validation ranges are parsed from the conversation files.
