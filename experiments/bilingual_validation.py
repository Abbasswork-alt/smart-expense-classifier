"""Run the serving classifier on validation, caching synthetic text only."""
from functools import lru_cache
from pathlib import Path
from threadpoolctl import threadpool_limits
from experiments.category_compare import focused
from experiments.lebanese_eval import evaluate, synthetic
from src.violet_v3_models import bilingual_result


@lru_cache(maxsize=50000)
def classify(text):
    return (bilingual_result(text)["category"] or "",)


def predict(texts, threshold):
    return map(classify, texts)


if __name__ == "__main__":
    with threadpool_limits(2):
        evaluate(synthetic(), Path("reports/bilingual_final"),
                 "synthetic validation, bilingual serving", predict, focused)
        print(classify.cache_info())

