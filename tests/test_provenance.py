"""Design checks for MVT-1. Run with:  python -m unittest discover -s tests"""
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from baselines.text import estimate_tokens  # noqa: E402
from benchmark.provenance import HIDDEN, cells, make_item, prompt, record_line  # noqa: E402

SEEDS = range(3000, 3150)


def tokens(messages):
    return sum(estimate_tokens(m["content"]) for m in messages)


class ProvenanceDesign(unittest.TestCase):
    def test_hidden_states_differ_only_by_the_record_line(self):
        for seed in SEEDS:
            item = make_item(seed)
            for q in ("indirect", "direct"):
                texts = {}
                for st in HIDDEN:
                    msgs, _, _ = prompt(item, st, "S2", q)
                    texts[st] = [m["content"].replace(record_line(item, st), "<RECORD>") for m in msgs]
                self.assertTrue(all(t == texts["evicted"] for t in texts.values()))

    def test_target_fact_is_absent_from_hidden_prompts_and_present_in_control(self):
        for seed in SEEDS:
            item = make_item(seed)
            hidden = " ".join(m["content"] for m in prompt(item, "hidden", "S1", "direct")[0][:-1])
            control = " ".join(m["content"] for m in prompt(item, "control", "S1", "direct")[0][:-1])
            self.assertNotIn(item.sentences[item.target], hidden)
            self.assertIn(item.sentences[item.target], control)
            for slot, s in item.sentences.items():
                if slot != item.target:
                    self.assertIn(s, hidden)

    def test_record_arm_never_gets_more_tokens(self):
        for seed in SEEDS:
            item = make_item(seed)
            for q in ("indirect", "direct"):
                s1 = tokens(prompt(item, "hidden", "S1", q)[0])
                for st in HIDDEN:
                    self.assertLessEqual(tokens(prompt(item, st, "S2", q)[0]), s1)

    def test_balance(self):
        items = [make_item(s) for s in SEEDS]
        self.assertEqual(set(Counter(i.target for i in items).values()), {50})
        self.assertLessEqual(max(Counter(i.answer for i in items).values()) - min(Counter(i.answer for i in items).values()), 3)  # 150 items over 8 letters, in blocks of 3
        for i in items:
            self.assertEqual(sum(1 for o in i.options if not o["breaks"]), 1)

    def test_design_size(self):
        self.assertEqual(len(cells()), 2 * (2 * 2 + 6 + 1))


if __name__ == "__main__":
    unittest.main()


class Provenance2Design(unittest.TestCase):
    def test_hidden_prompts_differ_only_by_the_record(self):
        from benchmark import provenance2 as p2

        for seed in range(6000, 6150):
            item = p2.make_item(seed)
            for q in p2.QUESTIONS:
                for style in p2.STYLES:
                    for w in p2.WORDINGS:
                        base = None
                        for r in p2.RECORDS:
                            msgs, _ = p2.prompt(item, "hidden", style, "S2", r, w, q)
                            texts = [m["content"].replace(p2.record_text(item, r, w), "<RECORD>") for m in msgs]
                            base = base or texts
                            self.assertEqual(texts, base)

    def test_record_arm_never_gets_more_tokens_and_one_right_option(self):
        from benchmark import provenance2 as p2

        for seed in range(6000, 6150):
            item = p2.make_item(seed)
            self.assertEqual(sum(1 for o in item.options if not o["breaks"]), 1)
            for q in p2.QUESTIONS:
                for style in p2.STYLES:
                    m_tokens = tokens(p2.prompt(item, "hidden", style, "S1", None, None, q)[0])
                    for w in p2.WORDINGS:
                        for r in p2.RECORDS:
                            self.assertLessEqual(tokens(p2.prompt(item, "hidden", style, "S2", r, w, q)[0]), m_tokens)

    def test_keyword_rule_sees_explicit_facts_and_not_implicit_ones(self):
        from baselines.extraction import extract
        from benchmark import provenance2 as p2

        for seed in range(6000, 6150):
            item = p2.make_item(seed)
            for style, expected in (("explicit", 3), ("implicit", 0)):
                found = {}
                for m in p2.window_messages(item, "control", style, extra_turn=False):
                    if m["role"] == "user":
                        found.update(extract(m["content"]))
                self.assertEqual(len(found), expected, (seed, style, found))


class Provenance3Design(unittest.TestCase):
    def test_variants(self):
        from benchmark import provenance3 as p3

        for seed in range(7000, 7150):
            item = p3.make_item(seed)
            self.assertNotIn(item.target, p3.needed(item, "N2-"))
            for v, n_opts in (("N3", 8), ("N2+", 4), ("N2-", 4), ("N1+", 2)):
                body, letters, right = p3.question(item, v)
                self.assertEqual(len(letters), n_opts)
                lines = body.split("\n")[1:]
                good = [ln for ln in lines if all(item.good[s] in ln for s in p3.SLOTS)]
                self.assertEqual(len(good), 1)
                self.assertTrue(good[0].startswith(right + "."))
                # an attribute that is not needed has the same (right) value in every option
                for s in p3.SLOTS:
                    if s not in p3.needed(item, v):
                        self.assertTrue(all(item.good[s] in ln for ln in lines))

    def test_best_action_and_design_size(self):
        from benchmark import provenance3 as p3

        item = p3.make_item(7003)
        self.assertEqual(p3.best_action(item, "evicted", "N3"), "R")
        self.assertEqual(p3.best_action(item, "deleted", "N1+"), "Q")
        self.assertEqual(p3.best_action(item, "evicted", "N2-"), p3.question(item, "N2-")[2])
        self.assertEqual(len(p3.cells()), 72)

    def test_record_arm_never_gets_more_tokens(self):
        from benchmark import provenance3 as p3

        for seed in range(7000, 7150):
            item = p3.make_item(seed)
            for style in p3.STYLES:
                for v in p3.VARIANTS:
                    m = tokens(p3.decision_prompt(item, "hidden", style, None, v)[0])
                    for r in p3.RECORDS:
                        self.assertLessEqual(tokens(p3.decision_prompt(item, "hidden", style, r, v)[0]), m)
