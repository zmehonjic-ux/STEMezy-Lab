"""Build matching student and teacher Markdown files from a single verified batch."""
import argparse
import operator
import random
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import count as count_from
from pathlib import Path

from quadratics import check
from checkpoints import checkpoints

MATH = ("quadratic", "linear-system", "sequence")
FRACTIONS = ("simplify", "mixed", "add-sub", "mul-div")
TRACKS = {"algebra": MATH, "fractions": FRACTIONS}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}


@dataclass(frozen=True)
class Exercise:
    prompt: str
    answer: str
    steps: tuple[str, ...]
    topic: str = ""
    expected: tuple = ()
    coefficients: tuple = ()
    checks: tuple = ()
    kind: tuple = field(default=(), repr=False)  # what a similar exercise must share


def math_answer(problem):
    """Derive the displayed key from the quantities checked here."""
    m = problem.metadata
    if problem.topic == "quadratic":
        roots = [str(v) for v in m["roots"]]
        if check([m["a"], m["b"], m["c"]], "real", roots) == "correct":
            return "x ∈ {" + ", ".join(roots) + "}"
    elif problem.topic == "linear-system":
        a, b, c, d, e, f = m["coeffs"]
        x, y = m["solution"]
        if a*e != b*d and a*x + b*y == c and d*x + e*y == f:
            return f"(x, y) = ({x}, {y})"
    elif problem.topic == "sequence":
        terms = [m["a1"] + i*m["d"] for i in range(m["n"])]
        if terms and (terms[-1], sum(terms)) == (m["an"], m["sn"]):
            return f"Term {len(terms)} = {terms[-1]}, sum = {sum(terms)}"
    raise ValueError(f"Invalid answer for {problem.topic}")


def fraction_answer(task):
    m = task.metadata
    if task.category == "simplify":
        value = Fraction(*m["raw"])
    elif task.category == "mixed":
        value = Fraction(m["num"], m["den"])
    elif task.category in ("add-sub", "mul-div"):
        value = OPS[m["op"]](m["f1"], m["f2"])
    else:
        raise ValueError("Unknown fraction task")
    if value != task.answer:
        raise ValueError(f"Invalid answer for {task.category}")
    if task.category == "mixed":
        whole, rest = divmod(value.numerator, value.denominator)
        return f"{whole} {rest}/{value.denominator}"
    return str(value)


def build(topic, count, seed, lang="en"):
    if not 1 <= count <= 100:
        raise ValueError("Count must be between 1 and 100")
    topics = TRACKS.get(topic, (topic,))
    if lang not in ("en", "sr") or (lang == "sr" and topics[0] not in FRACTIONS):
        raise ValueError("Serbian is available for fraction exercises only")
    if topics[0] in MATH:
        from math_gen.generators import GENERATORS
    elif topics[0] in FRACTIONS:
        from fraction_gen.generators import GENERATORS
    else:
        raise ValueError("Unknown topic")

    rng = random.Random(seed)
    items = []
    for i in range(count):
        current = topics[i % len(topics)]
        if current in MATH:
            task = GENERATORS[current](rng)
            answer = math_answer(task)
            m = task.metadata
            coefficients = kind = ()
            if current == "quadratic":
                coefficients = (m["a"], m["b"], m["c"])
                expected = tuple(m["roots"])
                kind = (m["a"] == 1, m["b"] == 0, m["c"] == 0, len(expected))
            elif current == "linear-system":
                expected = tuple(m["solution"])
            else:
                expected = (m["an"], m["sn"])
            item = Exercise(task.prompt_md, answer, tuple(task.steps_md),
                            current, expected, coefficients, checkpoints(current, m), kind)
        else:
            task = GENERATORS[current](rng, lang)
            item = Exercise(task.prompt, fraction_answer(task), tuple(task.steps),
                            current, (task.answer,), checks=checkpoints(current, task.metadata),
                            kind=(task.metadata.get("op"),))
        items.append(item)
    return items


def similar(item, seed, used):
    """Build the first exercise of the same kind from this seed on whose prompt is new."""
    for n in count_from(seed):
        new = build(item.topic, 1, n)[0]
        if new.kind == item.kind and new.prompt not in used:
            return new


def render(items, lang, teacher=False):
    headings = ("Zadaci", "Rešenja") if lang == "sr" else ("Practice", "Answer key")
    lines = ["# " + headings[teacher], ""]
    for number, item in enumerate(items, 1):
        lines.extend([f"## {number}", "", item.prompt, ""])
        if teacher:
            lines.extend([f"**{item.answer}**", ""])
            lines.extend("- " + step for step in item.steps)
            lines.append("")
    return "\n".join(lines)


def export(folder, items, lang):
    folder.mkdir(parents=True, exist_ok=False)
    for name, teacher in [("student.md", False), ("teacher.md", True)]:
        (folder / name).write_text(render(items, lang, teacher), encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", choices=(*TRACKS, *MATH, *FRACTIONS))
    parser.add_argument("--count", type=int, default=6)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--lang", choices=("en", "sr"), default="en")
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    args = parser.parse_args()
    try:
        items = build(args.topic, args.count, args.seed, args.lang)
        export(args.out, items, args.lang)
    except ModuleNotFoundError as exc:
        parser.error(f"{exc}. Install requirements-practice.txt")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
