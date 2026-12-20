# Synthetic validation comparison

Unified on original spans versus focused spans with 75% Unified and 25% semantic probabilities. Both use the updated extractor for full conversations. No retraining. The semantic model was selected on related validation data. These are development results.

|Gold class|Support|Recall before|Recall after|F1 before|F1 after|Most frequent miss before|Most frequent miss after|
|---|---:|---:|---:|---:|---:|---|---|
|Bills|13344|91.28%|94.03%|82.84%|87.10%|Food (591)|Food (796)|
|Entertainment|14616|52.62%|72.12%|65.21%|74.95%|Bills (2009)|Bills (2028)|
|Food|14447|54.07%|85.35%|52.77%|76.19%|Shopping (2573)|Other (1439)|
|Health|13304|55.91%|73.48%|68.61%|82.35%|Shopping (1530)|Shopping (1256)|
|Other|13512|62.29%|72.21%|52.63%|64.13%|Shopping (2373)|Shopping (2232)|
|Shopping|14409|29.64%|50.03%|30.73%|54.48%|Other (3912)|Food (2965)|
|Transport|14585|69.63%|66.77%|62.76%|73.52%|Entertainment (1176)|Entertainment (1458)|

|Group|Macro-F1 before|Macro-F1 after|Exact before|Exact after|Correct price spans after|
|---|---:|---:|---:|---:|---:|
|overall|59.36%|73.25%|52.91%|60.66%|98217/98217|
|language/english|55.83%|74.25%|52.91%|62.63%|30333/30333|
|scenario/personal_share|54.83%|69.74%|58.57%|66.53%|3000/3000|
|category/Transport|58.48%|67.96%|46.51%|46.47%|28781/28781|
|scenario/correction|57.75%|75.31%|65.27%|72.60%|7500/7500|
|category/Entertainment|54.52%|69.58%|41.48%|50.00%|28972/28972|
|scenario/long_context|59.81%|76.14%|67.86%|74.50%|12000/12000|
|category/Health|56.47%|70.88%|38.99%|52.27%|27526/27526|
|scenario/negation|58.01%|75.65%|68.43%|75.68%|7500/7500|
|category/Other|59.58%|72.39%|46.40%|50.34%|27879/27879|
|category/Bills|62.42%|75.14%|62.15%|67.19%|27455/27455|
|category/Shopping|53.71%|66.96%|13.03%|35.21%|28756/28756|
|scenario/shared_verb|64.04%|75.70%|28.52%|38.88%|32210/32210|
|category/Food|57.47%|74.05%|53.69%|62.04%|28787/28787|
|scenario/same_category|64.02%|75.32%|43.87%|50.13%|14005/14005|
|scenario/no_expense|n/a|n/a|100.00%|100.00%|0/0|
|scenario/simulated_asr|19.95%|26.87%|11.07%|22.22%|4500/4500|
|language/arabic|62.36%|72.32%|58.50%|63.40%|30494/30494|
|language/mixed|58.62%|73.53%|47.32%|55.95%|37390/37390|
|scenario/code_switch|58.59%|75.51%|41.63%|51.11%|17502/17502|
