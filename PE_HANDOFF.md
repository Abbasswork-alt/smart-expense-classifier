# Purchase ensemble handoff — 21 December 2026

Continue with **Purchase ensemble (PE)** as the default Violet v3 mode. The user's priority is short, natural Lebanese Arabic, English, and mixed expense notes. A correct result has the right purchase count, category, amount, and currency.

## Model comparison

Both modes ran on identical notes through `src.violet_v3_models.analyze`. The mode IDs are `purchases` for PE and `semantic` for Encoder + NN + Unified.

| Benchmark | PE | Encoder + NN + Unified |
|---|---:|---:|
| English category | 234/280 (83.6%) | 205/280 (73.2%) |
| Arabic category | 241/280 (86.1%) | 215/280 (76.8%) |
| Combined category | 475/560 (84.8%) | 420/560 (75.0%) |
| Complete note | 115/124 (92.7%) | 110/124 (88.7%) |

For the category test, read `data/benchmark/purchase_unseen_v4.txt`. Each bracketed heading supplies the expected category. Score the English and Arabic sides of each subsequent pair separately. A hit requires exactly one returned row with that category. PE led by 55 notes, or 9.8 percentage points. Shopping accounted for the largest difference (61/80 versus 43/80).

For the complete-note test, use `data/benchmark/phase1_fresh.txt` and `data/benchmark/phase1_followup.txt`. Compare the full ordered list of (category, amount, currency) against the labeled list, including empty lists. Both modes use the same purchase parser. These project benchmarks do not measure independent real-user accuracy.

## Changes and verification

- Restored the local encoder and tokenizer from the transfer archive. Rebuilt the missing Phase 5 and bilingual models with the project's frozen splits and training scripts. All four previously disabled modes returned predictions.
- Updated `src/conversation.py` to attach a driver payment to its taxi ride, distinguish a separate coffee purchase, and handle free-item clauses in the tested notes.
- Added unit-price handling for common English items and Arabic cinema phrases. `حضرت فيلمين بالسينما، كل فيلم بـ ٢٠ دولار` returns one Entertainment purchase for 40 USD. `حضرت فيلمين بالسينما ودفعت ٢٠ دولار بالمجموع` returns one for 20 USD. A missing count leaves a recognized unit price unresolved.
- Added regressions in `tests/test_attachment.py`. All 25 targeted tests passed. All ten conversational examples also matched their expected results through the live PE API. The parser changes did not retrain PE.

## Local commands

Run in PowerShell from the project root. The existing virtual environment lives one directory above it.

```powershell
cd "C:\Users\User\Desktop\abbass\smart-expense-classifier"
..\.venv\Scripts\python.exe -m unittest tests.test_attachment tests.test_conversation tests.test_phase1
..\.venv\Scripts\python.exe -m uvicorn app.violet_v3:app --host 127.0.0.1 --port 8543
```

Open [Violet locally](http://127.0.0.1:8543). If it already responds there, use the running server.

## Next step

Collect fresh, labeled short notes, particularly Lebanese Arabic and Arabic–English purchases. Write the expected rows before looking at predictions. Investigate wrong counts or amounts in the shared parser. Investigate wrong categories in PE after verifying the extracted purchase text. Keep new evaluation examples separate from training and from the regression cases already used to tune the parser.
