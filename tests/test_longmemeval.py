"""Invariants of the LongMemEval states. Skipped when the data has not been downloaded."""
import unittest

from benchmark.longmemeval import DATA_DIR, FILE, cells, items


@unittest.skipUnless((DATA_DIR / FILE).exists(), "LongMemEval not downloaded (python experiments/lme_fetch.py)")
class TestStates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dev = items("dev")
        cls.answerable = [i for i in cls.dev if not i.abstention]

    def test_split_sizes(self):
        self.assertEqual(len(self.dev), 102)
        self.assertEqual(len(self.answerable), 99)

    def test_evicted_and_never_share_the_window(self):
        for i in self.answerable[:20]:
            self.assertEqual(i.window("evicted"), i.window("never"))

    def test_window_never_holds_evidence_unless_visible(self):
        for i in self.answerable[:20]:
            evidence = {t["content"].strip() for si in i.evidence_sessions for t in i.sessions[si] if t.get("has_answer")}
            shown = {m["content"] for m in i.window("evicted")}
            self.assertFalse(evidence & shown)
            self.assertTrue(len(i.window("visible")) > len(i.window("evicted")))

    def test_record_differs_only_by_the_evidence_sessions(self):
        for i in self.answerable[:20]:
            self.assertEqual(i.listed("visible"), i.listed("evicted"))
            self.assertEqual(set(i.listed("evicted")) - set(i.listed("never")), set(i.evidence_sessions))

    def test_abstention_questions_have_one_state(self):
        self.assertTrue(all(c[1] == "evicted" for c in cells(abstention=True)))


if __name__ == "__main__":
    unittest.main()
