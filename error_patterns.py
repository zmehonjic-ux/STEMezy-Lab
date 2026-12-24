"""Link a wrong quadratic answer to slips that would produce it.

A match is a hypothesis for the teacher. The learner gets a question, not a cause.
"""
from dataclasses import dataclass, replace
from fractions import Fraction
from math import isqrt

# For each slip: the learner's question and the teacher's next step when it recurs.
SLIPS = {
    "sign-b": ("What is b in this equation? What is −b?", "Check the sign of −b"),
    "denominator": ("What did you divide by? What is 2a here?", "Check division by 2a"),
    "root-of-d": ("Did you use D or √D in the formula?", "Check the step from D to √D"),
    "sign-4ac": ("Write out 4ac using the values of a and c from the equation. What do you get?",
                 "Check the sign of 4ac"),
    "order": ("In b² − 4ac, which operation did you do first?", "Check the order of operations"),
    "square-b": ("Multiply b by itself, with its sign. What do you get?", "Check the value of b²"),
    "one-wrong": ("One of your values is a root. Substitute each value into the equation. "
                  "Which one gives 0?", "Practise checking by substitution"),
    "one-missing": ("", "Practise finding both roots"),
}
SUBSTITUTE = "Substitute each value into the equation. Does it give 0?"
FACTORS = "Set each factor equal to 0. What does each one give?"  # reversed sign when c = 0


@dataclass(frozen=True)
class Finding:
    causes: tuple
    question: str
    note: str


def pair(numerator, root, denominator):
    return frozenset(Fraction(numerator + s*root, denominator) for s in (-1, 1))


def discriminant_slips(a, b, c):
    """Wrong values of D as (slip, value, note)."""
    d = b*b - 4*a*c
    found = [("sign-4ac", b*b + 4*a*c, "a sign error in 4ac"),
             ("order", (b*b - 4)*a*c, "subtracting 4 before multiplying"),
             ("square-b", 2*b - 4*a*c, "doubling b instead of squaring it")]
    if b < 0:
        found.append(("square-b", -b*b - 4*a*c, "taking the square of b as negative"))
    return [(slip, value, f"Fits D = {value} instead of {d}, from {how}.")
            for slip, value, how in found if value != d]


def root_slips(a, b, c):
    """Wrong solution sets as (slip, values, note)."""
    d = b*b - 4*a*c
    w = isqrt(max(d, 0))
    if w*w != d:
        return []  # only rational roots can be typed
    found = [("sign-b", pair(b, w, 2*a), "Reversed signs. Fits using b instead of −b, "
              "miscopying the sign of b or reversing the signs in the factors."),
             ("root-of-d", pair(-b, d, 2*a), f"Fits using D = {d} instead of √D = {w}.")]
    for k in sorted({1, 2, a} - {2*a}):
        how = "leaving out the division" if k == 1 else f"dividing by {k} instead of 2a"
        found.append(("denominator", pair(-b, w, k), f"Fits {how}. Here 2a = {2*a}."))
    for slip, value, note in discriminant_slips(a, b, c):
        if value >= 0 and isqrt(value)**2 == value:
            found.append((slip, pair(-b, isqrt(value), 2*a), note))
    return [item for item in found if item[1] != pair(-b, w, 2*a)]


def match(slips, answer):
    return combine([(slip, note) for slip, value, note in slips if value == answer])


def combine(hits):
    """Keep every explanation. Ask about a specific step only if a single slip fits."""
    causes = tuple(dict.fromkeys(slip for slip, _ in hits))
    if not hits:
        return None
    question = SLIPS[causes[0]][0] if len(causes) == 1 else ""
    return Finding(causes, question, " Or: ".join(note for _, note in hits))


def explain_discriminant(coefficients, value):
    return match(discriminant_slips(*coefficients), value)


def explain_none(coefficients):
    """Explain the answer that no real solution exists. It takes a negative D.

    Incomplete quadratics are usually solved without the formula, so nothing is guessed there.
    """
    a, b, c = coefficients
    slips = discriminant_slips(a, b, c) if b and c else []
    return combine([(slip, note) for slip, value, note in slips if value < 0])


def explain_roots(coefficients, values, expected):
    """Explain a wrong or incomplete set of distinct values."""
    a, b, c = coefficients
    values, expected = frozenset(values), frozenset(expected)
    if values < expected:
        note = "One root is missing."
        if c == 0 and 0 not in values:
            note += " Fits dividing by x, which loses 0."
        elif b == 0:
            note += " Fits taking only one square root."
        return Finding(("one-missing",), "", note)
    found = match(root_slips(a, b, c), values)
    if c == 0 and found and found.causes == ("sign-b",):
        return replace(found, question=FACTORS)
    if found is None and len(values) == 2 and len(values & expected) == 1:
        return Finding(("one-wrong",), SLIPS["one-wrong"][0], "One value is a root. The other is not.")
    return found
