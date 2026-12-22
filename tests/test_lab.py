import json
import unittest
from itertools import product
from lab import DATA, DIMENSIONS, NA, audit, score
from quadratics import check, solve


class Rubric(unittest.TestCase):
    def test_all_vectors(self):
        options = (0, 1, 2, NA)
        vectors = product(options[:3], options, options[:3], options, options)
        for v in vectors:
            with self.subTest(vector=v):
                result = score(dict(zip(DIMENSIONS, v)))
                n = 5 - v.count(NA)
                total = sum(i for i in v if i != NA)
                threshold = {2: 3, 3: 5, 4: 6, 5: 8}[n]
                expected = "ACCEPTABLE"
                if total == 2*n:
                    expected = "EXCELLENT"
                if 0 in v or v[0] == 1 or v[4] == 1 or total < threshold:
                    expected = "FAIL"
                self.assertEqual(result, dict(total=total, maximum=2*n,
                                             minimum=threshold, overall=expected))

                if v[2] == 0:
                    self.assertEqual(score(dict(zip(DIMENSIONS, v)), True), result)
                else:
                    with self.assertRaises(ValueError):
                        score(dict(zip(DIMENSIONS, v)), True)

    def test_dataset(self):
        rows = json.loads(DATA.read_text(encoding="utf8"))
        self.assertEqual(len(list(audit(rows))), 8)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            list(audit(rows[:1]*2))
        for key, bad in (("reference_set", ["3"]), ("reference_set", []),
                         ("total", 10), ("overall", "EXCELLENT"),
                         ("hard_constraint_violation", True), ("learner_work", None),
                         ("scores", {}), ("reference_set", ["3", "3", "-1/2"])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                list(audit([{**rows[0], key: bad}]))


class Roots(unittest.TestCase):
    def test_constant(self):
        for c in (0, 3):
            with self.assertRaises(ValueError):
                solve([0, 0, c], "real")

    def test_parameter_specialization(self):
        # (m-1)x² + 2x - 1 = 0
        for m, roots in [(1, ["1/2"]), (0, ["1"]), (2, ["-1+sqrt(2)", "-1-sqrt(2)"])]:
            self.assertEqual(check([m-1, 2, -1], "real", roots), "correct")


def root_test(coeff, domain, answer, expected):
    def test(self):
        self.assertEqual(check(coeff, domain, answer), expected, repr(answer))
    return test


examples = [
    ([2, -5, -3], "real", [
        [["3", "-1/2"], ["-0.5", "3"], ["6/2", "−0,5"], ["3", "-1/2", "3"]],
        [[], ["3"], ["3", "1/2"], ["-3", "1/2"], ["3", "-1/2", "0"]],
        [["3+i"], ["1/0"], ["2**3"], ["abc"], ["sqrt()"], ["3; -1/2"]],
        [None, "", [""]]]),
    ([4, -12, 9], "real", [
        [["3/2"], ["1.5", "3/2"], ["12/8"], ["1,5"]],
        [[], ["-3/2"], ["3/2", "0"]]]),
    ([2, -4, -2], "real", [
        [["1+sqrt(2)", "-(sqrt(2)-1)"], ["(2-sqrt(8))/2", "(2+sqrt(8))/2"]],
        [["2.414", "-0.414"], ["1+sqrt(2)"]]]),
    ([1, 2, 5], "real", [
        [[], "∅", "no real solutions"], [["1", "-3"], ["0"]],
        [["-1+2*i", "-1-2*i"], ["sqrt(-1)"]]]),
    ([1, 2, 5], "complex", [
        [["-1+2*i", "-1-2*i"], ["-1-sqrt(-4)", "-1+sqrt(-4)"]],
        [[], ["-1+2*i"], ["1+2*i", "1-2*i"]]]),
    ([1, -4, 13], "complex", [
        [["2+3*I", "2-3*I"], ["2-sqrt(-9)", "2+sqrt(-9)"]],
        [["2+3*i"], []]]),
    ([1, -4, 13], "real", [[[]], [["2"]]]),
    ([1, 0, 9], "complex", [[["3*i", "-3*i"]], [["3", "-3"]]]),
]
index = 0
for coeff, domain, groups in examples:
    for status, answers in zip(("correct", "incorrect", "unsupported", "unanswered"), groups):
        for answer in answers:
            index += 1
            setattr(Roots, f"test_{index:02}_{domain}_{status}",
                    root_test(coeff, domain, answer, status))
