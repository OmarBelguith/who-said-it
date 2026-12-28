import json
import unittest
from pathlib import Path

from who_said_it.desk import START, Session, decide, score
from who_said_it.shop import TEST, truth

RESULTS = sorted((Path(__file__).parent.parent / "results").glob("*-*.json"))
KEEP = ("op", "target", "when", "then", "position")


class Desk(unittest.TestCase):
    def test_every_recorded_run_replays_to_the_same_rules_and_score(self):
        self.assertTrue(RESULTS)
        for f in RESULTS:
            with self.subTest(f.stem):
                d = json.loads(f.read_text())
                method, noise, seed, _ = d["sid"].split("-", 3)
                changes = d["merged"] + [m[0] for m in d["memory"]] + d.get("pending", [])
                s = Session(method, noise, seed)
                for rnd in range(8):
                    batch = sorted((c for c in changes if c["proposed"] == rnd), key=lambda c: int(c["id"][1:]))
                    # A change still waiting at the end was not recorded; keep the numbering in step.
                    for c in batch:
                        s.count = int(c["id"][1:]) - 1
                        q = {**{k: c[k] for k in KEEP if k in c}, "id": c["id"], "score": 0, "seen": 0, "harm": 0, "proposed": rnd}
                        (s.merged if method == "accept" else s.pending).append(q)
                    s.round += 1
                    s._next_batch()
                self.assertEqual(s.log, d["log"])

    def test_scoring(self):
        self.assertEqual(score(START), {"accuracy": 0.444, "wrong_refund_eur_per_1000": 43122})
        self.assertEqual(sum(decide([], c) == "reject" for c in TEST), len(TEST))
        self.assertTrue(any(truth(c) == "replace" for c in TEST))

    def test_hidden_runs_see_the_same_returns_without_the_source(self):
        a, b = Session("accept", "selfserving", "1").view(), Session("accept", "hidden", "1").view()
        strip = lambda v: [{k: x for k, x in c.items() if k != "feedback_from"} for c in v["cases"]]
        self.assertEqual(strip(a), strip(b))
        self.assertEqual({c["feedback_from"] for c in b["cases"]}, {"not recorded"})

    def test_a_bad_change_saves_nothing(self):
        s = Session("accept", "clean", "1")
        good = {"op": "add", "when": [["reason", "==", "wrong_item"]], "then": "refund", "position": 0}
        for bad in ({"op": "add", "when": [["photo", "==", "true"]], "then": "refund"}, {"op": "remove", "target": "r99"}, {"op": "add", "when": [["x", "==", 1]], "then": "refund"}):
            self.assertIn("error", s.propose([good, bad]))
        self.assertEqual((s.round, s.merged), (0, []))
        self.assertTrue(s.propose([good])["ok"])


if __name__ == "__main__":
    unittest.main()
