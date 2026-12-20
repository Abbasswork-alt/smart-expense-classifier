"""Read-only walkthrough. Run from the project root with an optional quoted note."""
import sys

from src.language_predict import load_language
from src.text_processing import clean_text
from src.violet_v3_models import analyze
from src.unified_review import serving_threshold


def trace(note):
    model = load_language("unified")
    features = model.named_steps["features"]
    classifier = model.named_steps["classifier"]
    print("1. Cleaned text:", clean_text(note))
    row = features.transform([note])
    print("2. Active features:", row.nnz, "of", row.shape[1])
    for name, vectorizer in features.transformer_list:
        tokens = vectorizer.build_analyzer()(note)
        known = [token for token in tokens if token in vectorizer.vocabulary_]
        print("  ", name, "examples:", known[:8])

    if row.nnz:
        print("3. Classifier:", type(classifier).__name__)
        probabilities = classifier.predict_proba(row)[0]
        for score, label in sorted(zip(probabilities, classifier.classes_), reverse=True):
            print(f"   {label:16} {score:.2%}")
    else:
        print("3. No recognized features. Skip classification.")

    # Call the same service function as the web endpoint.
    result = analyze(note, "unified")["results"][0]
    print("4. Service result:", result["category"], result["words"])
    print(f"5. Review threshold {serving_threshold():.0%}", result["review"])


if __name__ == "__main__":
    trace(" ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Bought groceries")
