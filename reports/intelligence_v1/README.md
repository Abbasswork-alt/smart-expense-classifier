# Violet Intelligence V1

Offline experiment, 25 December 2026. No live routing or model updates.

**Violet Plus leads the main benchmark** with 2,875/3,000 exact category sequences, gaining 399 notes and losing 25 compared with PE. It gets 536/600 multiple-purchase notes right versus 394 for PE. The router gets 59/63 fully priced cases versus 58 for Plus. That difference is one note across only 21 parallel scenarios. Collect independent human notes and recordings before using this to make a deployment decision.

## Results

| Approach | All 3,000 | English /1,000 | Arabic /1,000 | Mixed /1,000 | Multiple /600 | Complete /63 |
|---|---:|---:|---:|---:|---:|---:|
| Plus | 95.83% | 965 | 948 | 962 | 536 | 58 |
| Route | 91.13% | 965 | 804 | 965 | 484 | 59 |
| Hybrid | 90.40% | 932 | 875 | 905 | 478 | 58 |
| PE | 83.37% | 846 | 821 | 834 | 394 | 58 |
| Stack | 82.83% | 844 | 809 | 832 | 389 | 55 |
| Weighted | 82.47% | 843 | 804 | 827 | 388 | 58 |
| Deep | 66.97% | 714 | 631 | 664 | 263 | 43 |
| Semantic | 63.60% | 645 | 616 | 647 | 245 | 44 |

All eight matched the ordered amounts and currencies on all 63 priced notes. Plus missed only multi-item notes here. It classified popcorn as Shopping across all three languages, Arabic falafel plates as Shopping and an Arabic phone case as Bills. These five errors suggest testing more ambiguous products and food terms in multi-item messages.

## Scope

- Main sample D is a seeded 1% stratified sample of each language and event count from the Lebanon v2 synthetic test split. The sampler reproduces and excludes previous Plus A/B/C positions. Each language has 800 singles, 120 doubles, 60 triples and 20 quadruples. No price labels here. Exact match requires the right count and all ordered categories.
- The 63 separately authored synthetic examples in priced.psv cover 21 scenarios expressed in three language styles. Exact match also requires every amount and currency. No spoken audio or user diaries were available. The two scores should stay separate.
- All 3,063 raw texts were unique after whitespace and case normalization. None matched full texts in Lebanon v2 train or validation. Shared generator patterns, vocabulary and concepts remain possible. The audit does not exclude item-level overlap. The results characterize these specific implementations and sets.
- Every candidate receives only text. No external assistance. The runner batches unique parsed items and replays their predictions through application logic in isolated Python processes. ranking.csv gives total batch seconds and Windows process peak working set in MiB, including loaded dependencies. These are approximate offline costs, not interactive latency. first_run.csv includes concurrent training load.
- PE and Plus use the existing local implementations. Weighted uses LR, ComplementNB and MLP at 50/20/30. Stack fits logistic regression to the three PE probability vectors from 12,000 separate validation singles, equally sampled across languages. Route uses script detection to choose weighted PE for Arabic and Plus otherwise. Deep uses 4,096 chi-square selected PE features and 256/128/64 hidden layers with early stopping on the reconstructed PE data. Semantic uses the existing Plus 128/64/32 neural head on multilingual encoder and lexical similarities. Hybrid uses the Plus parser and blends Plus scores 60% with weighted PE 40% when both have coverage. Plus already includes PE signals.
- cases.csv shows each note and binary success per candidate. Each model JSON contains its predictions, main sample first, then priced rows interleaved by language.

## Reproduce from project root

Requires the original datasets and prepared training and validation CSVs, existing local checkpoints, Windows Python environment and psutil. The data step records baseline hashes. Train before running evaluation.

~~~powershell
.venv/Scripts/python -m experiments.retrain_v2.intelligence_data
.venv/Scripts/python -m experiments.retrain_v2.intelligence_audit
.venv/Scripts/python -m experiments.retrain_v2.intelligence_train
.venv/Scripts/python -m experiments.retrain_v2.intelligence
.venv/Scripts/python -m experiments.retrain_v2.intelligence_report
~~~
