"""Paired, assistant-authored diagnostics for free-item scope in Purchase ensemble."""
import json
from pathlib import Path

from threadpoolctl import threadpool_limits
from src.conversation import clause_spans, extract, folded, non_expense, positive_range
from src.violet_v3_models import analyze


# Paid text, natural join, free text, expected paid row. The first two cases
# replay the previous falafel and service-taxi failures.
CASES = [
    ("en", "Three falafel wraps at $4 each for our table", ", and ", "the mint tea was on the house", ["Food", 12, "USD"]),
    ("ar", "أخدت سرفيس عالمسرح بـ ١٥٠ ألف ليرة", "، و", "الدخلة كانت ببلاش", ["Transport", 150000, "LBP"]),
    ("en", "I paid $8 for parking", " and ", "the shuttle was free", ["Transport", 8, "USD"]),
    ("ar", "دفعت ٦ دولار عالقهوة", " و", "المي كانت ببلاش", ["Food", 6, "USD"]),
    ("mixed", "دفعت 9 دولار عالـ taxi", " and ", "the return shuttle was free", ["Transport", 9, "USD"]),
    ("mixed", "I paid $14 for my phone plan", "، و", "التركيب كان ببلاش", ["Bills", 14, "USD"]),
]


def inspect(note):
    result = analyze(note, "purchases")
    view = folded(note)
    trace = []
    for start, end in clause_spans(view):
        clause = view[start:end]
        lo, hi = positive_range(clause)
        trace.append(dict(clause=clause, intent=non_expense(clause), retained=clause[lo:hi]))
    return dict(note=note, rows=[[r["category"], r["amount"], r["currency"]] for r in result["results"]],
                model_texts=[p.model_text for p in extract(note)], clause_trace=trace)


def run():
    results = []
    for language, paid, join, free, gold in CASES:
        variants = {"paid": paid, "natural": paid + join + free,
                    "semicolon": paid + "; " + free, "free": free}
        outputs = {key: inspect(note + ".") for key, note in variants.items()}
        results.append(dict(language=language, expected_paid=[gold], variants=outputs))
        print(language, {key: row["rows"] for key, row in outputs.items()})
    path = Path("reports/pe_phase2/authored_probes/paid_free_pairs.json")
    path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
