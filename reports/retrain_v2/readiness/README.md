# Violet engineering readiness review

**Verdict.** Suitable for a supervised internship demonstration. Keep a human in control of recording expenses. Automatic posting and unreviewed exports need more work. This review left serving behavior, training and checkpoints unchanged.

## What the product should deliver

Given English, Lebanese Arabic or mixed notes, identify whether the user spent money. Return one ordered result per completed purchase with a traceable source span, category, amount and currency when stated. Preserve uncertainty when the user gives conflicting totals or missing units. Let the user correct every field and dismiss a false expense. Treat income, refunds and questions separately. Report performance for the actual default and every shipped interface.

## Evidence

2,478 local analysis requests across three modes, 12 API and CSV checks, a separate 560-row batch export, component comparisons and 98 controlled context probes. The 560 original notes recur across modes. Counts do not represent independent users. The v4 set was authored for the project and frozen before this audit. It contains 40 examples per language per class and uses paired scenarios. No production prevalence or real-user error rate can be inferred. The original [v4 audit](../unseen_v4/summary.json) checked normalized overlap for the purchase training pool. This does not establish semantic independence or verify the legacy Unified training split.

| Serving path | English /280 | Arabic /280 | Overall /560 | Macro F1 | Warm p95 ms |
|---|---:|---:|---:|---:|---:|
| Multiple Unified, new web chat | 152 | 200 | 352 (62.9%) | 0.634 | 118 |
| Unified, API without mode | 152 | 202 | 354 (63.2%) | 0.638 | 22 |
| Purchase ensemble, optional | 233 | 241 | 474 (84.6%) | 0.847 | 13 |

Exactly one result with the correct category counts as a hit here. These figures do not require a correct price. Times use in-process Starlette TestClient, serial requests, one math thread, excluding the first v4 request. They exclude network and browser rendering. No load or device performance claim is warranted.

| Purchase ensemble recall | English | Lebanese Arabic |
|---|---:|---:|
| Bills | 90% | 95% |
| Entertainment | 75% | 85% |
| Food | 90% | 80% |
| Health | 95% | 90% |
| Other | 77.5% | 87.5% |
| Shopping | 77.5% | 75% |
| Transport | 77.5% | 90% |

Only 8 of 14 cells reach the project's 85% goal. Each sentence moves a cell by 2.5 points. The ensemble needs two more correct answers for 85% overall, which would still leave weak categories. Collect independent notes from multiple writers and report uncertainty by writer and scenario before claiming consistent 85% performance.

## What breaks

1. **Wrong direction or no expense.** Both splitters returned candidates on 15/24 deliberately difficult no-spend inputs. Multiple Unified marked five of those Accepted, including “The pharmacy refunded me $12” as Health for $12 and “Coffee was free today” as Food. The ensemble labels even punctuation and emoji as Shopping. Its prediction path lacks the zero-feature check used by Unified. A review flag is not a transaction detector. Add explicit expense, refund, income, question and unknown outcomes before classification. Require confirmation for ambiguous messages.
2. **Incorrect amounts and boundaries.** On 16 challenging price notes both split modes got 10/16 ordered amount-currency sequences right. Including categories the ensemble passed 9/16 and Multiple Unified 8/16. “Two sandwiches at $3 each, total $6” produced $3 and $6 as separate expenses. “دفعت مليون وميتين وخمسين ألف ليرة للموتور” became three purchases. “2 cinema tickets for $20” lost the price. Parse compound numbers, dual dollars, unit prices, totals and shares before splitting. Test with exact numeric values and currency. Never sum ambiguous candidates automatically.
3. **Review policy.** Multiple Unified returned one Accepted prediction on 268 v4 notes, 46 wrong (82.8% correct). The table correction control in workspace.js is conditional on Needs review. Allow edits even on Accepted rows. The CSV export matched Unified on 560/560 and preserved IDs, text, order and a colliding header. Its 60% threshold accepted 257 rows, 43 wrong (83.3% correct), well below the policy's 95% validation aim. The policy hash matches the active Unified model. The ensemble flags all 561 outputs for review. Even among 352 single predictions scoring at least 0.90, 16 were wrong. Recalibrate each mode on separate validation data and report accepted precision and coverage together.
4. **Different defaults.** New chats set multiple in app/violet_v3_web/workspace.js. Requests without a mode default to unified in app/violet_v3.py. Batch uses Unified via src/unified_review.py. The ensemble requires purchases explicitly. Show the model version in every output and compare a reviewed rollout before changing defaults. Never advertise 84.6% as default web accuracy.
5. **Generalization.** One adjacent character swap per v4 note dropped ensemble accuracy from 474 to 448/560 (80%). On 14 short phrases it got 13 correct. With six unrelated contexts per phrase it got 68/84. Movie tickets outside a hospital became Health. This is a small paired diagnostic, not 98 independent transactions. On 42 newly authored mixed notes the ensemble got 40 and each legacy path 37. Mixed training rows are absent from the purchase script's base sampling loop. Expand evaluation to Arabizi, real spelling variation, voice transcripts and unseen merchants.
6. **Reproducibility.** Python unittest discovery passed 29/30. The scenario tampering test cannot build its fixture without data/unified_expenses.csv. Restore the intended source with provenance. The purchase checkpoint, training scripts and benchmarks are untracked in this checkout, and the training script depends on prepared files in tmp/retrain_v2. Publish a versioned manifest with data hashes, model hashes, training command, dependency lock, review policy and rollback target. Check a clean installation before delivery. The mobile directory lacks pubspec.yaml, lib and assets. Flutter tests could not be completed. Verify the intended checkout before claiming Android parity.

## Positive checks and model tradeoffs

All 12 HTTP contract checks passed, including bad JSON, invalid modes, input bounds, CSV preview, encoding and column validation. On 16 multi-expense probes, exact ordered category, amount and currency passed 14 times for the ensemble and 15 for Multiple Unified. Both had 15 correct price sequences. Single-note extraction returned one item on 559/560. This says little about whether every span and price was correct.

On the 559 correctly segmented v4 notes, focused-text correct counts were logistic regression 472, ComplementNB 451, neural network 475, logistic plus Bayes 468, logistic plus neural 475, and all three 474. The network contributed six additional correct answers to the two classical models. The full blend has no demonstrated advantage over the network alone here. Raw text scored 475 for the blend. Avoid selecting a winner on this test. Evaluate changes on validation data and freeze a new blind test. The neural training loop stops on training loss and has no independent validation-based checkpoint selection.

## Release plan

- First prevent false expense creation, handle refunds, resolve total versus unit price, and support correction of every field. Add the failures as regressions. Reserve a new independent test set.
- Next compare the candidate default and CSV path on the same validation cohort. Gate on category recall by language, false expenses, exact monetary accuracy, accepted precision and review workload. Use the project's 85% category target and validate the existing 95% acceptance aim. Agree on monetary error tolerance with the product owner.
- Before release, restore missing sources, test a clean build, measure concurrency and device latency, and verify privacy and retention behavior. Monitor user corrections and model drift without storing raw financial notes by default. Browser interaction, mobile runtime, external services, production traffic and privacy compliance were outside this local audit.

## Reproduce from project root

Run with the existing project environment and v4 checkpoint. Results are written here. These commands do not retrain.

~~~powershell
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe -X utf8 -m experiments.retrain_v2.readiness
.venv/Scripts/python.exe -X utf8 -m experiments.retrain_v2.readiness_components
.venv/Scripts/python.exe -X utf8 -m experiments.retrain_v2.readiness_batch
~~~

[Metrics and contracts](summary.json) · [Purchase predictions](purchases.json) · [Web default](multiple.json) · [Single Unified](unified.json) · [Batch](batch.json) · [Component and context results](components.json) · [Probe definitions](../../../experiments/retrain_v2/readiness_cases.txt)
