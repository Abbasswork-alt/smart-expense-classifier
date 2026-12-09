"""Taxonomy, cross-language grouping, noisy offsets, and classifier compatibility."""
import random
import unittest
from pathlib import Path

from src.scenario_generation import (CATEGORIES, LANGUAGES, build_plans, load_catalog, render)
from src.text_processing import clean_text

ROOT = Path(__file__).resolve().parents[1]


class ScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog(ROOT / "data/scenario_catalog.tsv")
        cls.plans = build_plans(cls.catalog, 500, 20261201)

    def test_purchase_meaning_overrides_location(self):
        concepts = {c["subcategory"]: c for c in self.catalog}
        expected = {"plate": "Shopping", "produce": "Food", "taxi": "Transport",
                    "consultation": "Health", "phone_device": "Shopping", "mobile_plan": "Bills",
                    "router": "Shopping", "broadband": "Bills", "water": "Food",
                    "water_service": "Bills", "heating_oil": "Bills", "fuel": "Transport",
                    "hotel": "Other", "airport_meal": "Food", "parking": "Transport",
                    "toiletries": "Shopping", "haircut": "Other"}
        for concept, label in expected.items():
            with self.subTest(concept=concept):
                self.assertEqual(concepts[concept]["category"], label)

    def test_all_cardinalities_and_languages_keep_catalog_splits(self):
        concept_splits = {}
        parallel_splits = {}
        counts = {}
        for plan in self.plans:
            for language in LANGUAGES:
                row = render(plan, language, random.Random(str(plan["parallel_id"]) + language))
                self.assertGreater(row["word_count"], 5)
                self.assertEqual(row["categories"], sorted({e["category"] for e in row["events"]}))
                self.assertEqual(row["event_count"], len(row["categories"]))
                self.assertEqual(row["source"], {"arabic": "arabic", "english": "everyday", "mixed": "mixed"}[language])
                if row["event_count"] > 1:
                    self.assertIsNone(row["target_category"])
                else:
                    self.assertEqual(row["target_category"], row["categories"][0])
                for event in row["events"]:
                    self.assertEqual(row["description"][event["start"]:event["end"]], event["text"])
                    previous = concept_splits.setdefault(event["concept_id"], row["split"])
                    self.assertEqual(previous, row["split"])
                self.assertEqual(parallel_splits.setdefault(row["parallel_id"], row["split"]), row["split"])
                key = language, row["event_count"]
                counts[key] = counts.get(key, 0) + 1
        for language in LANGUAGES:
            self.assertEqual([counts[language, n] for n in range(1, 5)], [400, 60, 30, 10])

    def test_family_ids_survive_the_existing_training_cleaner(self):
        normalized = {}
        # Numeric hexadecimal identifiers previously lost information in clean_text.
        for plan in self.plans:
            key = clean_text(plan["family"])
            meaning = tuple(sorted(c["concept_id"] for c in plan["concepts"]))
            self.assertEqual(normalized.setdefault(key, meaning), meaning)

    def test_deterministic_rebuild_and_seed_variation(self):
        self.assertEqual(self.plans, build_plans(self.catalog, 500, 20261201))
        self.assertNotEqual(self.plans, build_plans(self.catalog, 500, 41))
        plan = next(p for p in self.plans if len(p["concepts"]) == 4)
        self.assertEqual(render(plan, "mixed", random.Random(5)), render(plan, "mixed", random.Random(5)))

    def test_invalid_size_is_rejected(self):
        for size in (0, 499, -500):
            with self.assertRaises(ValueError):
                build_plans(self.catalog, size, 1)


if __name__ == "__main__":
    unittest.main()
