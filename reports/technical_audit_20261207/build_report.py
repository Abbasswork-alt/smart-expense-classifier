"""Build the audit report from measured evidence. Does not edit project sources."""
from collections import Counter
from datetime import datetime
import html
import json
from pathlib import Path
import sys
import mistune

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
issues=[]
def issue(id,title,severity,kind,location,problem,evidence,cause,conditions,impact,fix,test,code=''):
    issues.append(dict(id=id,title=title,severity=severity,classification=kind,location=location,problem=problem,evidence=evidence,root_cause=cause,conditions=conditions,impact=impact,recommended_solution=fix,verification_test=test,corrected_code=code))

issue('A01','Real expense generalization is unverified','High','Cannot be verified with available resources',
 'data/benchmark/README.md:3; data/scaled/v1/README.md; data/raw/transactions-synthetic.csv',
 'No verified independent authentic holdout exists. Synthetic bank records, authored examples and generated stories cannot establish performance on naturally collected expense notes.',
 'The benchmark directory contains only its guide and empty import template. The canonical audit confirms 300,000 synthetic records. The raw bank file contains 68,000 synthetic rows. No authentic accuracy was measured in this audit.',
 'The available evidence is development data and procedural augmentation, without independently sampled users, events or natural language prevalence.',
 'Any claim of production accuracy, real Lebanese Arabic coverage, robustness to new contributors, or future temporal generalization.',
 'Even perfectly reproduced 93–99% development scores may differ substantially from real traffic. Author, event and time leakage cannot be excluded for future real imports without their metadata.',
 'Collect consented, redacted original notes, independently annotate and adjudicate them, split by author/event before fitting, and freeze a new final holdout. Use prospective time separation if deployment predicts future expenses. The existing proposed 60-note collection is a pilot, not a precise seven-class certification.',
 'Freeze contributor/event IDs and artifact hashes before predictions; verify zero group overlap and a bilingual semantic-overlap review. Report per-language and per-class counts with uncertainty and abstention coverage. Do not reuse the final holdout to tune.')

issue('A02','Multiple Unified misses purchases and ordered labels','High','Confirmed bug',
 'src/violet_v3_models.py:132 purchase_boundary; :144 purchase_segments; :156 analyze',
 'The rule splitter misses noun-list purchases and sometimes splits narrative text incorrectly. A single-label classifier applied to the resulting chunks cannot correct missing boundaries.',
 '"paid for Netflix and coffee" returns one Food purchase. A new fixed-seed validation reservoir of 180 synthetic multi-purchase messages yielded 174 correct counts but only 112 correct complete ordered category sequences: Arabic 44/60, English 30/60, mixed 38/60. Exact annotated event text plus labels matched 0/180; outer context contributes to that strict span result. Gold event texts alone had 411/467 correct labels. See semantic_diagnostics.json and behavior.json.',
 'Boundaries depend on learned connector strings and a limited purchase-verb regex. There is no trained event extractor, and gold-event classification remains imperfect even with oracle boundaries.',
 'Noun lists, unseen conjunctions, clauses sharing a verb, same-category purchases, or semantic ambiguity in a segment.',
 'Incorrect purchase counts and category sequences can silently distort downstream expense records. Segmentation-count accuracy overstates integrated correctness.',
 'Define the intended purchase unit, train and evaluate span/boundary extraction separately from per-event classification, then evaluate the integrated ordered output. Until acceptance gates pass, present this as an experimental helper with an explicit review path. Increasing single-label training volume alone does not train a boundary detector.',
 'Add fixed English/Arabic/mixed fixtures for shared verbs, repeated categories, negation, delimiter ambiguity and false splits. Measure ordered sequence exact match, event/span precision/recall/F1, and classification on gold spans. Keep strict text-span and user-facing purchase correctness separate.')

issue('A03','Training preflight accepts invalid class and source coverage','High','Confirmed bug',
 'experiments/train_unified.py:23 read_dataset; :29–36 checks; experiments/train_language_models.py:20–42 train_language',
 'Global label/source/split sets are checked, but coverage within each training and evaluation partition is not. A file may pass --validate-only while training lacks a class or contains one class.',
 'New diagnostic fixtures with no Bills in train, Food as the only training class, no Arabic validation rows, or no Bills validation rows all passed read_dataset. See behavior.json. The current real datasets contain all seven classes; this is a confirmed input-validation defect rather than evidence of a current six-class artifact.',
 'Validation aggregates over the entire CSV. evaluate later rejects an absent source, while a missing training class can yield a six-output model or solver failure. Specialist training relies on assert for uniqueness and has weaker schema checks.',
 'Manual edits, small imports, incomplete folds, extreme imbalance, or optimized Python execution disabling assertions.',
 'Delayed crashes, misleading validation success, missing output categories, or broken seven-class deployment assumptions.',
 'Use a shared explicit schema validator. Require all seven training labels, expected source coverage in each scored partition, and adequate independent groups per calibration fold. Missing evaluation classes should be rejected when the benchmark requires coverage or explicitly reported as unsupported. Replace data-safety asserts with exceptions.',
 'The malformed fixtures in behavior.py should be rejected with actionable ValueErrors; valid current files should still pass. Add fold-level fit/calibration label and group checks.',
 '''for split in ("train", "validation", "test"):
    part = rows.loc[rows.split.eq(split)]
    if part.empty:
        raise ValueError(f"Empty {split} partition")
    if set(part.source) != SOURCES:
        raise ValueError(f"Missing source in {split}")
if set(rows.loc[rows.split.eq("train"), "target_category"]) != CATEGORIES:
    raise ValueError("Training must contain all seven classes")
# Separately enforce or report evaluation-class coverage for the benchmark contract.''')

issue('A04','Dart and Python disagree on Unicode lowercasing','Medium','Confirmed bug',
 'src/text_processing.py:5 clean_text; mobile/lib/arabic_features.dart:26 encode; mobile/verify_dart.py:22; mobile/tool/check_vectors.dart:7',
 'Accepted Unicode strings can produce different feature vectors on Python and Android. The existing Dart regression helper targets Arabic assets, while the app uses Unified assets.',
 'For İSTANBUL coffee, Python cleans to "i stanbul coffee" and Dart to "istanbul coffee". Unified produced 24 versus 25 nonzero features, a maximum feature difference 0.29060784 and maximum score difference 0.01710171. No label changed in this 97-input sample. All other sampled Unified vectors matched within float32 tolerance; Arabic vectors matched. See mobile_parity.json and unicode_clean.dart.',
 'Python full Unicode lower expands U+0130 to i plus a combining dot; the current cleaner replaces that mark with a space. Dart lowercases it to plain i.',
 'Names/notes containing this Unicode character or other runtime-specific case mappings.',
 'The same saved weights can return different confidence and potentially different labels or threshold decisions across platforms.',
 'Specify a canonical cross-runtime Unicode transform. Preserve the learned Python feature contract for current weights; an explicit Dart U+0130 expansion before lowercasing is a narrow correction for this demonstrated case. A broader normalization change requires retraining and re-export. Run parity against the deployed Unified metadata as well as Arabic.',
 'Include İSTANBUL coffee, combining marks, supplementary letters, accents, Arabic vowels/tatweel and empty inputs in both vector and probability parity tests. Require matching feature indices and <=1e-6 value differences before an Android release.',
 '''// Narrow compatibility correction for the current Python cleaner.
// Validate broader Unicode behavior with the shared parity corpus.
final pythonCompatible = text.replaceAll("\u0130", "i\u0307");
final clean = unicode.nfc(pythonCompatible.toLowerCase())
    .replaceAll(_marks, '');''')

issue('A05','The documented legacy UI audit fails on the current default page','Medium','Confirmed bug',
 'tests/audit_classifier.py:72 check_demo, especially :78; app/main.py:30–38',
 'check_demo assumes the default page contains 20 English examples. The default page is now Unified and contains three multilingual examples.',
 'Calling check_demo alone, without its expensive training main(), raised AssertionError. AppTest observed Unified, three examples and a correct blank-input review warning. The failing set comparison is at line 78. See behavior.json and legacy_ui_test_detail.json.',
 'The UI changed while the older audit fixture retained its previous page assumptions. The seven discoverable unit tests do not call this script.',
 'Running the audit command documented in labeling_rules.md or using this test as a release gate.',
 'A failing gate blocks later checks and a passing unit-test discovery run gives incomplete serving coverage.',
 'Select English explicitly before checking English examples, and add a separate Unified expectation and review-policy checks. Run targeted serving tests in the standard discovery suite without refitting many models.',
 'check_demo must pass for both selected pages; changing the default page must not silently switch the test target. Include API, CSV and mobile contract coverage in CI.')

issue('A06','Standalone models remain stale after checkpoint replacement','Medium','Confirmed bug',
 'src/language_predict.py:8 load_language; src/predict.py:13,46; src/predict.py:20 _notes_model',
 'The standalone loaders cache only a language name or global object and never notice an updated artifact. Comparison models already use modification-time keys.',
 'In an isolated fixture, load_language read version one, the file was replaced by version two, and the next read still returned version one. No production model was replaced. See behavior.json.',
 'Process-lifetime caches are not keyed by artifact identity and have no reload protocol.',
 'Retraining or replacing Unified, Arabic, mixed, English, or semantic-head artifacts while the application remains running.',
 'Different workers can serve different generations; updated metrics or thresholds can be displayed with old weights.',
 'Adopt immutable version directories and a deliberate process reload, or cache a complete bundle by a verified artifact fingerprint. Keep model, features, encoder, labels and policy on the same version. Document restart requirements if hot reload is not supported.',
 'Replace only a temporary test artifact, confirm version change is observed, and verify one response never mixes policy and model versions.',
 '''@lru_cache(maxsize=4)
def _load_version(path, mtime_ns, size):
    return joblib.load(path)

def load_language(language):
    path = MODEL_PATH.parent / f"{language}.joblib"
    stat = path.stat()
    return _load_version(path, stat.st_mtime_ns, stat.st_size)
# Prefer immutable, hash-verified bundles for deployment.''')

issue('A07','Resumable checkpoints are not bound to feature identity','High','Potential risk',
 'experiments/build_scaled_comparison_notebook.py:32–38; notebooks/05_scaled_unified_model_comparison.ipynb:614–618, cell 4',
 'Checkpoint reuse tests dataset hash, feature count and estimator parameters, but not vocabulary order, IDF values, preprocessing code, feature-union settings, class mapping, folds or dependency versions.',
 'The notebook refits and saves features before deciding whether to reuse each estimator. Two feature spaces can have the same width and different meanings. Current saved validation/test metrics reproduced exactly, so stale reuse was not demonstrated for this checkout.',
 'A dimension count is treated as proof of identical feature semantics. SVM fold arrays are stored through repr, which may abbreviate large arrays.',
 'Changing cleaning, tokenization, n-grams, feature weights, library behavior or code while keeping the dataset and feature count unchanged.',
 'A loaded estimator may accept the matrix and silently apply coefficients to the wrong columns, invalidating rankings and predictions.',
 'Fingerprint the fitted feature state, ordered class list, explicit fold membership, training code and dependency lock. Store a full self-contained pipeline per immutable candidate or validate a shared feature fingerprint before reuse.',
 'Construct two equal-width vocabularies with different column meanings; reuse must be rejected. Unchanged exact fingerprints should permit reuse. Verify artifact hashes when publishing.')

issue('A08','Review policy does not verify its recorded model hash','Medium','Confirmed bug',
 'src/unified_review.py:29 review; :35 serving_threshold; reports/expense_audit/review_policy.json',
 'The policy records a model path and digest, but serving_threshold ignores them. It also accepts unvalidated threshold values, and review(NaN, .6) returns Accepted.',
 'A new policy fixture with an all-zero model hash and nonexistent path still returned 0.6. Current policy hash matches current Unified, and current measured scores are finite. See focused_checks.json and behavior.json.',
 'Only the threshold key is read and the comparison confidence < threshold is the entire review decision.',
 'Model replacement without reselecting policy, malformed policy configuration, or nonfinite scores from a future numerical failure.',
 'A validation-derived policy can silently be applied to incompatible weights; nonfinite scores can pass the acceptance branch.',
 'Load a versioned model-policy bundle, validate model digest once per version, require finite threshold in [0,1], and fail to review on nonfinite scores. Re-estimate coverage/risk on validation when changing weights.',
 'Wrong digest and NaN/out-of-range thresholds must fail clearly; NaN confidence must require review; the current matching bundle must still serve.',
 '''import math
def review(confidence, threshold):
    if not math.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Invalid review threshold")
    if not math.isfinite(confidence):
        return "Needs review", "Invalid model score"
    if confidence < threshold:
        return "Needs review", f"Confidence below {threshold:.0%}"
    return "Accepted", ""
# Also verify the policy's digest against the loaded model version.''')

issue('A09','Unified review decisions differ across serving interfaces','Medium','Potential risk',
 'app/api.py:20–23 predict; mobile/lib/expense_classifier.dart:40 classify; mobile/lib/main.dart:121; src/unified_review.py:12 decisions',
 'Violet/Streamlit/CSV expose the 0.60 review policy. The basic API returns category and confidence only, and Android displays a result without the policy or a review status.',
 'The basic API returned Shopping at 45.5061% for a ceramic-plate note; Violet returned the same score with Needs review. The current Android Prediction record contains no review field. See behavior.json. This is a contract gap, not a numerical score disagreement.',
 'Each interface implements a separate serving contract around the same model. The README currently scopes the policy to Streamlit rather than promising it on every interface.',
 'A consumer assumes API or Android outputs satisfy the same review rule as the web workspace.',
 'Low-confidence outputs may be automatically booked by one client while being flagged by another.',
 'Define one explicit output schema containing category, score kind, confidence, model version and review status. Either implement the same policy across Unified clients or make the different contract explicit at each integration.',
 'Replay valid, blank, zero-feature and low-confidence fixtures across API, web batch, standalone and Android; verify identical classification and declared review semantics.')

issue('A10','Comparison SVM calibration sees fold-held-out TF-IDF statistics','Medium','Confirmed methodological error',
 'experiments/build_comparison_notebook.py:60–72; notebooks/05_scaled_unified_model_comparison.ipynb:216–228, cell 2',
 'TF-IDF is fitted on all outer training rows before inner calibration folds are made. Consequently each inner fitting estimator uses vocabulary and IDF informed by its calibration rows.',
 'The first expanded fold has 143,862 fit and 73,290 calibration rows with zero shared families, but globally fitted terms such as pmt guaranteed occur in calibration examples and not in that fold fit corpus. See semantic_diagnostics.json.',
 'Calibration wraps only LinearSVC over precomputed features, instead of a pipeline that refits text transformations within each inner fold.',
 'Comparison SVM and the calibrated SVM members of hard/soft voting in notebooks 04 and 05.',
 'Inner calibration is not fully out of sample with respect to preprocessing. The magnitude or direction of probability bias is unmeasured. This does not demonstrate leakage from the outer validation or test partitions, whose scores reproduced.',
 'Calibrate a text Pipeline containing cloned TF-IDF and LinearSVC with family-aware folds, or use an independent calibration set after fitting features and the classifier. Preserve train-only feature selection for each relevant fold. See scikit-learn common-pitfalls and calibration references below.',
 'Use a token confined to an inner calibration fold and assert it is absent from that fold estimator vocabulary. Re-evaluate probability metrics on untouched outer validation.',
 '''base = Pipeline([
    ("features", clone(feature_template)),
    ("classifier", LinearSVC(C=2, random_state=42)),
])
calibrated = CalibratedClassifierCV(base, cv=family_folds,
                                  method="sigmoid", n_jobs=1)
calibrated.fit(train.description, train_labels)
# This changes the shared-matrix architecture and requires candidate retraining.''')

issue('A11','Dataset audit silently skips mismatched legacy lineage','Medium','Confirmed bug',
 'experiments/validate_scaled_dataset.py:224–229 audit',
 'Legacy content verification runs only if the current legacy file exists and already matches the declared lineage digest. A missing or mismatched prerequisite produces no issue.',
 'A new 1,500-record fixture passed its audit after only its declared legacy digest was changed to 64 zeros. audit returned passed=true and issues={}. Original release data and manifest were unchanged. See lineage_probe.json.',
 'The prerequisite is an if guard rather than a checked invariant; failure skips the comparison.',
 'A moved package, stale legacy file, incorrect manifest lineage, or manual manifest regeneration.',
 'A passed audit can incorrectly imply verified legacy provenance. This checkout currently has matching lineage and passed the full audit.',
 'Record explicit legacy_file_missing and legacy_lineage_mismatch issues before comparing fingerprints. If standalone validation intentionally permits unavailable source data, return an explicit unverified state rather than passed provenance.',
 'The tampered fixture must fail a lineage-specific check; a missing source must be unverified or fail according to the chosen contract; valid current releases must pass.',
 '''if not original.is_file():
    check(False, "legacy_file_missing")
elif sha256_file(original) != manifest["lineage"]["legacy_dataset_sha256"]:
    check(False, "legacy_lineage_mismatch")
else:
    # Compute and compare the original/export fingerprints here.
    check(expected_fingerprint.digest() == legacy_fingerprint.digest(),
          "legacy_content_preserved")''')

issue('A12','Packaging trusts a possibly stale quality report','Medium','Potential risk',
 'experiments/package_scaled_dataset.py:17–33 main',
 'The packager accepts quality_report.json passed=true without rerunning the audit or binding the report to hashes of the files currently being archived.',
 'Only the legacy input hash is checked before packaging. ZIP CRC verifies archive bytes, not semantic validity against the release manifest. No corrupt original archive was observed.',
 'An earlier audit result is used as a current gate without file identity verification.',
 'A release asset changes after auditing, while its old quality report remains.',
 'A corrupted or inconsistent release may be distributed with a passed audit label.',
 'Rerun read-only audit before packaging or verify a signed/fingerprinted audit record covering all included files and implementation versions. Package source files against recorded release lineage too.',
 'Change one byte only in a copied fixture after a successful audit; packaging must refuse before creating its final archive. Preserve the existing exclusive-create behavior.')

issue('A13','Synthetic volume overstates independent semantic diversity','Medium','Potential risk',
 'src/scenario_generation.py:183 load_catalog, :231 build_plans, :262 render; data/scaled/v1/catalog_snapshot.json',
 'The 300k stories expand 168 meanings with fixed concept-specific place and reason clauses. The 240k single-label stories represent 112 train, 28 validation and 28 test concept families, with three parallel languages per plan.',
 'In 105 non-noisy validation examples, expanded LR scored 100/105 on full descriptions, 90/105 on item phrases alone and 92/105 after the purchased item was removed. SVM scored 96, 87 and 88 respectively. See semantic_diagnostics.json. Remaining reason/place text can legitimately reveal the category; this is a shortcut-risk diagnostic, not proof that those features are always spurious.',
 'Procedural contexts and repeated meanings provide much more wording variation than independent event diversity. Labels are generated by the same catalog that defines the stories.',
 'Short real notes, unfamiliar merchants, misleading locations, missing reason clauses, dialect variation or changed natural prevalence.',
 'High synthetic scores can fail to transfer. Row-level sample size does not justify treating thousands of variants as independent semantic observations.',
 'Increase independently annotated meanings and real users, include paired location-versus-object counterfactuals and item-only short notes, and report concept/parallel grouping. Keep synthetic and authentic results separate.',
 'Freeze a new set of concepts and independently written notes. Compare full, item-only and context-swapped versions by language. Bootstrap concept/author clusters instead of treating all generated rows as independent.')

issue('A14','Normalized bank duplicates change sample weighting and headline metrics','Medium','Potential risk',
 'src/dataset.py:14 bank_labels, :37 remove_bank_conflicts, :48 model_splits; experiments/train_unified.py:80–87',
 'Exact raw duplicates are removed, but descriptions differing only in stripped digits/punctuation remain repeated after clean_text. They stay within one split, which protects against exact normalized train/test leakage, but repeated templates receive more weight.',
 'The unified and expanded exports each contain 14,756 repeated normalized descriptions, all in bank data. Expanded SVM test accuracy is 93.9423% by rows versus 93.3495% by unique normalized descriptions. Bank-only values are 99.6050% versus 99.4672%. See integrity_csv.json and score_reproduction.json.',
 'Deduplication precedes the model normalization and is not aligned with the sampling unit used for fitting/evaluation.',
 'Training on duplicate-heavy templates or interpreting a row-weighted score as performance on new expense meanings.',
 'Template frequency can dominate fitting and uncertainty; bank-heavy legacy overall accuracy hides small everyday cohorts.',
 'Retain row-level scores when transaction frequency is meaningful, but add normalized-group and source-level metrics. Compare group-balanced sample weights or train deduplication on validation; do not alter held-out data to maximize results.',
 'Verify every normalized duplicate remains in one split, then report both row and unique-group denominators. Compare a weighted/deduplicated candidate on identical validation groups.')

issue('A15','Legacy tests have already been exposed to development','Medium','Potential risk',
 '01_data_inspection.ipynb cells 30–31; notebooks/02_final_project.ipynb.ipynb:661 cell 13; experiments/semantic_comparison.py:30; reports/scaled_v1_comparison/README.md',
 'Legacy test errors and probe outcomes have been inspected across multiple experiments. They are useful regression fixtures but cannot serve as a fresh final confirmation for another model choice.',
 'The notebooks print test mistakes, semantic_comparison reports baseline/encoder/blend on validation and test in the same workflow, and the comparison report discusses individual legacy test regressions. Current notebook 05 ranks by validation before reporting frozen test winners; no contrary test-based selection was established.',
 'Iterative development makes previously observed holdouts part of engineering knowledge even when they are not passed to fit().',
 'Future tuning, data additions or model decisions guided by already viewed examples/scores.',
 'A repeatedly consulted test score has weaker evidential independence and may be optimistic for future behavior.',
 'Retain exposed sets as development/regression cohorts. Collect and freeze a new independent final holdout with versioned access and a predefined selection procedure. Do not erase the old evidence or claim a new random split restores user independence.',
 'Record holdout version, artifact hashes and one final run after freezing choices. Audit all selection code for test metrics or manually curated test-error additions.')

issue('A16','Probability calibration and accepted-error rates need stronger evidence','Medium','Recommended improvement',
 'experiments/train_unified.py:39 evaluate; src/unified_review.py:29 review; src/model_comparison.py:28 category_scores',
 'Accuracy/macro-F1 do not establish confidence reliability. A 0.60 cutoff is a validation-derived operating point for one artifact, and hard-vote agreement is not a probability guarantee.',
 'On full expanded validation, top-label 10-bin ECE was 0.08634 for SVM and 0.07390 for LR. Both were generally underconfident on this synthetic cohort. SVM log loss 0.27851, Brier 0.13002; LR 0.26762 and 0.12092. "دفعت اشتراك نتفلكس" was Bills at 84.13% and Accepted by Unified, although the taxonomy says Entertainment; all three comparison winners also predicted Bills. The generator and business label remain more important than a high score.',
 'Existing reports emphasize discrimination; reliability varies by source, language and distribution. A single validation target does not bind unseen operating risk.',
 'Using confidence for automatic acceptance, comparing percentages across estimators, or shifting language/domain prevalence.',
 'Confident semantic errors can pass review, and displayed percentages may be misinterpreted as real-world correctness rates.',
 'Track risk-versus-coverage, accepted error counts, reliability by source/class/language, and proper scoring rules. Fit any calibrator using only separate development calibration data and evaluate it on untouched data. Preserve Vote share labeling for hard voting; its computed log loss is diagnostic rather than evidence of calibrated probabilities.',
 'Reproduce reliability bins and Brier/log-loss from saved scores. Freeze threshold choices on validation only and report accepted errors on a new final holdout. Add independently labeled subscription-versus-utility counterexamples.')

issue('A17','Small legacy cohorts need uncertainty and cluster-aware comparisons','Medium','Recommended improvement',
 'reports/scaled_v1_comparison/comparison_metrics.json test_by_origin; reports/expense_audit/review_validation.csv; experiments/train_unified.py:39 evaluate',
 'Point estimates obscure uncertainty in tiny language/class cohorts and differences among related models.',
 'Legacy mixed test has 21 notes, three per category. A score of 20/21 has an illustrative 95% Wilson interval 77.33–99.15%; 51/56 English notes gives 80.74–96.13%. Policy selection 73/75 accepted validation notes gives 90.79–99.27%, so it does not establish a population lower bound of 95%. These intervals assume independent Bernoulli observations and do not repair authored-family dependence.',
 'Reports omit interval estimates and often have much fewer independent concepts than rows. Algorithm candidates share training features and related inductive biases.',
 'Declaring one winner materially better from a few errors or interpreting empirical accepted accuracy as a guaranteed minimum.',
 'Unstable rankings and unjustified certainty about per-class or per-language quality.',
 'Report support and error counts with intervals; use paired cluster bootstrap/permutation comparisons by concept/family/author as appropriate. Predefine meaningful improvement and workload targets.',
 'Verify the resampling unit keeps translations and paraphrases together; report paired intervals for winner differences and accepted accuracy, including cases with no accepted samples.')

issue('A18','Benchmark records can lack explicit adjudication of reviewer disagreement','Medium','Potential risk',
 'experiments/authentic_benchmark.py:68–71 main; data/benchmark/import_template.csv',
 'The importer checks distinct reviewers and legal labels, but neither agreement nor a recorded adjudication decision. The supplied guide requires resolution before evaluation.',
 'A synthetic input with reviewer labels Bills and Health and expected_category Shopping reached screening when screening was replaced with a recorder. This checks input validation only; no real overlap screen or authentic evaluation was claimed. See focused_checks.json.',
 'The schema has original labels and a final label but no explicit adjudication marker/reference or check for unresolved cases.',
 'Mistaken imports, unresolved disagreement, or a final category changed without the required review process.',
 'A structurally valid benchmark can contain unreviewed target noise and misleading scores.',
 'Allow agreement when all labels match; otherwise require a nonempty adjudication status/reference and an explicit resolved label. Keep detailed sensitive reasoning in the restricted source log. Do not assume every disagreement is invalid after adjudication.',
 'Reject unresolved disagreement; accept a documented adjudication even if the final label differs from both initial labels. Exercise this validation independently of costly overlap retrieval.')

issue('A19','Multi-purchase data excludes repeated categories','Medium','Potential risk',
 'src/scenario_generation.py:246 build_plans; experiments/validate_scaled_dataset.py:109 distinct_event_categories',
 'Multi-event plans sample categories without replacement and the validator requires event_count to equal the number of distinct category labels.',
 'The canonical validator checks all 300,000 records against this invariant. The current generator cannot represent two separate Food purchases or two Shopping purchases in a multi-event record.',
 'Multi-category generation is being used as the only annotated source for a broader multiple-purchase interface.',
 'Two same-category purchases, multiple items in one purchase, or deciding whether a noun list denotes one event or several.',
 'Training and evaluation can miss common purchase-boundary cases and conflate category-set size with event count.',
 'Define purchases independently from category cardinality. Permit repeated event labels, preserve ordered events, and compute distinct categories separately. Revise schema/validator/tests together in a new release.',
 'Add two separate Food events, two Shopping events and one basket containing several food items; verify event counts, distinct-category counts and ordered labels separately.')

issue('A20','Written multi-category labeling policy conflicts with the extraction task','Medium','Recommended improvement',
 'labeling_rules.md:24; src/scenario_generation.py:338 target_category and task',
 'The general labeling rules say multiple categories without a main purpose become Other. The generated extraction dataset correctly leaves target_category null and stores event/category lists.',
 'The full canonical audit verified 60,000 multi-category rows are not Other training examples. Existing data is correctly separated; the ambiguity concerns future human imports and task interpretation.',
 'One policy text covers mutually exclusive single-label classification and event extraction without a clear task-specific distinction.',
 'New curators follow the general rules while building multi-event data or fill an empty target field with Other.',
 'Contradictory supervision could silently enter a later release.',
 'Create explicit single-expense and extraction labeling contracts. Reject multi-purchase rows from single-label training; retain null single-label target and ordered events for extraction. Explain when genuinely unspecified purpose is Other.',
 'Validate that no extraction row enters training_unified and no missing target is automatically filled with Other. Run independent annotation agreement on event boundaries and categories.')

issue('A21','Historical artifact and source provenance are incomplete','Medium','Recommended improvement',
 'reports/unified_metrics.json; data/arabic_expense_sources.csv; experiments/train_language_models.py:47',
 'Historical standalone metrics are not bound to model, dataset, preprocessing and environment digests. The Arabic source ledger does not cover every specialist example.',
 'Current Unified validation/test numbers exactly reproduced and its TF-IDF vocabularies/IDFs exactly matched a fresh training-only fit. However its saved metrics lack dataset/model/version fields. There are 132 Arabic dataset descriptions without a matching source-ledger record, plus 371 blank reference cells in the ledger. Some authored origins legitimately have no external URL. See focused_checks.json, feature_provenance.json and semantic_diagnostics.json.',
 'Experiment tracking and source records evolved separately from the original artifacts.',
 'Moving to a clean machine, revisiting old results, claiming specific origin/permission, or reconstructing specialist datasets.',
 'Reproduction currently works in this environment but historical lineage and author/event independence cannot be fully established.',
 'Record model and input digests, ordered labels, preprocessing version, solver parameters, seeds, fold manifests and dependency versions in each artifact bundle. Complete opaque source/family records for authored examples without inventing external provenance.',
 'A clean-process load must verify bundle hashes and reproduce declared metrics; every training/evaluation record should resolve to its actual provenance type and group policy.')

issue('A22','Input and resource budgets differ and are not established at scale','Medium','Potential risk',
 'app/api.py:13–20; app/comparison.py:32; app/violet_v3.py:19–21,69–80; src/unified_review.py:39–68',
 'The basic API has no description or body cap. Violet caps JSON and CSV bytes but not CSV rows, columns or per-cell description length. Parsing and output building materialize complete tables. One inference semaphore queues all Violet jobs.',
 'A 1,001-character description was accepted by the basic API but rejected by Violet/comparison. CSV field length is implicitly limited by Python csv (131,072 characters), not the same 1,000-character contract. Small and malformed probes were handled; worst-case byte-limit files and queue load were not benchmarked.',
 'Byte caps, parser defaults and model-mode limits are implemented separately; no declared memory, queue or latency budget exists.',
 'Large batches, many tiny CSV rows/columns, long basic-API notes, simultaneous all-model requests or several app workers.',
 'High memory usage, request monopolization, unbounded waiting or inconsistent acceptance across clients. This audit does not claim a measured outage.',
 'Define body, row, column, per-description and queue limits; reject before expensive work, use bounded streaming/batch jobs where appropriate and add request timeouts. Profile complete app memory and cold/warm latency on target hardware. Keep local-demo versus production exposure explicit.',
 'Test boundaries just below/above each cap, mixed request concurrency and cancellation. Measure peak RSS and p50/p95 under a declared hardware/workload budget before scaling.')

issue('A23','Training defaults overwrite active artifacts and publishing is not one transaction','Medium','Potential risk',
 'experiments/train_unified.py:58–59,101–106; experiments/train_language_models.py:47; experiments/build_comparison_notebook.py:138–141; experiments/verify_scaled_comparison.py:95–101',
 'Several normal training commands write directly to deployed filenames. Notebook 04 updates the active comparison bundle. Publishing notebook 05 replaces model and reports individually, so interruption can mix generations.',
 'The audit used explicit new output paths and did not run these destructive defaults. Existing atomic replacement protects each comparison file, but the group of artifacts and cached serving processes is not atomically versioned.',
 'Experiment outputs, deployment promotion, reports and process caches share mutable paths.',
 'Routine retraining, an interrupted promotion, repeated publication, or concurrent notebook/app activity.',
 'Loss of a previous artifact, stale serving weights, or metadata describing a different model.',
 'Write immutable run directories by default, fail if outputs exist unless explicit overwrite is authorized, verify a candidate bundle, then promote one version pointer and reload workers. Retain previous versions with distinct IDs.',
 'Run training with isolated outputs and confirm active hashes stay fixed. Simulate an interrupted promotion using fixtures and verify clients see one complete version or the previous complete version.')

issue('A24','Android release still uses development signing','Low','Recommended improvement',
 'mobile/android/app/build.gradle:54–58',
 'The release build uses signingConfigs.debug and the template application ID.',
 'Confirmed by Gradle configuration; the README identifies the APK as a local-installation demo. No store release or production-signing test was performed.',
 'The mobile application remains a local demonstration build.',
 'Public distribution, controlled upgrades or app-store submission.',
 'Current packaging is not a production release process; this does not affect the observed model mathematics.',
 'Before public release, configure a controlled release identity and signing workflow, secure key handling outside the repository, and verify target-platform requirements using current official documentation.',
 'Inspect a candidate release signature and installation/update behavior on the intended Android devices without changing the existing demo APK.')

issue('A25','Recognized character features do not establish a valid expense','Medium','Potential risk',
 'src/language_predict.py:21–28; src/model_comparison.py:60–64; src/unified_review.py:17–25; src/text_processing.py:5–10',
 'The unknown-input guard rejects only zero vectors. Arbitrary strings can share character n-grams with training words, and aggressive cleaning removes digits, punctuation and symbols that may carry meaning.',
 'qxzvqzxv returned Food at 25.70% in Unified and Other with 100% vote share in hard voting; the vote share was correctly labeled. A CSV cell =SUM(1,2) was Food at 74.38% and Accepted by Unified. These are diagnostic non-expense inputs, not authentic test examples. See behavior.json.',
 'A closed seven-class discriminative model always assigns a class to nonzero features. Confidence thresholds and zero-feature checks are not a semantic in-domain detector.',
 'Non-expense prose, accidental pasted spreadsheet formulas, refunds/cancellations, unfamiliar scripts/merchants or notes whose purpose depends on stripped detail.',
 'Unrelated inputs may receive accepted labels; unknown purpose and out-of-domain inputs can be confused with legitimate Other expenses.',
 'Define an input-domain/rejection policy and evaluate a separately labeled set of non-expenses, negations, refunds and ambiguous notes. Add a review/reject outcome where justified. Assess preprocessing changes on validation and retrain before changing the learned representation.',
 'Measure false acceptance on a frozen negative/OOD set and classification on paired meaningful versus context-only inputs. Do not choose rejection thresholds from the final test set.')

issue('A26','CSV downloads preserve spreadsheet formula cells','Low','Potential risk',
 'src/unified_review.py:63–67 classify_csv',
 'Original CSV cells are preserved verbatim, including values that a spreadsheet application may interpret as formulas.',
 'The diagnostic =SUM(1,2) cell remained formula-shaped in the downloaded CSV. It was not opened in Excel, and no formula execution was attempted. Exact data preservation is a documented feature, so changing originals silently would be inappropriate.',
 'Raw CSV fidelity and safe spreadsheet display have different requirements.',
 'Opening classified files from untrusted contributors in a formula-evaluating spreadsheet.',
 'Potential spreadsheet formula injection or unintended calculations outside the classifier.',
 'Offer an explicit spreadsheet-safe export alongside the lossless raw CSV, with text-typed cells in XLSX or a documented escaping policy. Preserve the original file and make the chosen export mode clear.',
 'Check that strings beginning with =, +, -, @ and control whitespace remain literal text in the safe export, while raw export preserves exact originals.')

issue('A27','English notebook metrics do not describe the full served blend','Medium','Recommended improvement',
 'notebooks/02_final_project.ipynb.ipynb:661 cell 13; src/predict.py:31–36 _scores; experiments/semantic_comparison.py:47–58',
 'The main English notebook evaluates the calibrated lexical model, while ordinary English notes at inference blend it equally with a frozen semantic encoder head. Bank-prefixed notes use the lexical model alone.',
 'On the current 35 English validation notes, the base model got 31 correct and the served blend got 33 correct, with two changed labels and maximum probability difference 0.40762. Head and base class orders match. See focused_checks.json. This is not evidence the blend is worse; it shows the evaluated object differs.',
 'The final serving route adds an encoder, head and routing rule after the main notebook evaluation.',
 'Attributing notebook metrics or lexical-only explanations to the complete English serving system.',
 'Users can associate a checkpoint score with a different deployed predictor; encoder/head/routing changes lack a single combined version record.',
 'Evaluate and version the complete serving graph, including lexical model, encoder/tokenizer, semantic head, class order, routing rule and blend weight. Retain lexical-only metrics as a separately named baseline.',
 'Compare public predict outputs with the full frozen evaluation path for both bank and ordinary notes. Test encoder absence, class-order mismatch and fresh-process restoration without modifying current artifacts.')

issue('A28','Basic API does not handle missing serving artifacts','Medium','Confirmed bug',
 'app/api.py:19–23 predict',
 'The basic API handles unrecognized descriptions but does not translate unavailable model files or local prediction dependencies into an actionable service-unavailable response.',
 'In a read-only fault injection, FileNotFoundError at the inference call returned HTTP 500 with generic text in the basic API. The same injected condition returned structured HTTP 503 responses in Violet and comparison. See fault_injection.json. No real model was removed.',
 'The exception contract differs across application handlers and there is no shared readiness check.',
 'Fresh checkout without a checkpoint, incomplete artifact restoration, missing runtime dependency or an interrupted model promotion.',
 'Clients cannot distinguish invalid input from unavailable prerequisites through the declared JSON error schema, and deployment readiness is harder to diagnose.',
 'Add explicit prerequisite checks at startup/readiness and a structured 503 path for FileNotFoundError/ImportError. Preserve a separate generic 500 for unexpected internal failures.',
 'Inject missing-file and missing-import errors in a temporary TestClient context; require structured 503 responses, then verify normal inference recovers after the fixture is removed.',
 '''except (FileNotFoundError, ImportError):
    return JSONResponse(
        {"error": "The trained model or local runtime is unavailable."},
        status_code=503,
    )''')

def build():
    canonical=read('integrity_canonical.json');csv=read('integrity_csv.json');smoke=read('smoke_training.json');rep=read('score_reproduction.json');semantic=read('semantic_diagnostics.json');mobile=read('mobile_parity.json');env=read('environment.json');pres=read('preservation.json')
    counts=Counter(i['severity'] for i in issues)
    intro=f'''# Expense classification project technical audit

7 December 2026 · Local checkout audit · Original source, datasets and model weights preserved

## Executive summary

The project is a functioning, reproducible local classification demonstration with material validation and integration gaps. It is **not ready for unattended deployment or a real-world accuracy claim**. Controlled single-expense research can continue with isolated outputs after correcting the preflight and artifact-binding defects. The current Multiple Unified implementation needs an extraction-specific development and evaluation cycle.

The saved comparison results are numerically credible for their declared development data: all 12 full validation result dictionaries and all three selected-winner test dictionaries reproduced exactly. Historical Unified validation/test dictionaries also reproduced. This does not establish independently sampled real-expense accuracy. There are zero verified authentic holdout notes.

This audit identified **{len(issues)} findings: {counts['High']} High, {counts['Medium']} Medium and {counts['Low']} Low; no Critical finding was confirmed**. High priorities are an independent benchmark, Multiple Unified correctness, per-partition training validation, and complete feature/checkpoint identity. Confirmed defects include the Unicode mobile mismatch, stale standalone caches, unchecked policy binding, a failing legacy UI audit and the lineage validator's fail-open behavior. Potential risks and recommended improvements are identified separately below.

No full expensive training run was launched. A fresh 1,960-row model, tiny-subset fits and a 504-row CLI smoke fit wrote only new audit artifacts. No production fix, promotion, dataset edit, Android rebuild or network/device reconfiguration was performed. Final hash verification checked {pres['checked_files']} original files and found {len(pres['changed_original_files'])} changed.

## Scope and evidence

The scope covers the active Python source, training/experiment scripts, five notebooks, three web/API applications, web JavaScript, Flutter feature/inference code, mobile exporter, dataset generator/validator, existing tests, model-health tools, current artifacts and model reports. The function inventory is in static_inventory.json. Notebook references give physical JSON line numbers and cell numbers where appropriate.

Third-party .venv code, generated build outputs, redundant notebook checkpoints, unrelated resume/weekly-report formatting utilities and historical archive copies were not treated as independently authored classifier implementations. ZIP packages were not rebuilt. The current APK was inspected for asset parity; no Android device run was performed in this audit. Existing dated reports were read as historical evidence and are distinguished from newly executed measurements.

Environment: Python 3.13.3, scikit-learn {env['packages']['scikit-learn']}, NumPy {env['packages']['numpy']}, pandas {env['packages']['pandas']}, LiteRT 2.4.0. The full installed package inventory is in environment.json. pip check passed. No fresh network dependency installation was attempted. New diagnostic fixtures are explicitly synthetic and cannot be represented as an authentic benchmark.

## Complete workflow map

```text
68,000 synthetic bank rows
  -> notebook 01: remove literal duplicates, keep eligible debit expenses,
     map 17 raw labels to 12, apply Travel/Subscription rules
  -> 38,314 processed bank rows
  -> src.dataset: collapse five labels to Other, remove conflicting keys,
     split normalized description groups, add fixed authored English rows
  -> notebook 02: lexical baselines, grouped GridSearchCV,
     grouped calibrated SVM -> expense_classifier_final.joblib
     + frozen ONNX encoder / English head -> served English note blend

Arabic CSV + source-parent groups -> train_language_models -> arabic.joblib
Mixed CSV                       -> logistic regression    -> mixed.joblib

Editable unified CSV (40,924 rows, fixed source/split/family)
  -> train_unified: train-only word/char TF-IDF, C in [2,8],
     mean source validation macro-F1 -> unified.joblib
  -> Streamlit, basic API, Violet single/batch
  -> exported vocabulary + TFLite -> offline Android
  -> rule splitter + per-chunk Unified -> Violet Multiple Unified

168 purchase concepts + split-specific frames/contexts + source registry
  -> scenario generator/builder -> 300,000 annotated synthetic records
     240,000 single-category + 60,000 multi-category
  -> single-category + unchanged legacy -> 280,924 training export
  -> notebook 05: train-only shared TF-IDF -> 12 candidates
     validation source-macro-F1 ranking -> three frozen test winners
  -> comparison_top3_scaled_v1.joblib -> explicit verification/publish
  -> comparison_top3.joblib -> comparison chat / Violet Top 3
     individual checkpoints -> Violet All 12

Authentic import template -> manual provenance/annotation/overlap review
  -> frozen prospective benchmark -> NOT YET AVAILABLE
```

Standalone Unified/Android and the expanded comparison winners are different trained artifacts. Their scores must not be interchanged. Multi-category records are correctly excluded from single-label training.

## Dataset quality and splitting

| Input | Rows | Important result |
|---|---:|---|
| Raw synthetic bank | 68,000 | 22,298 literal duplicate rows; 39,979 repeated normalized rows before processing |
| Processed bank | 38,314 | No blank fields; 14 conflicting normalized 12-label groups before seven-label collapse |
| Seven-label bank retained by current builder | 38,215 | 99 conflicting rows excluded after collapse; no claim that exclusion validates all remaining weak labels |
| Authored English source | 343 | 252 train / 35 validation / 56 test; seven labels |
| Arabic specialist source | 2,128 | 2,016 / 56 / 56; no normalized duplicate or parent-group split crossing |
| Mixed specialist source | 126 | 84 / 21 / 21; three test examples per class |
| Legacy Unified | 40,924 | 25,152 / 8,044 / 7,728; 14,756 repeated normalized descriptions |
| Expanded single-label training export | 280,924 | 217,152 / 32,044 / 31,728; same legacy duplicates plus 240,000 generated singles |
| Canonical generated records | 300,000 | 100,000 per language; 240,000 singles / 60,000 multi-event; structural audit passed |

The CSV scan found no empty normalized descriptions or conflicting normalized labels in either unified export. Exact normalized text and family keys had zero train/validation/test crossings. Canonical family, normalized family, parallel-plan ID, concept, frame and context constraints passed, as did event spans, legal labels, record hashes, manifest hashes, CSV coverage/content and legacy preservation. All 300,000 records received explicit cross-field checks; full JSON Schema validation was sampled every 1,000 master rows and applied to all previews, matching the validator's declared scope. This is not 300,000 independent human label reviews.

The generator's sampled character similarity check used 1,200 training and 300 held-out single examples per language/split. It is not an exhaustive nearest-neighbor or cross-language semantic leakage proof. Group-level independence currently concerns known synthetic/description families. Unknown real authors, shared events and time dependence cannot be audited without real metadata.

Legacy training class max/min is 9,517/1,730 (5.50×); expanded training is 36,946/29,159 (1.27×). The legacy test has 7,595 bank rows and only 133 everyday-language rows. Consequently its overall 99.5% score is primarily a bank-template score. Report source/category cohorts and natural traffic weights separately. No oversampling or training augmentation leaking outer holdouts was found; generation assigned concept families before rendering.

## Model architecture and training review

The chosen TF-IDF linear models are reasonable CPU baselines for mutually exclusive short-text labels. The current saved outputs have seven aligned classes. Logistic-regression softmax, SVM calibration and hard-vote fraction conversion were verified. Trees operate on 1,500 training-selected features, while Gradient Boosting uses 400 features and bounded depth/stages; this is a documented configuration comparison, not proof one algorithm family is universally inferior.

Outer TF-IDF fitting and supervised chi-square selection use training rows. The comparison's inner calibration preprocessing exception is A10. English notebook tuning keeps text transformations inside its grouped search pipeline. Arabic calibration uses source-parent groups and a text pipeline; current parent-group split crossings are zero. Mixed training contains only 84 rows and should remain a small-data baseline.

There is no end-to-end neural classifier training here. Neural learning-rate schedules, dropout, BatchNorm, gradient accumulation, train/eval mode switching, GPU mixed precision and exploding/vanishing deep gradients do not apply to scikit-learn SAGA/SVM/tree fits. The ONNX sentence encoder is frozen and used for inference. The analogous solver, logits, objective, numerical-gradient and update checks below were executed instead of claiming a neural backward pass.

Seeds are explicit in principal training/splitting paths. Current fixed-seed small fits were repeatable, but this does not guarantee bitwise reproduction under changed libraries/hardware or independent data resampling. Full-scale runtime/RAM and target-device budgets remain open. The full environment is pinned for Python runtime requirements; optional Flutter/Node/mobile-export toolchains have separate documented setup rather than one portable lock.

## Practical verification executed

| Check | Measured result | Scope |
|---|---|---|
| Python static parsing | Zero syntax failures across the 49 inventoried Python/notebook entries | Syntax, not a complete external lint/type/security analysis |
| JavaScript parsing | node --check passed for all three app JS files and two CJS verification scripts | No fresh browser visual QA |
| Existing dependency consistency | pip check exit 0 | Installed environment only |
| Existing unit discovery | 7/7 passed in 14.34 s | Includes a 1,500-record synthetic tamper-test release |
| Full canonical integrity | Passed, 300,000 records, 87.23 s | No original report overwritten |
| All 12 model score contracts | Finite 168×7 outputs, class mapping/argmax parity, normalized scores within float32 tolerance | 168 stratified validation rows |
| HTTP handlers | 60 JSON/invalid-body probes across three ASGI TestClients | Actual application routes; no new network server |
| CSV routes | 11 cases | Empty/header-only, blank/ragged, duplicate headers, quoted newline, malformed quoting, UTF-8 failure, long fields, formula-shaped input |
| Single/batch Unified parity | 168 labels equal, max confidence delta 0 | Same current artifact |
| Fresh diagnostic fit | 1,960 train / 840 validation, float32 CSR 1,960×32,917, no empty validation vectors | Stratified development smoke sample, not a new deployment estimate |
| Solver | 42/500 SAGA iterations, 1.03 s, no convergence warning | Small fit only |
| Diagnostic accuracy/F1 | 80.24% accuracy, macro-F1 0.79369 | Majority 14.29% / 0.03571; NB 77.02% / 0.75941 |
| Tiny overfit | 42/42 correct | Six training samples per class |
| Actual one-epoch update | Loss 1.09281 versus uniform 1.94591; nonzero weights | One SAGA epoch on tiny data |
| Forward/gradient | Softmax delta 0; finite-difference error 7.24e-12 on one influential coordinate | Correct multinomial cross-entropy plus L2 scaling |
| Stability/control | Seeds 17/42/91 macro-F1 0.79204 / 0.79369 / 0.79321; shuffled labels 0.12997 / 0.12845 / 0.13975 | Fixed features and validation rows; not independent repeated datasets |
| Checkpoint round trip | Labels identical, max probability delta 0 | New diagnostic pipeline only |
| Actual training CLI | Exit 0; 504 train / 110 validation / 107 disposable evaluation; metrics and input hash independently matched | Disposable evaluation was split from validation families; official test did not select the diagnostic model |
| Deployed Unified TF-IDF provenance | Both vocabulary indices and every IDF matched train-only refits exactly | 27,547 word + 53,368 character features |
| Historical Unified scores | Full validation and test dictionaries matched exactly | Existing fixed cohorts |
| Comparison scores | All 12 full validation dictionaries and all three test-winner dictionaries matched exactly | 32,044 validation / 31,728 test; no new selection |
| Dart feature parity | Arabic 97/97 index matches; Unified 96/97, with one demonstrated Unicode mismatch | Current metadata; no mobile rebuild |
| Actual LiteRT runtime | Correct Python feature vectors gave matching labels for all 97 inputs per artifact; max score delta <=3.58e-7 | Export scoring graph is numerically correct on this sample |
| APK assets | Both Unified assets byte-identical to checkout; SHA-256 matches historical APK report | No device inference/latency rerun |
| Source preservation | {pres['checked_files']} original files checked; zero changed | New audit artifacts only |

The diagnostic fit's Shopping recall was 53/120 (44.17%) and Other recall 68/120 (56.67%). These bounded small-fit weaknesses show why aggregate learning success is insufficient; they are not the expanded deployed model's per-class scores. Training loss fell rapidly (0.30398 at one epoch to about 0.07379 at convergence) while validation loss plateaued near 0.819. More iterations alone did not resolve generalization errors.

NaN and Inf numeric feature matrices were rejected by the estimator. Empty direct predict_proba batches raise a library error; the batch CSV API explicitly handled a header-only file with zero results. Blank/numeric/punctuation requests were rejected or marked for review as designed. Same-source unknown text, missing classes, malformed policies, OOD text and Unicode exposed the specific exceptions documented in the findings. No inference updates model weights.

## Reproduced evaluation and metric interpretation

| Frozen comparison winner | Test correct / rows | Accuracy | Macro-F1 | Unique-normalized accuracy |
|---|---:|---:|---:|---:|
'''
    text=intro
    for name,r in rep['test'].items():
        m=r['metrics']['overall'];u=r['unique_normalized_metrics']['overall']
        text+=f"| {name} | {m['correct']:,} / {m['rows']:,} | {m['accuracy']:.4%} | {m['macro_f1']:.5f} | {u['accuracy']:.4%} |\n"
    text+='''
The validation selection rule is the unweighted mean of four source-specific macro-F1 values, with overall macro-F1 and name tie-breaks. It is not overall accuracy or traffic-weighted risk. Macro precision/recall/F1 correctly include the fixed seven-label set in the current Unified/comparison evaluator. No inappropriate binary threshold or multilabel argmax was found in the active single-label outputs. Micro-F1 adds little beyond accuracy for complete mutually exclusive multiclass predictions; weighted-F1 can mask minority cohorts. Confusion matrices and per-class precision/recall remain essential.

Additional validation diagnostics are saved in score_reproduction.json. SVM/LR macro one-versus-rest ROC-AUC were 0.99160/0.99423 and macro one-versus-rest average precision 0.97531/0.97507. Average precision is the reported PR summary, not trapezoidal PR area. Scores were checked for finiteness and row normalization; float32 outputs were explicitly normalized in float64 for these auxiliary metrics. These values describe this development cohort and do not remove A01, A13 or A17. Hard voting produces fractions including exact zeros, so its log loss is a clipped diagnostic and should not be marketed as a calibrated probability model.

## Prioritized findings table

| ID | Severity | Classification | Finding |
|---|---|---|---|
'''
    for i in sorted(issues,key=lambda i:({'High':0,'Medium':1,'Low':2}[i['severity']],i['id'])):
        text+=f"| [{i['id']}](#{i['id'].lower()}) | {i['severity']} | {i['classification']} | {i['title']} |\n"
    text+='\n## Detailed findings and proposed corrections\n\nCorrections below are reviewable proposals. They were not applied to project files. Existing diagnostics reproduce the findings; verification steps describe the acceptance test for a later fix.\n'
    for i in issues:
        text+=f"\n<a id=\"{i['id'].lower()}\"></a>\n\n### {i['id']} {i['title']}\n\n**{i['severity']} · {i['classification']}**\n\n**Location:** `{i['location']}`\n\n**Problem:** {i['problem']}\n\n**Evidence:** {i['evidence']}\n\n**Root cause:** {i['root_cause']}\n\n**Trigger:** {i['conditions']}\n\n**Impact:** {i['impact']}\n\n**Correction and reasoning:** {i['recommended_solution']}\n\n**Verification after correction:** {i['verification_test']}\n"
        if i['corrected_code']:text+='\nProposed code sketch (not installed):\n\n```'+('dart' if i['id']=='A04' else 'python')+'\n'+i['corrected_code']+'\n```\n'
    text+='''
## Step by step remediation plan

1. **Freeze the current reproducible baseline.** Keep its artifact/input hashes, source-specific metrics and this audit. Treat exposed test cohorts as regression data. Use new run directories and explicit output paths.
2. **Correct the confirmed gates and serving defects.** Add partition/fold validation (A03), fix stale UI testing (A05), define reload behavior (A06), verify policy identity/finite values (A08), and close lineage verification (A11). Test only copied fixtures before changing production artifacts.
3. **Bind the complete experiment.** Add fitted-feature/class/fold/code/environment fingerprints to checkpoints and immutable promotion (A07, A21, A23). Make packaging verify current content (A12). Keep English blend and standalone/comparison versions explicit (A27).
4. **Resolve the task and label contracts.** Define what one purchase means, repeated same-category events, unspecified purpose and non-expense input. Align written rules, import schema and generator (A18–A20, A25).
5. **Develop extraction on development data.** Train/validate boundaries and labels independently, then the ordered integrated result (A02). Include short, shared-verb, repeated-category, misleading-location and multilingual cases. Do not promote based only on segmentation count.
6. **Repair evaluation design.** Refit text preprocessing inside calibration folds (A10). Add source/class metrics, probability reliability, accepted-error/coverage, group weighting and cluster-aware uncertainty (A13–A17). Choose preprocessing and thresholds only on development data.
7. **Collect the independent benchmark.** Start with a consented pilot, adjudicate labels/boundaries, review semantic overlap in both languages, and freeze a larger final set appropriate to the agreed error/coverage targets (A01). No numerical business target is assumed by this audit.
8. **Reconcile deployed clients.** Correct Unicode parity, add Unified-targeted mobile regressions, align or explicitly distinguish review contracts, and verify full served English behavior (A04, A09, A27).
9. **Pilot scale and release.** Establish memory/latency/queue budgets, profile larger bounded shards, verify clean-environment restoration and target-device behavior, and complete release signing if public deployment is intended (A22–A24). Promote only the frozen candidate that meets agreed gates.

## Checklist before training

- [ ] Define single-expense versus extraction objective, event unit and seven-label taxonomy.
- [ ] Keep immutable copies of the dataset, current model, reports and split/group manifests.
- [ ] Validate required columns, types, nonempty text, legal labels, source/split values and all seven training classes.
- [ ] Validate each scored partition/source cohort and each calibration fold; state how missing evaluation classes are handled.
- [ ] Verify exact normalized/group separation and inspect high-similarity/translated examples; keep author/event/time groups when available.
- [ ] Keep multi-event rows out of the single-label export and retain null single-label targets for extraction.
- [ ] Fit vocabulary/IDF/feature selection only on the relevant training rows, including inner folds.
- [ ] Bind checkpoints to feature state, class order, folds, code, seed and dependencies.
- [ ] Write new candidate paths and reject accidental overwrite of deployed artifacts.
- [ ] Pass the seven existing tests plus regression cases for A03–A08 and A11.
- [ ] Run a bounded tiny-overfit/forward/update/checkpoint diagnostic and inspect convergence and per-class behavior.
- [ ] Set a measurable RAM/runtime budget before a large run; do not infer full-scale capacity from a smoke fit.

## Checklist before final testing

- [ ] Freeze the selection rule, model/encoder/head, preprocessing, class map, threshold and complete artifact hashes.
- [ ] Distinguish old exposed regression sets from a newly independent final holdout.
- [ ] Confirm provenance/permission, independent reviewers, adjudication, contributor/event separation and bilingual overlap review.
- [ ] Select hyperparameters/calibration/thresholds using development data only.
- [ ] Run evaluation without fitting or updating vocabulary/classifiers and include every intended row.
- [ ] Verify nonzero/unknown input handling, finite probabilities, normalization, class order and winner conversion.
- [ ] Report row counts, class/source/language support, macro/weighted metrics, confusion matrices and a simple baseline.
- [ ] Report reliability and accepted-risk/coverage; distinguish probabilities from vote share.
- [ ] Add paired cluster-aware intervals; do not treat generated variants as independent events.
- [ ] For multiple purchases, report count, ordered categories, category-set metrics and span/event F1 separately.
- [ ] Verify public API/batch/full English serving parity and Python/Dart/TFLite parity on the frozen candidate.
- [ ] Record test results once after freezing; move later diagnostic discoveries into development for the next version.

## Trust assessment of previous results

**Trustworthy as reproducible development measurements:** current comparison validation ranking and selected test results; current Unified fixed-cohort scores; the current export scoring graph on the tested feature vectors. Every reproduced score used current saved weights and its declared cohort. No evidence was found of outer validation/test fitting in those main paths, of a seven-class mapping error, of dropped evaluation batches, or of fabricated comparison numbers.

**Require qualification:** bank-heavy overall accuracy, small authored language cohorts, point estimates without cluster uncertainty, confidence percentages, legacy exposed tests, and lexical English notebook results used to describe the served blend. The inner SVM calibration preprocessing is not strictly fold-isolated. Current exact metric reproduction verifies arithmetic and artifact consistency, not scientific independence or universally correct labels.

**Unsupported:** authentic real-expense accuracy, production false-acceptance guarantees, broad Arabic dialect coverage, reliable OOD rejection, production multi-purchase extraction, full-scale training resource guarantees, physical-phone latency and repeatability after fresh cross-platform installation. None is inferred from the existing high scores.

## Final readiness verdict

| Activity | Verdict | Requirement to advance |
|---|---|---|
| Controlled single-label experiments | Conditional go | Isolated outputs, stronger preflight and artifact identity; retain current baselines |
| Expensive full-scale retraining | Hold pending gates | Repair validation/checkpoint reuse, settle objective and establish resource budget |
| Multiple-purchase training/evaluation | Not ready for acceptance claims | Extraction-specific supervision and ordered/span metrics with repeated-category cases |
| Current synthetic/development evaluation | Reproducible | Keep documented scope and fixed cohorts; include the calibration/uncertainty caveats |
| New final generalization testing | Not ready | Independently collected frozen holdout and adjudicated provenance |
| Local demo | Usable with limitations | Review errors, preserve source/version distinctions and regression-test changes |
| Unattended deployment/public Android release | Not ready | Independent risk/coverage evidence, cross-client parity, bounded serving and release process |

## Evidence files and audit coverage

All new evidence is in this directory. Core files: original_snapshot.json, preservation.json, static_inventory.json, environment.json, existing_checks.json, integrity_csv.json, integrity_canonical.json, behavior.json, semantic_diagnostics.json, smoke_training.json, cli_probe.json, score_reproduction.json, feature_provenance.json, mobile_parity.json, focused_checks.json, fault_injection.json and lineage_probe.json. The diagnostic scripts preserve exact sampling seeds and commands; all new fitted objects are marked diagnostic by path/name. Original-model hashes were rechecked after diagnostics.

Source/function inventory below records the static review surface. Data/model claims above rely on the separately executed checks, not simply parsing a function. Binary weights were loaded and probed rather than read as source. HTML/CSS/SVG were inspected as presentation assets; JavaScript handlers were read and parsed, with no fresh full browser interaction run. The legacy AppTest was executed. Mobile Kotlin/manifests/Gradle were inspected as platform scaffolding; no Android build or device test is claimed.

'''
    inv=read('static_inventory.json')
    for entry in inv['files']:
        if 'functions' in entry:
            names=', '.join(f"{f['name']}:{f['line']}" for f in entry['functions']) or 'module initialization only'
            text+=f"- `{entry['file']}` — {names}.\n"
        else:
            text+=f"- `{entry['file']}` — {len(entry['cells'])} code cells parsed; saved outputs/errors inspected; expensive training cells not rerun.\n"
    text+='''

## Technical references

The project evidence is local and cited at each finding. Two external primary references were checked for the fold-preprocessing and reliability recommendations:

- [scikit-learn common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html): keep learned preprocessing isolated to the applicable training subset and use pipelines to preserve that isolation.
- [scikit-learn probability calibration](https://scikit-learn.org/stable/modules/calibration.html): evaluate reliability separately from discrimination and use unbiased held-out predictions for calibration.

These references support the method recommendations; the project's observed results come from the saved local diagnostic evidence.
'''
    (OUT/'AUDIT_REPORT.txt').write_text(text,encoding='utf-8')
    (OUT/'findings.json').write_text(json.dumps(issues,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    markdown=mistune.create_markdown(escape=False,plugins=['table','task_lists'])
    body=markdown(text)
    css='''body{font:16px/1.6 system-ui,Segoe UI,sans-serif;color:#202735;background:#f5f6f8;margin:0}main{max-width:1120px;margin:36px auto;background:white;padding:44px 52px;border:1px solid #dce0e7;border-radius:12px}h1{font-size:2.2rem;line-height:1.15;color:#172846}h2{margin-top:2.4em;border-bottom:1px solid #dce0e7;padding-bottom:.4em}h3{margin-top:2em;color:#283d65}p{max-width:100ch}a{color:#205bb2}table{border-collapse:collapse;width:100%;font-size:.9rem;display:block;overflow-x:auto;margin:1.2em 0}th,td{text-align:left;vertical-align:top;padding:10px 12px;border:1px solid #dce0e7}th{background:#eaf0f9}tr:nth-child(even){background:#f7f9fc}pre{background:#f0f3f8;padding:18px;overflow-x:auto;line-height:1.4}code{font-size:.86em;overflow-wrap:anywhere}li{margin:.4em 0}strong{color:#172846}@media(max-width:700px){main{margin:0;padding:24px 18px;border:0;border-radius:0}h1{font-size:1.8rem}}@media print{body{background:white}main{margin:0;max-width:none;border:0;padding:0}h2,h3{break-after:avoid}pre,table{font-size:9pt}a{color:inherit;text-decoration:none}}'''
    doc='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Expense classification project technical audit</title><style>'+css+'</style></head><body><main>'+body+'</main></body></html>'
    (OUT/'AUDIT_REPORT.html').write_text(doc,encoding='utf-8')
    print(json.dumps(dict(findings=len(issues),severities=counts,report_chars=len(text),html_bytes=len(doc.encode('utf-8'))),indent=2))

if __name__=='__main__':build()
