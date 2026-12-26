# How Violet turns a note into expenses

## 1. Start with the result

Type `i payed 10 for both coffe and doctor` with Groq off. Before looking at code, ask two questions. Who decided there were two purchases? Who decided coffee belongs to Food?

| Purchase | Amount | Currency | Predicted category | Mean score |
|---|---:|---|---|---:|
| coffee | 10 | unspecified | Food | 72.10% |
| doctor | 10 | unspecified | Health | 99.90% |

The **parser** is Python code that reads the structure of the sentence. It creates two purchases and assigns prices. The **classifier** is trained software that predicts a category for each purchase. The web page adds the amounts. These are separate decisions. If the amount is wrong, inspect the parser before changing the model.

```text
Browser sends one note
        ↓
Python extracts two records
        ├── coffee ── 10 ── unknown currency
        └── doctor ── 10 ── unknown currency
                ↓
        Item text only ──→ optional Groq rewrite
                ↓
        Exact name lookup → numeric features → three classifiers
                ↓
        Average each category's scores and pick the highest
                ↓
        Attach the original prices, apply review rules
                ↓
Browser displays two rows and can sum them to 20
```

**Important assumption.** In everyday English, “10 for both” can mean 10 altogether. The requested rule assigns 10 to each, making 20. This is a product decision. The sentence alone cannot prove the buyer spent 20. Use explicit prices for a demo where the total must be unambiguous.

## 2. Follow the request from the browser

Open [workspace.js](app/violet_v3_web/workspace.js#L440). The browser gathers the selected mode, the note and the Groq checkbox. This line packages them as JSON, a text format both JavaScript and Python understand.

```js
body: JSON.stringify({mode: turn.mode, description: turn.description, grok_review: turn.useGrok}),
```

The browser sends this to `POST /api/analyze`. An API endpoint is the address where the server accepts a request. In [classify_note](app/violet_v3.py#L58), the Starlette server reads the JSON and defaults to `purchases`. The purchase-only app rejects other modes. The full studio also exposes older models and comparison modes.

```python
args = (simplify_items,) if mode == "purchases" and body.get("grok_review") is True else ()
result = await run_in_threadpool(analyze, body.get("description"), mode, *args)
```

With the box checked, Python passes a function called `simplify_items` into [analyze](src/violet_v3_models.py#L246). Otherwise it passes no extra function. The thread pool lets the server run this work outside the asynchronous request loop.

## 3. Find purchases and amounts

Read [extract](src/conversation.py#L450) first. It calls smaller functions in the same file. A regular expression is a pattern for matching text, such as a number followed by a currency.

| Function | Job | Example |
|---|---|---|
| [prices](src/conversation.py#L72) | Locate amounts, currencies and their positions | $4 means 4 USD |
| [clause_spans](src/conversation.py#L282) | Find possible purchase boundaries | coffee for $4 and a shirt for $16 |
| [positive_range](src/conversation.py#L371) | Keep the portion that describes spending | A plan or cancellation may produce no expense |
| [focus](src/conversation.py#L396) | Isolate the words useful to the classifier | Remove payment wording and prices where possible |
| [extract](src/conversation.py#L450) | Assemble records and handle exceptions | Personal shares, corrections, repeated entries and receipt totals |

In [the special pair rule](src/conversation.py#L511), the parser already has one price. It checks the words before that price for forms including `paid`, `payed` and `spent`. It looks after the price for `for both (first item) and (second item)`. Parentheses capture the two pieces of text. The loop runs once for each group and reuses the same price. It corrects `coffe` to `coffee` here. This branch skips the ordinary focus step.

Both records point to the same original number. Their item positions point to different words. The returned resolution is `price_per_item`. A missing currency stays unknown. Explicit total wording such as “altogether” blocks this special rule, but that does not tell Violet how to divide a combined bill.

**Why the screenshot originally had one row.** Groq received one item containing two ideas. Even a perfect spelling rewrite would still return one item because the rewrite must preserve the list length. The fix had to happen before Groq.

## 4. Understand Groq and spelling

The provider is **Groq**. The old spelling survives in [grok_review.py](app/grok_review.py#L9) and the request field `grok_review`. The local configuration inspected for this guide selects `openai/gpt-oss-120b`. Environment variables can override the file. This is separate from the saved expense classifier.

1. [analyze](src/violet_v3_models.py#L259) builds a list of extracted item descriptions.
2. [simplify_items](app/grok_review.py#L62) asks the hosted language model to fix spelling and simplify into English while keeping the same order, count and meaning. For example, an illustrative rewrite is `["قهوة", "doctor"]` → `["coffee", "doctor"]`.
3. [_complete](app/grok_review.py#L9) sends instructions and input to Groq over HTTPS. The server reads the key and model from environment variables or the project .env file. Keep the key out of slides, logs and browser code. Item text can include personal information.
4. Python accepts a JSON list of the expected length with nonempty strings up to 512 characters after trimming. Invalid output or an unavailable service falls back to the local descriptions. These checks cannot prove the meaning or order stayed correct.
5. The local classifier scores the resulting text. Prices stay in the extracted records. In other studio modes, [review_note](app/violet_v3.py#L70) can instead send the full note for a separate summary.

### Which spelling mechanisms actually run?

| Mechanism | When it runs | Example and code |
|---|---|---|
| Parser rule | Matching pair wording | [payed and coffe](src/conversation.py#L511) are handled in this particular pattern |
| Groq rewrite | Only when enabled in purchase chat | [simplify_items](app/grok_review.py#L62) can simplify a phrase |
| Exact aliases | Local scoring, including CSV | [86 mappings](data/purchase_aliases.json) include coffe → coffee, قهوه → coffee and a shirt → clothing shirt |
| Character patterns | Every model prediction | Shared letter fragments can help with an unfamiliar typo without rewriting it |
| Experimental dictionary | Pilot only | [correct_purchase_text](src/purchase_spelling.py#L11) replaces individual tokens such as shrit → shirt |

The [alias lookup](src/violet_v3_models.py#L204) uses `aliases.get(text.strip().casefold(), text)`. It removes outer spaces and ignores case for lookup. If the **whole phrase** has no entry, it preserves the input. A rule for “shirt” therefore leaves “shirt printing service” alone. An alias supplies better wording, never a guaranteed category. The UI model text can show the wording before this internal lookup.

The [dictionary pilot](experiments/retrain_v2/local_spelling.py) exposed a problem. Fixing a typo could make the classifier worse, and token replacement could change a merchant name. Earlier tests fell from 14 to 13 exact notes out of 16. After alias changes, the same set reached 16/16 with or without that dictionary. This is why a successful example does not establish that the pilot improves new notes.

## 5. How the local model learned

**Training** uses examples with known answers to learn patterns. **Inference** applies those saved patterns to a new note. Sending a message or choosing a dropdown category does not run the training script.

Open [purchases.py](experiments/retrain_v2/purchases.py#L13). The training recipe creates variations of labeled items, including distracting context such as “near the bus station”. It samples 12,000 English and 12,000 Arabic training rows, mixes in curated examples and repeats selected groups to give them more influence. These are ingredients of the recipe, not a count of unique real purchases.

In [the training block](experiments/retrain_v2/purchases.py#L58), `texts` holds examples and `y` holds correct categories. The vectorizer converts text to numbers.

```python
x=vector.fit_transform(texts)
# Inside the loop over classifiers
head.fit(x,y)
```

Imagine a spreadsheet with one row per example and one column per text pattern. A **feature** is one such column. The saved vectorizer produced 36,682 columns in the local check. Most entries for a single word are zero.

- Word features capture words like “coffee”.
- Character features capture sequences of 3 to 5 characters within word boundaries. “coffee” and “coffe” share “cof”, “off” and “ffe”. The model can use those clues even when a full word is unfamiliar.
- TF-IDF gives weight to patterns based on their frequency in the text and how common they are across training examples. A pattern found almost everywhere is usually less informative.
- FeatureUnion joins both sets of columns. Character features have a multiplier of 1.0 and words 0.85. These are input weights. Each classifier still has an equal vote in the score average.

The script saves the vectorizer and three trained classifiers together in `models/retrain_v2/purchases.joblib`. This saved package is called a checkpoint. [checkpoint](src/violet_v3_models.py#L39) loads it for use.

## 6. How the three classifiers make one prediction

An **ensemble** combines several models. Each one receives the same numeric row and scores Bills, Entertainment, Food, Health, Other, Shopping and Transport.

| Classifier | Beginner explanation | Coffee → Food | Doctor → Health |
|---|---|---:|---:|
| Logistic Regression | Adds learned positive and negative weights for clues in the text | 72.571% | 99.698% |
| Complement Naive Bayes | Compares clues with patterns common in the competing categories | 67.649% | ≈100% |
| MLP neural network | Combines clues through a hidden layer of 32 units to learn more complex patterns | 76.092% | 99.992% |
| Mean from the saved model | Average for the indicated category | **72.104%** | **99.896%** |

Read [purchase_predictions](src/violet_v3_models.py#L204) and [purchase_result](src/violet_v3_models.py#L236). These are the key lines, taken from the two functions.

```python
x = vector.transform(inputs)
probabilities = sum(head.predict_proba(x) for head in heads) / len(heads)
label = max(scores, key=scores.get)
```

At prediction time, `transform` reuses the learned columns. Each `head` is one classifier. For coffee, add 72.571, 67.649 and 76.092, then divide by three. Do the same for each of the six remaining categories. Food has the largest mean. This is called **soft voting**. If the feature row is entirely zero, the code returns no scores and purchase chat can omit that row.

The score ranks possible labels. A score of 72% does not establish that 72 out of 100 similar predictions will be right. That would require a separate calibration study.

## 7. Review, ambiguity and totals

- [Review rules](src/violet_v3_models.py#L270) handle bare مسخن because it could mean a dish or a heater. The app clears the prediction and asks what the user meant. A dish maps to Food and a heater to Shopping. The amount stays attached. Explicit wording can resolve it directly.
- [Typed clarification](app/grok_review.py#L54) sends the reply to Groq when enabled. Only DISH and HEATER map to categories. An unclear answer stays unresolved. The [browser](app/violet_v3_web/workspace.js#L310) also offers buttons.
- [Low-score confirmation](app/violet_v3_web/workspace.js#L448) is optional. Below 0.75, an eligible prediction gets a question. With the measured local scores, coffee would prompt and doctor would not. The general “Needs review” status can still appear for either.
- [Sum expenses](app/violet_v3_web/workspace.js#L117) uses the current chat, prefers a confirmed category, then the prediction, then Unclassified. It groups by currency and counts missing amounts separately. Unknown currency has its own group.
- [CSV](src/violet_v3_models.py#L216) uses the same local scoring function but expects one purchase per row. A multi-item row gets a review message instead of being expanded. It bypasses the chat Groq rewrite.

## 8. Demo and developer questions

Run this from the repository root in PowerShell. It uses the saved model locally without contacting Groq.

```powershell
@'
from src.conversation import extract
from src.violet_v3_models import analyze
note = "i payed 10 for both coffe and doctor"
for item in extract(note):
    print(item.model_text, item.price, item.resolution)
for row in analyze(note, "purchases")["results"]:
    print(row["description"], row["amount"], row["category"], round(row["score"] * 100, 2))
'@ | .venv\Scripts\python.exe -
```

**What should we change if something goes wrong?**

| Symptom | First check |
|---|---|
| Two purchases became one | Print extract(note) and inspect the clause boundaries |
| Correct item, incorrect amount | Inspect prices, the original amount positions and resolution |
| Correct items but incorrect rewrite | Compare Groq on and off, then check aliases |
| Correct text but wrong category | Inspect the seven scores and training examples |
| Correct rows but wrong total | Check confirmed categories, currencies and the current chat |

**How accurate is it?** The [catalog report](reports/purchase_vocabulary.csv) covers 2,499 known forms. The recorded match on all of them followed targeted fixes. In the [novel-note experiment](experiments/retrain_v2/novel_note_check.py), 7 of 12 held-out notes passed before additional fixes used those examples. Later replay results are useful regression checks. To estimate accuracy for new users, freeze the code and test fresh independently labeled notes. Measure item splitting, amounts and categories separately, then count fully correct notes.

**Practice explanation.** “Violet first turns a message into individual purchases using Python rules. It can ask Groq to clean up the item descriptions. We then look up known wording, turn each item into numeric features and average three local classifiers’ scores. The app keeps the amount separate, asks for clarification when needed and sums the results by currency.”

**First exercise.** Change the demo note to `Bought coffee for $4 and a shirt for $16`. Predict the two amounts and categories before running it. Then explain why both examples total 20 but only the second one can be called 20 USD.
