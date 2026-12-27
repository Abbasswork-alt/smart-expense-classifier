import unittest
from src.conversation import extract
from src.plus_parser import extract as extract_plus


class AttachmentTests(unittest.TestCase):
    def assert_attachments(self, note, expected):
        for parser in (extract, extract_plus):
            with self.subTest(note=note, parser=parser.__module__):
                rows = parser(note)
                self.assertEqual(len(rows), len(expected))
                for row, (name, price) in zip(rows, expected):
                    self.assertIn(name, row.description)
                    self.assertEqual(note[row.start:row.end], row.description)
                    self.assertEqual((row.price.value, row.price.currency) if row.price else None, price)
                    if row.price:
                        self.assertTrue(row.start <= row.price.start < row.price.end <= row.end)

    def test_every_price_position_in_three_purchase_notes(self):
        cases = [
            (["I had coffee", "picked up a notebook", "bought bread"], [", ", ", and "],
             ["coffee", "notebook", "bread"], [" for $3", " for $12.50", " for $4"],
             [(3, "USD"), (12.5, "USD"), (4, "USD")]),
            (["شربت قهوة", "اشتريت كتاب", "طلبت بيتزا"], [". و", "، و"],
             ["قهوة", "كتاب", "بيتزا"], [" بثلاثة دولار", " بـ ١٢٥ ألف ليرة", " بـ ٤ دولار"],
             [(3, "USD"), (125000, "LBP"), (4, "USD")]),
        ]
        for clauses, joins, names, prices, amounts in cases:
            for mask in range(8):
                pieces = [clause + (prices[i] if mask & (1 << i) else "")
                          for i, clause in enumerate(clauses)]
                note = pieces[0] + joins[0] + pieces[1] + joins[1] + pieces[2]
                expected = [(name, amounts[i] if mask & (1 << i) else None)
                            for i, name in enumerate(names)]
                self.assert_attachments(note, expected)

    def test_shorthand_lists_and_referenced_payments(self):
        for note, expected in [
            ("Coffee, taxi for $7, and lunch", [("Coffee", None), ("taxi", (7, "USD")), ("lunch", None)]),
            ("قهوة، تاكسي بـ ٧ دولار، وغدا", [("قهوة", None), ("تاكسي", (7, "USD")), ("غدا", None)]),
            ("I got tea and paid $3 for it, then bought books", [("tea", (3, "USD")), ("books", None)]),
            ("اشتريت قهوة ودفعت ٣ دولار حقها، وطلبت بيتزا", [("قهوة", (3, "USD")), ("بيتزا", None)]),
            ("I grabbed coffee and paid $9 for parking", [("coffee", None), ("parking", (9, "USD"))]),
            ("اشتريت قهوة ودفعت ٣٠ دولار حق الكتب", [("قهوة", None), ("الكتب", (30, "USD"))]),
            ("I bought bread, milk and eggs for $8", [("bread, milk and eggs", (8, "USD"))]),
            ("اشتريت خبز وحليب بـ ٨ دولار", [("خبز وحليب", (8, "USD"))]),
        ]:
            self.assert_attachments(note, expected)

    def test_free_item_preserves_paid_purchase(self):
        for paid, suffix in [
            ("Three falafel wraps at $4 each for our table", ", and the mint tea was on the house"),
            ("أخدت سرفيس عالمسرح بـ ١٥٠ ألف ليرة", "، والدخلة كانت ببلاش"),
            ("دفعت 9 دولار عالـ taxi", " and the return shuttle was free"),
            ("I paid for parking", " and the shuttle was complimentary"),
        ]:
            with self.subTest(paid=paid):
                purchase, = extract(paid)
                self.assertEqual(extract(paid + suffix), [purchase])

    def test_free_price_applies_to_original_item(self):
        for note in ["The shuttle was free", "The fare was listed at $8, and it was free",
                     "الشاي كان ببلاش"]:
            with self.subTest(note=note):
                self.assertEqual(extract(note), [])

    def test_driver_payment_and_free_medicine(self):
        from src.violet_v3_models import analyze
        note = "أخدت taxi عالصيدلية ودفعت للسواق $7. الدوا كان free، وبعدها اشتريت شامبو بـ $4 من السوبرماركت."
        results = analyze(note, "purchases")["results"]
        self.assertEqual([(row["category"], row["amount"], row["currency"]) for row in results],
                         [("Transport", 7, "USD"), ("Shopping", 4, "USD")])
        parts = extract("أخدت taxi ودفعت $7 عالقهوة")
        self.assertEqual(len(parts), 2)
        self.assertIsNone(parts[0].price)
        self.assertEqual(parts[1].price.value, 7)
        self.assertEqual(extract("الدوا كان free بس دفعت $3 توصيل")[0].price.value, 3)

    def test_counted_unit_price(self):
        for note, expected in [
            ("I went to the cinema and watched 2 moveis each movies was 20$", 40),
            ("I bought two movie tickets at $12.50 each", 25),
            ("I bought tickets at $20 each", None),
            ("I bought 2 tickets for $20", 20),
        ]:
            with self.subTest(note=note):
                purchase, = extract(note)
                self.assertEqual(purchase.price.value if purchase.price else None, expected)

    def test_arabic_cinema_prices(self):
        from src.violet_v3_models import analyze
        for note, expected in [
            ("حضرت فيلمين بالسينما، كل فيلم بـ ٢٠ دولار", 40),
            ("حضرت فيلمين بالسينما ودفعت ٢٠ دولار بالمجموع", 20),
            ("اشتريت ٣ تذاكر سينما بـ ١٢.٥ دولار للوحدة", 37.5),
        ]:
            with self.subTest(note=note):
                row, = analyze(note, "purchases")["results"]
                self.assertEqual((row["category"], row["amount"], row["currency"]),
                                 ("Entertainment", expected, "USD"))
        self.assertIsNone(extract("تذاكر سينما، كل تذكرة بـ ٢٠ دولار")[0].price)

    def test_attachments(self):
        cases = [
            ("I paid $4 for coffee / $5 for tea", [("coffee",4),("tea",5)]),
            ("coffee 4 USD, actually 5 USD and tea 2 USD", [("coffee",5),("tea",2)]),
            ("دفعت ٣ دولار قهوة / ٤ دولار شاي", [("قهوة",3),("شاي",4)]),
            ("I spent 3 USD on tea and 3 USD on coffee", [("tea",3),("coffee",3)]),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                parts = extract(text)
                self.assertEqual(len(parts), len(expected))
                for p, (item, value) in zip(parts, expected):
                    self.assertIn(item, p.description)
                    self.assertEqual((p.price.value,p.price.currency), (value,"USD"))
                    self.assertIn(str(value), text[p.price.start:p.price.end].translate(str.maketrans("٣٤","34")))

    def test_bundle(self):
        self.assertEqual(len(extract("bread / milk for 4 USD")), 1)
        self.assertEqual(len(extract("coffee 4 USD / 350000 LBP")), 1)
