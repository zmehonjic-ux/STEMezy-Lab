"""Ungraded quadratic prerequisites. Keep v1 item order stable for saved sessions."""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Skill:
    name: str
    reminder: str
    items: tuple
    hypothesis: str = ""
    format: str = ""


# Each item contains the prompt, canonical answer and optionally a diagnostic response.
SIGNS = "May be applying the visible operation to magnitudes and keeping the first sign."
BANK = (
    Skill("Signed addition", "Start at the first number and move right when adding a positive number.",
          (("−7 + 4", "-3", "-11"), ("−9 + 2", "-7", "-11"), ("−5 + 8", "3", "-13")), SIGNS),
    Skill("Signed subtraction", "Subtracting a positive number moves you left on the number line.",
          (("−7 − 4", "-11", "-3"), ("−8 − 3", "-11", "-5"), ("−6 − 2", "-8", "-4")), SIGNS),
    Skill("Negative factors", "Two negative factors give a positive product.",
          (("(−3) · (−4)", "12"), ("(−5) · (−2)", "10"), ("(−2) · (−7)", "14"))),
    Skill("Squared negatives", "Multiply the entire base inside the parentheses by itself.",
          (("(−5)²", "25"), ("(−3)²", "9"), ("(−8)²", "64"))),
    Skill("Minus outside a power", "Without parentheses, square the number before applying the leading minus.",
          (("−5²", "-25"), ("−4²", "-16"), ("−7²", "-49"))),
    Skill("Absolute value", "The square root of a square is the distance from zero.",
          (("√((−6)²)", "6"), ("|−9|", "9"), ("√((−4)²)", "4"))),
    Skill("Order of operations", "Finish the product before subtracting it.",
          (("25 − 4 · 2 · 3", "1", "126"), ("18 − 3 · 4", "6", "60"),
           ("20 − 2 · 3 · 2", "8", "108")), "May be subtracting before multiplying."),
    Skill("Subtracting a negative", "Find the sign of the product. Subtracting a negative means adding its opposite.",
          (("9 − 4 · 2 · (−5)", "49"), ("7 − (−3)", "10"), ("4 − 2 · (−6)", "16"))),
    Skill("Principal square root", "The radical symbol asks for the nonnegative square root.",
          (("√49", "7", "±7"), ("√36", "6", "±6"), ("√81", "9", "±9")),
          "May be giving both solutions of a square equation."),
    Skill("Division", "Evaluate the whole numerator before dividing.",
          (("(−6 + 2) / 4", "-1"), ("(−7 + 1) / 3", "-2"), ("(−9 + 3) / 4", "-3/2"))),
    Skill("Zero product", "Set each factor equal to zero, including any factor x.",
          (("x(x − 5) = 0", "0;5", "5"), ("x(x + 3) = 0", "-3;0", "-3"),
           ("x(2x − 8) = 0", "0;4", "4")), "May have divided by x and lost zero."),
    Skill("Factoring out x", "Divide each term by x. Expand your result to check both terms.",
          (("3x² − 5x = x( ___ )", "3x-5", "3x-5x"),
           ("2x² + 7x = x( ___ )", "2x+7", "2x+7x"),
           ("x² − 4x = x( ___ )", "x-4", "x-4x")),
          "May be dividing only the first term by x. Ask the learner to expand the brackets.",
          "Enter only the expression inside the brackets, using x and integer coefficients."),
    Skill("Fraction value", "Compare the numerator with the denominator. Divide the top number by the bottom number.",
          (("2 / 4", "1/2", "2"), ("3 / 12", "1/4", "4"), ("5 / 10", "1/2", "2")),
          "The answers match the reciprocals. Ask which number was divided by which.",
          "Enter a decimal or a fraction in lowest terms."),
)

V1_SIZE = 11


def polynomial(raw):
    """Allow short sums of integer terms, including common unsimplified mistakes."""
    raw = raw.lower().replace("²", "^2")
    if raw.startswith("(") and raw.endswith(")"):
        raw = raw[1:-1]
    if re.search(r"\d\s+\d", raw):
        raise ValueError
    raw = "".join(raw.split())
    term = r"(?:(?:[0-9]{1,8}\*?)?x(?:\^2)?|[0-9]{1,8})"
    if not re.fullmatch(r"[+-]?" + term + r"(?:[+-]" + term + r"){0,3}", raw):
        raise ValueError
    return raw.replace("*", "").lstrip("+")


def coefficients(expr):
    totals = [0, 0, 0]
    for part in re.findall(r"[+-]?[^+-]+", expr):
        degree = 2 if "^2" in part else int("x" in part)
        factor = part.split("x")[0]
        totals[degree] += int(factor + "1" if factor in ("", "+", "-") else factor)
    return totals


def normalize(raw, item, number):
    if raw is None:
        return None
    raw = raw.strip().replace("−", "-")
    if "x" in item[1]:
        expression = polynomial(raw)
        return item[1] if coefficients(expression) == coefficients(item[1]) else expression
    if " / " in item[0] and item[0][0].isdigit() and "/" in raw:
        raw = raw.replace(" / ", "/")
        value = number(raw)
        if int(raw.split("/")[1]) != value.denominator:
            raise ValueError
    if item[0].startswith("√") and raw.startswith(("±", "+/-")):
        return "±" + str(number(raw.replace("+/-", "±")[1:]))
    parts = raw.split(";")
    if len(parts) > (2 if ";" in item[1] else 1):
        raise ValueError
    return ";".join(str(n) for n in sorted(map(number, parts)))


def plan(answers, legacy=False):
    # Preserve the original follow-up positions for sessions started before v2.
    order = []
    blocks = [(0, V1_SIZE), (V1_SIZE, len(BANK))] if legacy else [(0, len(BANK))]
    for start, end in blocks:
        offset = len(order)
        order.extend((i, 0) for i in range(start, end))
        for i, response in enumerate(answers[offset:offset + end - start], start):
            if response != BANK[i].items[0][1]:
                order.extend([(i, 1), (i, 2)])
    return order


def result(skill, responses):
    evidence = []
    errors = matches = 0
    for item, value in zip(skill.items, responses):
        evidence.append(f"{item[0]} → {value if value is not None else 'Unsure'} (expected {item[1]})")
        if value is not None and value != item[1]:
            errors += 1
            matches += len(item) == 3 and value == item[2]
    if errors >= 2:
        action = "Targeted review"
    elif responses[-2:] == [item[1] for item in skill.items[1:]] or len(responses) == 1:
        action = "Continue"
    else:
        action = "Check independently"
    return dict(skill=skill.name, evidence=evidence, action=action,
                hypothesis=skill.hypothesis if matches >= 2 else "")


def view(answers, report=False, legacy=False):
    order = plan(answers, legacy)
    index = len(answers)
    if index < len(order):
        i, j = order[index]
        prompt, expected, *_ = BANK[i].items[j]
        block = [pair for pair in order if bool(pair[1]) == bool(j)
                 and (not legacy or (pair[0] < V1_SIZE) == (i < V1_SIZE))]
        phase = "Additional check" if legacy and i >= V1_SIZE else "Initial check"
        return dict(phase="Follow-up" if j else phase, prompt=prompt, format=BANK[i].format,
                    position=block.index((i, j)) + 1, total=len(block), roots=";" in expected)
    groups = [[] for _ in BANK]
    for (i, _), value in zip(order, answers):
        groups[i].append(value)
    rows = [result(skill, group) for skill, group in zip(BANK, groups)]
    if report:
        return dict(rows=rows)
    return dict(reminders=[skill.reminder for skill, row in zip(BANK, rows)
                           if row["action"] == "Targeted review"],
                uncertain=any(row["action"] == "Check independently" for row in rows))
