"""Run from formal/lean after lake build. Use only synthetic classroom items."""
from collections import Counter
from fractions import Fraction
from math import isqrt
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from classroom import grade
from practice import build

LABELS = {
    "Correct": "correct",
    "That root works. Is there another distinct root?": "missing",
    "You entered the same value twice. Enter each distinct root once.": "duplicate",
    "Check your calculation and try again.": "wrong",
}


def cases():
    items = [item for seed in (4, 17, 31, 42) for item in build("quadratic", 25, seed)]
    if not any(len(item.expected) == 1 for item in items):
        raise RuntimeError("Need a repeated root in the test set")
    for item in items:
        a, b, c = item.coefficients
        w = isqrt(b*b - 4*a*c)
        x, y = item.expected[0], item.expected[-1]
        for raw in dict.fromkeys([str(x), str(y), f"{x};{y}", f"{y};{x}",
                                  f"{x};{x}", "100", f"{x};100", "100;100",
                                  "3/2;1,5", "0", "-6;1.5"]):
            fields = [a, b, c, w]
            for token in raw.split(";"):
                value = Fraction(token.replace(",", "."))
                fields.extend([value.numerator, value.denominator])
            yield " ".join(map(str, fields)), LABELS[grade(item, [raw])], raw


def main():
    rows = list(cases())
    result = subprocess.run(
        ["lake", "env", "lean", "--run", "Compare.lean"],
        input="".join(row + "\n" for row, _, _ in rows),
        text=True, stdout=subprocess.PIPE, check=True,
    )
    counts = Counter()
    for (row, expected, raw), actual in zip(rows, result.stdout.splitlines(), strict=True):
        if actual != expected:
            raise RuntimeError(f"{row} ({raw}): Python {expected}, Lean {actual}")
        counts[actual] += 1
    if set(counts) != set(LABELS.values()):
        raise RuntimeError(f"Incomplete coverage: {counts}")
    print(f"{len(rows)} comparisons, {len(set(r[0] for r in rows))} distinct vectors, "
          f"0 mismatches. {dict(counts)}")


if __name__ == "__main__":
    main()
