import json
import unittest
from copy import deepcopy

from lab import DATA, audit
from quadratics import check
from review import packet, compare


class QA(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads(DATA.read_text(encoding="utf8"))

    def test_ambiguous_entry(self):
        for text in ["3,-1/2", "1,000", "2, 3"]:
            self.assertEqual(check([2, -5, -3], "real", [text]), "unsupported")
        self.assertEqual(check([1, 2, 5], "real", ["   "]), "unanswered")
        self.assertEqual(check([1, 2, 5], "real", []), "correct")

    def test_large_discriminant(self):
        for term in ("sqrt(2499999999)", "2*sqrt(2499999999/4)"):
            entries = ["-50000+" + term, "-50000-" + term]
            self.assertEqual(check([1, 100000, 1], "real", entries), "correct")

    def test_template_integrity(self):
        r = self.rows[0]
        for patch in (dict(id="QD-001 "), dict(domain="complex"),
                      dict(prompt=r["prompt"].replace("− 5x", "+ 5x"))):
            with self.assertRaises(ValueError):
                list(audit([{**r, **patch}]))

    def test_draft_anchors(self):
        rows = json.loads(DATA.with_name("proposed_anchors.json").read_text(encoding="utf8"))
        self.assertEqual([result["overall"] for _, result in audit(rows)],
                         ["ACCEPTABLE", "EXCELLENT", "EXCELLENT"])

    def test_review(self):
        rows = packet(self.rows)
        self.assertNotEqual([r["id"] for r in rows], [r["id"] for r in self.rows])
        by_id = {r["id"]: r for r in self.rows}
        for r in rows:
            original = by_id[r["id"]]
            r.update(scores=original["scores"], rationale="Example",
                     hard_constraint_violation=original["hard_constraint_violation"])
        other = deepcopy(rows)
        self.assertEqual(compare(rows, other)["cohen_kappa"], 1)
        self.assertIsNone(compare(rows[:1], other[:1])["cohen_kappa"])
        item = next(r for r in other if r["id"] == "QD-008")
        item["scores"]["teaching_quality"] = 1
        next(r for r in other if r["id"] == "QD-004")["hard_constraint_violation"] = False
        diff = compare(rows, other)["disagreements"]
        self.assertIn("teaching_quality", diff["QD-008"])
        self.assertIn("hard_constraint_violation", diff["QD-004"])
        item["rationale"] = None
        with self.assertRaisesRegex(ValueError, "QD-008"):
            compare(rows, other)
