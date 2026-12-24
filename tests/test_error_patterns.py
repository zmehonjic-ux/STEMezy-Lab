import unittest
from fractions import Fraction as F
from itertools import product
from math import gcd

from error_patterns import (FACTORS, SLIPS, discriminant_slips, explain_discriminant, explain_none,
                            explain_roots, pair, root_slips)
from lesson import NONE, Rounded, grade, rounded
from questions import KINDS, quadratic


def solve(a, b, c):
    """Roots of an equation whose discriminant is a perfect square."""
    d = b*b - 4*a*c
    return pair(-b, next(w for w in range(d + 1) if w*w == d), 2*a)


def equations():
    """Every quadratic that the exercise generator can produce."""
    found = {}
    for q, s, p, r in product((1, 2, 3), (1, 2, 3), range(-9, 10), range(-9, 10)):
        a, b, c = q*s, -(q*r + s*p), p*r
        if gcd(p, q) == gcd(r, s) == 1 and (b, c) != (0, 0) and gcd(a, b, c) == 1:
            found[a, b, c] = frozenset((F(p, q), F(r, s)))
    return found


class ErrorPatterns(unittest.TestCase):
    def explain(self, coefficients, *values):
        return explain_roots(coefficients, {F(v) for v in values}, solve(*coefficients))

    def test_calibration_cases(self):
        # QD-005 used b instead of −b. QD-001 and QD-007 lost the sign of 4ac.
        found = self.explain((1, -6, 8), "-2", "-4")
        self.assertEqual(found.causes, ("sign-b",))
        self.assertIn("What is −b?", found.question)
        for equation, value in [((2, -5, -3), 1), ((1, 4, -12), -32)]:
            found = explain_discriminant(equation, value)
            self.assertEqual(found.causes, ("sign-4ac",))
            self.assertIn("Write out 4ac", found.question)
        self.assertEqual(self.explain((2, -5, -3), "3/2", "1").causes, ("sign-4ac",))

    def test_roadmap_case(self):
        found = explain_discriminant((2, -5, 3), 126)
        self.assertEqual(found.causes, ("order",))
        self.assertIn("which operation", found.question)
        self.assertIn("126 instead of 1", found.note)

    def test_other_slips(self):
        for equation, values, cause, note in [
            ((2, 9, -18), ["-12", "3"], "denominator", "dividing by 2 instead of 2a. Here 2a = 4"),
            ((2, 9, -18), ["-24", "6"], "denominator", "leaving out the division"),
            ((1, -5, 6), ["2", "3"], None, ""),
            ((1, -7, 10), ["-1", "8"], "root-of-d", "D = 9 instead of √D = 3"),
            ((2, 9, -18), ["-6", "1"], "one-wrong", "One value is a root"),
            ((1, -5, 0), ["5"], "one-missing", "dividing by x"),
            ((1, 0, -9), ["3"], "one-missing", "one square root"),
            ((2, 9, -18), ["-6"], "one-missing", "One root is missing."),
            ((1, 2, 1), ["1"], "sign-b", "Reversed signs"),
            ((2, 9, -18), ["1", "2"], None, ""),
            ((2, 9, -18), ["1"], None, ""),
        ]:
            with self.subTest(equation=equation, values=values):
                found = self.explain(equation, *values)
                if cause is None:
                    self.assertIsNone(found)
                else:
                    self.assertEqual(found.causes, (cause,))
                    self.assertIn(note, found.note)

    def test_square_of_b(self):
        # (−5)² taken as −25, and b² taken as 2b
        for value, how in [(-25 - 12, "negative"), (-10 - 12, "doubling")]:
            found = explain_discriminant((1, -5, 3), value)
            self.assertEqual(found.causes, ("square-b",))
            self.assertIn(how, found.note)

    def test_no_real_solutions(self):
        # Only b² + 4ac = −28 is negative here. (b² − 4)ac is 0.
        self.assertEqual(explain_none((1, 2, -8)).causes, ("sign-4ac",))
        self.assertIn("Write out 4ac", grade(quadratic(1, 2, -8), [NONE]).message)
        # Two slips fit, so the learner rechecks the whole discriminant and the teacher sees both.
        self.assertEqual(explain_none((1, 5, -14)).causes, ("sign-4ac", "order"))
        self.assertEqual(grade(quadratic(1, 5, -14), [NONE]).message, "Recheck b² − 4ac. Keep the sign of c.")
        self.assertEqual(explain_none((1, -5, 6)).causes, ("square-b",))
        # x² = 9 and x(x − 5) = 0 need no discriminant.
        for equation in [(1, 0, -9), (1, -5, 0)]:
            self.assertIsNone(explain_none(equation))
        for equation in (equation for kind in KINDS for equation in kind):
            verdict = grade(quadratic(*equation), [NONE])
            self.assertEqual((verdict.status, verdict.targeted, bool(verdict.message)), ("wrong", True, True))

    def test_rounded_thirds(self):
        for text in ["0,33", "0.33", "0,3", "0,66", "0,67", "1,3333", "-0,33", "−2,667", " 0,7 "]:
            self.assertTrue(rounded(text), text)
        for text in ["1/3", "2", "3,0", "0,5", "1,5", "0,25", "0,75", "0,2", "0,34", "0,30", "-2,5"]:
            self.assertFalse(rounded(text), text)
        item = quadratic(3, -7, 2)
        for answer in ["0,33; 2", "2; 0.3333", "1,67"]:
            with self.assertRaises(Rounded):
                grade(item, [answer])
        self.assertEqual(grade(item, ["1/3; 2"]).status, "correct")

    def test_every_generated_equation(self):
        ambiguous = set()
        space = equations()
        self.assertEqual(len(space), 860)
        for equation, roots in space.items():
            self.assertEqual(solve(*equation), roots)
            for slip, values, note in root_slips(*equation):
                self.assertNotEqual(values, roots)
                found = explain_roots(equation, values, roots)
                self.assertIn(slip, found.causes)
                self.assertIn(note, found.note)
                if len(found.causes) > 1:
                    ambiguous.add(equation)
                    self.assertEqual(found.question, "")
                else:
                    # With c = 0 a reversed sign usually comes from the factors, not from the formula.
                    self.assertEqual(found.question, FACTORS if equation[2] == 0 and slip == "sign-b"
                                     else SLIPS[slip][0])
            for slip, value, _ in discriminant_slips(*equation):
                self.assertIn(slip, explain_discriminant(equation, value).causes)
        self.assertEqual(ambiguous, {(1, 0, -1), (4, 0, -1), (6, -35, 49), (6, 35, 49)})
