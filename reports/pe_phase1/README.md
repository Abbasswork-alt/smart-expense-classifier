# Purchase ensemble error review

The 21 December 2026 replay reproduced both handoff results through `src.violet_v3_models.analyze(note, "purchases")`. On purchase_unseen_v4, English scored 234/280 and Arabic 241/280. Each of the 560 notes produced one row. Complete-note scoring compared the ordered lists of category, amount, and currency, including empty lists. The fresh set scored 92/100 and the follow-up set 23/24. All nine misses matched the expected count and ordered monetary values. At least one category differed in each.

Run `..\.venv\Scripts\python.exe -m experiments.retrain_v2.pe_phase1_audit` from the repository root. The replay writes [baseline.json](baseline.json) with the checkpoint and input SHA-256 hashes and all nine complete-note errors. [misses.csv](misses.csv) contains all 85 v4 misses with source line, language, expected label, actual label, original note, served model text, raw-note prediction, manually selected purchase phrase, phrase prediction, and primary diagnosis. The benchmark contains English–Arabic pairs and supplies no separate mixed-language score.

## What changed the prediction

For each miss, a reviewer selected a verbatim phrase from the original note that identifies the purchase or service. The frozen ensemble scored this phrase directly. The first two diagnoses below rely on reading the original and extracted text. For the others, the phrase prediction determines the group. Each miss is counted once. These phrase probes were selected with the expected label visible. They explain behavior on misses and cannot estimate the benefit or regression cost of an automatic change.

| Primary diagnosis | English | Arabic | Total | Evidence |
|---|---:|---:|---:|---|
| Weak item classification | 22 | 25 | 47 | The selected phrase alone still misses. Both “plain white undershirts” and “فانيلات بيض” return Food. Other words can contribute too. |
| Misleading surrounding wording | 21 | 13 | 34 | The classifier gets the selected phrase right. “rain poncho” returns Shopping, but the note mentioning an outdoor concert returns Entertainment. This group includes payment wording and modifiers as well as locations. |
| Lost purchase wording | 3 | 0 | 3 | The parser drops “airport bus,” “electricity bill,” or “broadband provider.” Each restored phrase alone gives the expected category. Passing the entire original note fixes two of the three. |
| Ambiguous label | 0 | 1 | 1 | “قنينة مي معدن” can suggest bottled mineral water or a metal water bottle. The paired English note specifies a metal bottle. Shopping remains the benchmark label, with human review warranted for the Arabic note alone. |

Passing the entire original note directly to the classifier recovers four of the 85 misses. Two are the electricity and broadband cases. In the other two, the shared-van and connecting-flight cues survive extraction and their isolated phrases still miss. A raw-note flip alone gives insufficient evidence that the parser discarded the purpose of the expense.

## Frequent confusions

Each language has 40 examples per expected category. Shopping accounts for 19 misses overall (10 weak item, 8 surrounding wording, 1 ambiguous). Entertainment accounts for 16 (10 weak item, 6 surrounding wording).

| Language | Expected → predicted | Count | Example |
|---|---|---:|---|
| English | Entertainment → Other | 5 | Paid at the door for an improv show |
| English | Entertainment → Food | 3 | Paid to watch the cup final from the stands |
| English | Shopping → Food | 3 | A pack of plain white undershirts |
| English | Shopping → Entertainment | 3 | Bought a rain poncho before the outdoor concert |
| English | Transport → Health | 3 | Parking for my dentist visit came to $3 |
| English | Transport → Other | 3 | My share of the cab to our dinner reservation |
| Arabic | Shopping → Food | 5 | قنينة بلسم للشعر من السوبرماركت |
| Arabic | Food → Shopping | 5 | دفعت سبعة دولار حق أناناسة من العرباية |
| Arabic | Entertainment → Transport | 5 | مقعد أول صف لحفلة الأوبرا |
| Arabic | Health → Shopping | 4 | تيوب كريم للإكزيما لبنتي |

## Recommended experiment

The largest observed opportunity is recognition of the purchased item or service, with 47/85 misses persisting on the hand-selected phrase. Start with Shopping and Entertainment, which contribute 20 of those 47. After approval and preparation of independent development data, compare the current PE checkpoint with one separately trained candidate using additional, independently authored purchase examples. Cover ordinary goods, leisure admissions, and the categories they are confused with in English, Lebanese Arabic and mixed text. Keep the parser, vectorizer settings, model heads, blend weights and training recipe fixed. Use separate scenario families for training and evaluation, and exclude these benchmark phrases, their translations and paraphrases from new training examples.

On identical development notes, count newly correct and newly wrong predictions by category and language, then compare overall and complete-note scores. Use fresh shopping-item versus paid-activity examples to check whether the change transfers. The 47 diagnosed cases describe the size of a problem on this benchmark, not a forecast of recoverable accuracy.
