import json
import unittest
from copy import deepcopy
from lab import DATA
from review import packet, compare


class Review(unittest.TestCase):
    def test_blinding_and_agreement(self):
        source = json.loads(DATA.read_text(encoding="utf8"))
        left = packet(source)
        for blank in left:
            record = next(r for r in source if r["id"] == blank["id"])
            self.assertNotIn("reference_set", blank)
            self.assertNotIn("overall", blank)
            self.assertIsNone(blank["scores"]["correctness"])
            blank.update(scores=record["scores"], rationale="Test",
                         hard_constraint_violation=record["hard_constraint_violation"])
        right = deepcopy(left[::-1])
        next(r for r in right if r["id"] == "QD-007")["scores"]["teaching_quality"] = 1
        report = compare(left, right)
        self.assertEqual(report["matches_and_denominators"]["overall"], [7, 8])
        self.assertEqual(report["matches_and_denominators"]["teaching_quality"], [6, 7])
        with self.assertRaises(ValueError):
            compare(left, right[:-1])
