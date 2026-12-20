import unittest
from src.conversation import extract


class AttachmentTests(unittest.TestCase):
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
