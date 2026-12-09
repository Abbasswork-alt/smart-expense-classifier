# What the deployed errors suggest

Read the measured [cohort results](analysis.md), [confusion cells](confusions.csv),
[per-category metrics](per_category.csv), and exact descriptions in [errors.csv](errors.csv)
together. The 7,595 bank rows, 133 original everyday notes, and 24,000 generated
everyday scenarios have different origins. Bank and generated scenarios are synthetic;
the original authored notes were explored during development. None measures fresh
authentic accuracy. The four deployed classifiers disagree on 4,591 held-out rows.

The following are exact descriptions from errors.csv. A location or nearby activity
may compete with the purchased item in word/character TF-IDF features. This is an
interpretation of observed predictions, not a measured causal feature attribution.

| Actual description | Expected | Observed error and comparison |
|---|---|---|
| خلال فراغ بجدولي، عم دون تكلفة سلطة جاهزة وخبز من ركن الأكل بالمطار، حتى آكل وأنا ناطر موعد الطيارة. | Food | Standalone Unified: Transport; all three comparison classifiers: Food. |
| قبل ما روح التقي بأهلي، عم دون تكلفة فاصوليا ورز من دكان المواد الغذائية، حتى عبي خزانة المونة. | Food | Standalone Unified: Transport; all three comparison classifiers: Food. |
| قصّيت تذكرة الترام من الآلة | Transport | Standalone Unified: Entertainment; all three comparison classifiers: Transport. |
| Rain jacket for the hiking trip | Shopping | All four: Transport. |
| شريت مرآة طويلة من معرض الأثاث | Shopping | Standalone Unified: Food; all three comparison classifiers: Shopping. |
| وأنا بالحي مع أخي المصاري راحت على مظلة مطوية من محل البضائع العامة حتى ما اتبلل وأنا ماشي بالمطر | Shopping | All four: Food. |
| وأنا بالحي مع أخي المصاري راحت على مواد نظافة شخصية يومية من قسم البيع بالصيدلية حتى عبي أغراض النظافة العادية بالحمام | Shopping | Standalone Unified: Health; all three comparison classifiers: Other. |
| Pita and hummus to take away | Food | All four: Shopping. |
| Deposit for a room at a guesthouse | Other | All four: Entertainment. |

## Frequent confusions and focused additions

* **Meals versus travel.** Standalone Unified makes 703 Food → Transport errors on
  generated scenarios. Of these, 335 descriptions contain `airport` or `مطار`
  (case-insensitive substring search). This subset is a text-pattern count, not a
  separately annotated airport cohort; the other errors include groceries and coffee.
  Add reviewed Lebanese Arabic, English and naturally mixed notes pairing airport
  meals with airport taxi fares, and cafe purchases with travel destinations. Keep
  the location constant while changing the purchased item. The airport food example
  above shows the comparison bundle can resolve some of these cases.
* **Transport tickets versus entertainment admission.** The original tram note is
  one concrete Standalone error. Its reference to a ticket plausibly competes with
  entertainment vocabulary, but this report does not establish that mechanism. Add
  tram, bus and train ticket purchases alongside cinema, theater and museum admission,
  including colloquial `قصّيت تذكرة`. A cinema ticket is a proposed contrast example,
  not an observed frequent error here. The generated error file contains no tram or
  cinema matches under those English/Arabic terms.
* **Objects versus food.** Comparison Logistic Regression and Hard Voting each have
  578 generated Shopping → Food errors. For Logistic Regression, 428 of those rows
  contain `umbrella` or `مظلة`. The remaining 150 should not be described as umbrella
  errors. The original mirror and rain-jacket examples also show failures on the
  purchased object. Add reviewed purchases of umbrellas, mirrors, cookware and
  reusable dishes beside groceries from the same kinds of shops. Pair a ceramic
  plate with a plate of pasta as a targeted probe; no generated Shopping error in
  this file matches `plate`, `ceramic`, `صحن` or `خزف`. The separate
  [earlier ceramic-plate probes](../scaled_v1_comparison/plate_probes.json) record
  the comparison SVM's English failure; they are development probes, not this
  held-out confusion count.
* **Pharmacy retail versus treatment.** SVM makes 422 generated Shopping → Other
  errors, of which 415 contain `pharmacy` or `صيدلية` (including `الصيدلية`). Ordinary
  toiletries at a pharmacy are Shopping under the project rules. Add shampoo,
  toothbrush and soap purchases alongside prescriptions and medical procedures,
  retaining the same merchant context. The Arabic example above shows why merchant
  context alone is insufficient.
* **Short or ambiguous notes.** All four miss the pita/hummus and English guesthouse
  deposit notes. Add independently labeled takeaway-food notes and accommodation
  deposits with clear purchase context. For bank-like strings such as
  `[debit] GODADDY #6350 SAN DIEGO` (Shopping → Food for all four), review the source
  label and merchant context before adding examples: the string alone may not
  identify the purchased good or service reliably.

These are recommendations for a later approved data iteration. No weights were
changed. Keep translations and paraphrases of each purchase meaning in one split,
retain this held-out audit for reporting, and reserve the permissioned independent
benchmark for one frozen evaluation. Thousands of generated phrasing variants are
not thousands of independent purchase meanings or real contributors.
