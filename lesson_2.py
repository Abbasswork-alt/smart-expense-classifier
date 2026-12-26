r"""Run from the project root with .venv\Scripts\python.exe -X utf8 lesson_2.py"""
from src import conversation as c


def show(name, value):
    print(f"\n{name}\n{value}")


if __name__ == "__main__":
    note = "I bought coffee for $4 and a shirt for $16"
    show("1. folded", c.folded("إشتريت قهوة بـ ٥٫٥ دولار،"))
    show("2. alternatives", c.alternatives(["ten", "ten dollars", "$"]))
    s = c.folded(note)
    amounts = list(c.prices(s))
    show("3. prices", amounts)
    show("4. distinct_items (coffee and taxi)", bool(c.distinct_items("coffee", "taxi")))
    show("5. list_boundaries", [(a, b, s[a:b]) for a, b in c.list_boundaries(s, amounts)])
    short = "coffee $3 taxi $5"
    show("6. transcript_spans", [short[a:b] for a, b in c.transcript_spans(short, 0, len(short))])
    show("7. clause_spans", [(a, b, note[a:b]) for a, b in c.clause_spans(s)])
    show("8. non_expense", c.non_expense("I plan to buy coffee"))
    mixed = "I didn't buy coffee but I paid $5 for tea"
    a, b = c.positive_range(mixed)
    show("9. positive_range", (a, b, mixed[a:b]))
    raw = "I bought coffee for $4"
    show("10. focus", c.focus(raw, list(c.prices(raw)), None))
    show("11. total_suffix", c.total_suffix("coffee $3 and taxi $5, total $8"))
    for example in (
        note,
        "Yesterday I bought coffee for $5, paid $20 for a doctor and spent $15 on a taxi",
        "دفعت ٥ دولار عالقهوة",
        "i payed 10 for both coffe and doctor",
        "I paid $10 for lunch, sorry $12",
        "We paid $30 for dinner but my share was $10",
        "3 movie tickets for $8 each",
        "coffee $3; coffee $3",
        "coffee $3 and taxi $5, total $9",
        "I plan to buy coffee",
    ):
        show("12. extract — " + example, c.extract(example))
