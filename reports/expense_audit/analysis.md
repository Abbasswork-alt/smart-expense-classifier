# Held-out errors

Counts in parentheses are the most frequent off-diagonal cell. The denominator for accuracy is every row in that cohort.

| Cohort | Saved classifier | Accuracy | Most frequent confusion |
|---|---|---:|---|
| generated everyday | Standalone Unified | 79.09% | Food → Transport (703) |
| generated everyday | Linear SVM | 92.16% | Shopping → Other (422) |
| generated everyday | Logistic Regression | 91.81% | Shopping → Food (578) |
| generated everyday | Voting (Hard) | 92.11% | Shopping → Food (578) |
| legacy bank | Standalone Unified | 99.63% | Shopping → Other (9) |
| legacy bank | Linear SVM | 99.61% | Food → Transport (10) |
| legacy bank | Logistic Regression | 99.59% | Shopping → Other (12) |
| legacy bank | Voting (Hard) | 99.55% | Shopping → Other (13) |
| legacy everyday | Standalone Unified | 90.98% | Transport → Entertainment (2) |
| legacy everyday | Linear SVM | 91.73% | Transport → Other (3) |
| legacy everyday | Logistic Regression | 93.23% | Other → Entertainment (2) |
| legacy everyday | Voting (Hard) | 93.23% | Other → Entertainment (2) |

The four models disagree on 4,591 rows. See errors.csv for the exact text and each prediction.

Read [error interpretation and focused data recommendations](interpretation.md) alongside these measured counts. That maintained report is preserved across reruns.
