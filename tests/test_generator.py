"""Offline tests. Run with:  python -m unittest discover -s tests"""
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from baselines.bm25 import BM25  # noqa: E402
from baselines.extraction import extract  # noqa: E402
from benchmark.generator import generate  # noqa: E402


class GeneratorTests(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(generate(1234).question_full, generate(1234).question_full)

    def test_exactly_one_right_option_and_balanced_letters(self):
        letters = Counter()
        for seed in range(1000, 1160):
            c = generate(seed)
            right = [o for o in c.options if not o["breaks"]]
            self.assertEqual(len(right), 1)
            self.assertEqual(right[0]["letter"], c.answer)
            letters[c.answer] += 1
        self.assertEqual(set(letters.values()), {20})

    def test_each_attribute_value_shared_by_half_of_the_options(self):
        c = generate(1001)
        for slot in ("diet", "day", "area"):
            self.assertEqual(sum(slot in o["breaks"] for o in c.options), 4)

    def test_fact_is_in_the_message_it_claims(self):
        for seed in range(1000, 1050):
            c = generate(seed)
            for f in c.facts.values():
                msg = next(m for m in c.messages if m.role == "user" and m.turn == f.turn)
                self.assertIn(f.sentence, msg.content)
                self.assertEqual(msg.fact_slot, f.slot)

    def test_implicit_phrasing_hides_the_keyword(self):
        for seed in range(1000, 1200):
            for f in generate(seed).facts.values():
                if f.style == "implicit":
                    self.assertNotIn(f.key.lower().replace("the ", ""), f.sentence.lower())


class BaselineTests(unittest.TestCase):
    def test_bm25_ranks_the_matching_document_first(self):
        docs = ["We talked about bikes and the river.", "I'm vegan, so the place has to work for that.", "Museums open at ten."]
        self.assertEqual(BM25(docs).rank("vegan restaurant")[0], 1)

    def test_extraction_on_seen_phrasings(self):
        self.assertEqual(extract("I'm vegan, so the place has to work for that."), {"diet": "vegan"})
        self.assertEqual(extract("The dinner is planned for Friday."), {"day": "Friday"})
        self.assertEqual(extract("The dinner should be within walking distance of the old town.")["area"], "the old town")


if __name__ == "__main__":
    unittest.main()
