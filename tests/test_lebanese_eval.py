import unittest
from types import SimpleNamespace

from experiments.lebanese_eval import audit, validate, LANG


class BenchmarkTests(unittest.TestCase):
    def test_errors(self):
        events = [dict(item_span=[i,i+1], amount=2, currency="USD", category="Food") for i in (0,3)]
        part = SimpleNamespace(start=0, end=4, price=SimpleNamespace(value=1, currency="LBP"))
        extra = SimpleNamespace(start=5, end=6)
        issues = audit(events, [part, extra], ["Other", "Food"])
        self.assertEqual([i[0] for i in issues], ["wrong_amount", "wrong_currency", "wrong_category",
                                                 "missed_purchase", "extra_purchase"])

    def test_freeze(self):
        rows = []
        for split in ("validation", "test"):
            for language in LANG:
                key = split + language
                rows.append(dict(split=split, language=language, record_id=key, description=key,
                                 author_group=split, event_group=key, source_ref="batch", permission_ref="ref",
                                 reviewer_a="a", reviewer_b="b", scenario="negative", origin="authentic",
                                 consented=True, redaction_checked=True, adjudicated=True,
                                 overlap_checked=True, expenses=[]))
        validate(rows)
        rows[-1]["author_group"] = "validation"
        with self.assertRaises(ValueError):
            validate(rows)
        rows[-1]["author_group"] = "test"
        rows[0]["consented"] = False
        with self.assertRaises(ValueError):
            validate(rows)
