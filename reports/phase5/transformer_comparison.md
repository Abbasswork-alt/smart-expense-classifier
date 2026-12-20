# Phase 5 transformer comparison

All figures use the same 2,100 synthetic purchase spans, including 700 per language. The Arabic slice includes generated Lebanese and other Arabic phrasing. Epoch selection uses validation macro-F1. These scores describe validation performance.

| Model | Checkpoint | Overall F1 | Arabic F1 | Mixed F1 | English F1 | Conversational F1 |
|---|---|---:|---:|---:|---:|---:|
| Unified | unified | 59.63% | 65.53% | 58.03% | 54.79% | 56.39% |
| Pilot blend | blend25 | 69.89% | 72.14% | 67.77% | 69.63% | 68.40% |
| DistilBERT | Pending | — | — | — | — | — |
| XLM-RoBERTa | Pending | — | — | — | — | — |
