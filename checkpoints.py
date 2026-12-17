"""Teacher-selected intermediate quantities, calculated from the problem operands."""
from dataclasses import dataclass
from math import gcd, isqrt, lcm


@dataclass(frozen=True)
class Checkpoint:
    label: str
    expected: int
    retry: str
    formula: str = ""


def checkpoints(topic, m):
    if topic == "quadratic":
        a, b, c = m["a"], m["b"], m["c"]
        disc = b*b - 4*a*c
        return (
            Checkpoint("Discriminant", disc, "Recheck b² − 4ac. Keep the sign of c.", "D = b² − 4ac"),
            Checkpoint("Square root of D", isqrt(disc), "Use the nonnegative square root. Square it to check.", "√D"),
            Checkpoint("Denominator", 2*a, "Double the coefficient of x².", "2a"),
        )
    if topic == "linear-system":
        a, b, c, d, e, f = m["coeffs"]
        return (
            Checkpoint("Determinant", a*e - b*d, "Subtract the second diagonal product from the first.", "D = a₁b₂ − a₂b₁"),
            Checkpoint("Determinant for x", c*e - b*f, "Replace the x column with the constants.", "Dₓ = c₁b₂ − c₂b₁"),
            Checkpoint("Determinant for y", a*f - c*d, "Replace the y column with the constants.", "Dᵧ = a₁c₂ − a₂c₁"),
        )
    if topic == "sequence":
        gaps = m["n"] - 1
        return (
            Checkpoint("Number of gaps", gaps, "The first term is already present.", "n − 1"),
            Checkpoint("Change from first to last", gaps*m["d"], "Multiply the gap count by the signed difference.", "(n − 1)d"),
        )
    if topic == "simplify":
        a, b = m["raw"]
        return (Checkpoint("Greatest common divisor", gcd(a, b), "Find the largest integer dividing both numbers."),)
    if topic == "mixed":
        whole, rest = divmod(m["num"], m["den"])
        return (Checkpoint("Whole units", whole, "How many complete groups fit?"),
                Checkpoint("Remainder", rest, "Subtract the complete groups from the numerator."))
    left, right = m["f1"], m["f2"]
    if topic == "add-sub":
        common = lcm(left.denominator, right.denominator)
        return (
            Checkpoint("Least common denominator", common, "Find the smallest positive multiple of both denominators."),
            Checkpoint("First numerator over the LCD", int(left*common), "Scale numerator and denominator by the same factor."),
            Checkpoint("Second numerator over the LCD", int(right*common), "Use the second fraction’s scale factor."),
        )
    if topic == "mul-div":
        factor = right if m["op"] == "*" else 1/right
        return (
            Checkpoint("Product numerator before reducing", left.numerator*factor.numerator,
                       "Multiply across the top. For division, first invert the second fraction."),
            Checkpoint("Product denominator before reducing", left.denominator*factor.denominator,
                       "Multiply across the bottom after any inversion."),
        )
    raise ValueError("Unknown topic")
