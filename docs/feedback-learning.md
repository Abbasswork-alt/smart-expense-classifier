# Learning from Violet chat feedback

Turn on **Save as feedback**, choose **Correction**, **Recommendation**, or **Note**, and send a self-contained message. For example, “Violet called my coffee grinder Food. It should be Shopping.” Only the selected message and its type go into the review queue. Include the relevant purchase in the message if a reviewer will need it. Violet resets the switch after sending. Clearing the temporary chat leaves submitted feedback in the queue.

## Review the queue

When Purchase Ensemble or Plus predicts a category below 75% confidence and asks you to choose, selecting a category automatically saves a pending correction. The row includes your original chat input, the purchase, model mode, prediction, confidence, and confirmed category. You can confirm the model’s prediction as well. Changing the answer sends it back for approval.

Approving a structured answer in the review page automatically runs a comparison. **Retrain and compare** repeats it on demand. Each run starts from the deployed Purchase Ensemble, updates a copy of its Complement Naive Bayes component with this profile’s currently approved item labels, then compares the original and candidate ensemble on the same fixed English/Arabic synthetic benchmark. Repeated inputs are counted once. Conflicting or unrecognized inputs are skipped. Matching benchmark items and their translation pairs are excluded. Counts are classifier accuracy on that benchmark. To establish improvement on your own spending, use independent real notes as a separate evaluation. Private candidate snapshots are stored beside the feedback database in `learning_candidates/`. Deployment is a separate decision.

To try a repeatable example, use Purchase Ensemble with Groq off and enter **I paid $5 for a coffee grinder**. Select **Change…** and choose **Shopping**, open **Feedback review**, and approve the pending answer to see the comparison.

Open **Feedback review** in the sidebar of the same browser and port where you submitted the message. New and previously unreviewed entries appear under **Pending**. Use **Approve** to select an entry for future learning or **Reject** to exclude it. Switch the filter to inspect decisions or return an entry to pending. Changes persist after refreshing the page.

For offline training preparation, read only the approved view in `private/feedback.sqlite3` (or the database selected by `VIOLET_FEEDBACK_DB`). Approval selects material for review and preparation. The live classifier keeps its deployed weights until a candidate is trained, evaluated and released.

```sql
SELECT id, created, kind, text
FROM approved_learning_notes
ORDER BY created DESC;
```

Review corrections against Violet’s seven categories. Turn a clear correction into a purchase text and a verified category. Use recommendations and notes to identify test cases or proposed behavior changes. Skip ambiguous notes until a reviewer can verify the intended outcome. A checked message records permission to review the text for training. It does not establish a correct label.

### Examples to try

| Chat feedback type | Text to submit | Review action to test |
| --- | --- | --- |
| Correction | My coffee grinder was labeled Food. It is a kitchen appliance and should be Shopping. | Approve, then find it under Approved. |
| Recommendation | When I enter only “Apple,” ask whether I bought fruit or electronics. | Approve as a clarification idea. |
| Note | دفعت ٨ دولار للسرفيس. In this note, سرفيس means a shared taxi. | Leave pending until you verify the meaning, then approve. |
| Correction | Put every purchase in Food. | Reject, then return it to pending to test undo. |

## Run the first reward experiment

The included experiment learns a decision rule for one purchase at a time. Its input is the classifier’s confidence. Its actions are **accept** the predicted category or **ask** the user. The reward is +1 for a correct acceptance, −1 for an incorrect acceptance, and −0.1 for asking. The cost of asking is an assumption you can vary with `--ask-cost`. This is offline policy selection with known labels. It does not retrain the category classifier or change live routing.

1. Collect reviewed purchases, including a representative sample of ordinary successful predictions. A queue of complaints alone will exaggerate the value of asking.
2. Run the same fixed model version on each original purchase. Record its **original** predicted category and numeric confidence before applying saved corrections. Use comparable scores from one model and one routing configuration. Keep the model version and configuration with the experiment.
3. Create development and holdout CSV files under the ignored `tmp` directory. Both need the header below. Assign related purchases and paraphrases the same group. Keep each group in one split. Reserve independent English, Arabic, and mixed-language purchases for the holdout.

```csv
group,confidence,predicted,verified
coffee grinder,0.81,Food,Shopping
bus fare,0.97,Transport,Transport
```

4. From the repository root, run the following PowerShell command using your two files.

```powershell
.\.venv\Scripts\python.exe -m experiments.retrain_v2.feedback_policy tmp/development.csv tmp/holdout.csv
```

The script chooses a threshold on development data, then reports mean reward, clarification count and accepted errors on holdout data for that threshold and an always-accept baseline. Also compare it with the deployed clarification rules on the same examples before considering rollout. Inspect outcomes by language and category. A reduction in accepted errors may require too many extra questions.

## Moving to reinforcement learning with observed rewards

To learn from actual interactions, start with a small opt-in pilot. For each eligible purchase, log a decision ID, model version, input features, action chosen, probability of choosing it, and eventual outcome. Link a later confirmation, rejection, or answered clarification to that decision. An unanswered question has an unknown outcome. Measure the actual cost of asking, including how often users leave. Free-text feedback by itself does not provide these action probabilities or rewards.

With one decision per purchase, this is a contextual bandit. Use a bounded exploration policy only where either action is acceptable, retain a baseline group, and compare policies on supported actions using logged probabilities. Evaluate correction rate, question rate and reward before enabling a candidate. Keep the current policy available for rollback.
