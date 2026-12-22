"""Quadratic equations for a class trial, from the easiest kind on.

Everyone gets the same kinds in the same order, but with other numbers. Neighbours cannot copy and
their results stay comparable.
"""
import random
from fractions import Fraction
from functools import lru_cache
from math import isqrt

from checkpoints import checkpoints
from practice import Exercise
from quadratics import check, equation

SMALL = range(1, 7)
BOTH = (-3, -2, -1, 1, 2, 3)


def expand(p, q, a=1):
    """Coefficients of (x − p)(ax − q)."""
    return a, -(a*p + q), p*q


KINDS = (
    [(1, 0, -k*k) for k in range(2, 10)],                                      # x² − 9 = 0
    [(1, b, 0) for b in range(-9, 10) if abs(b) > 1],                          # x² − 5x = 0
    [expand(p, q) for p in SMALL for q in SMALL if p < q],                     # two positive roots
    [expand(p, -q) for p in SMALL for q in SMALL if p != q],                   # opposite signs
    [expand(-p, -q) for p in SMALL for q in SMALL if p < q],                   # two negative roots
    [expand(p, p) for p in range(-7, 8) if abs(p) > 1],                        # one double root
    [expand(p, q, 2) for p in BOTH for q in (-5, -3, -1, 1, 3, 5) if 2*p + q],  # 2x² + bx + c = 0
    [expand(p, q, 3) for p in BOTH for q in (-4, -2, -1, 1, 2, 4) if 3*p + q],  # 3x² + bx + c = 0
)
SAME_SQUARE = "Two numbers have this square, one positive and one negative."
ZERO_PRODUCT = "A product is 0 when one of its factors is 0."
ONE_SOLUTION = "D = 0, so there is one solution."


def deal(seats, questions, rng=random):
    """Coefficients for every seat and question, each with a similar equation for after a worked solution."""
    hands = [[] for _ in range(seats)]
    for kind in KINDS[:questions]:
        cards = rng.sample(kind, len(kind))
        for seat, hand in enumerate(hands):
            hand.append([cards[(seat + skip) % len(cards)] for skip in (0, len(cards)//2)])
    return hands


@lru_cache(maxsize=1024)
def quadratic(a, b, c):
    """The exercise for ax² + bx + c = 0 with rational roots."""
    d = b*b - 4*a*c
    w = isqrt(d)
    roots = tuple(sorted({Fraction(-b - w, 2*a), Fraction(-b + w, 2*a)}))
    if check([a, b, c], "real", [str(root) for root in roots]) != "correct":
        raise ValueError(f"No exact answer for {a}, {b}, {c}")
    formula = b != 0 and c != 0
    return Exercise(equation((a, b, c)), "x ∈ {" + ", ".join(map(show, roots)) + "}",
                    solution(a, b, c, d, w, roots), "quadratic", roots, (a, b, c),
                    checkpoints("quadratic", dict(a=a, b=b, c=c)) if formula else (),
                    (a == 1, b == 0, c == 0, len(roots)))


def show(n):
    return str(n).replace("-", "−")


def group(n):
    return f"({show(n)})" if n < 0 else show(n)


def solution(a, b, c, d, w, roots):
    """Worked steps in signs that need no translation. The few sentences are in texts.py."""
    both = ", ".join(f"x{i} = {show(root)}" for i, root in zip("₁₂", roots))
    if b == 0:
        return f"x² = {show(Fraction(-c, a))}", SAME_SQUARE, both
    if c == 0:
        factor = equation((0, a, b))
        return (f"x({factor.removesuffix(' = 0')}) = 0", ZERO_PRODUCT, "x = 0",
                f"{factor} ⇒ x = {show(Fraction(-b, a))}", both)
    product = 4*a*c
    difference = f"{b*b} − {group(product)}" + (f" = {b*b} + {-product}" if product < 0 else "")
    start = (f"a = {a}, b = {show(b)}, c = {show(c)}",
             f"D = b² − 4ac = {group(b)}² − 4 · {a} · {group(c)} = {difference} = {d}")
    if d == 0:
        return *start, ONE_SOLUTION, f"x = −b / (2a) = {show(-b)} / {2*a} = {show(roots[0])}"
    return (*start, f"−b = {show(-b)}, √D = {w}, 2a = {2*a}",
            f"x = (−b ± √D) / (2a) = ({show(-b)} ± {w}) / {2*a}",
            f"x₁ = ({show(-b)} − {w}) / {2*a} = {show(roots[0])}",
            f"x₂ = ({show(-b)} + {w}) / {2*a} = {show(roots[1])}")
