"""Ungraded quadratic prerequisites. Keep v1 item order stable for saved sessions."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Skill:
    name: str
    reminder: str
    items: tuple
    hypothesis: str = ""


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
)


def normalize(raw, item, number):
    if raw is None:
        return None
    raw = raw.strip().replace("−", "-")
    if item[0].startswith("√") and raw.startswith(("±", "+/-")):
        return "±" + str(number(raw.replace("+/-", "±")[1:]))
    parts = raw.split(";")
    if len(parts) > (2 if ";" in item[1] else 1):
        raise ValueError
    return ";".join(str(n) for n in sorted(map(number, parts)))


def plan(answers):
    order = [(i, 0) for i in range(len(BANK))]
    for i, response in enumerate(answers[:len(BANK)]):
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


def view(answers, report=False):
    order = plan(answers)
    index = len(answers)
    if index < len(order):
        i, j = order[index]
        prompt, expected, *_ = BANK[i].items[j]
        return dict(phase="Follow-up" if j else "Initial check", prompt=prompt,
                    position=index + 1 - (len(BANK) if j else 0),
                    total=len(order) - len(BANK) if j else len(BANK), roots=";" in expected)
    groups = [[] for _ in BANK]
    for (i, _), value in zip(order, answers):
        groups[i].append(value)
    rows = [result(skill, group) for skill, group in zip(BANK, groups)]
    if report:
        return dict(rows=rows)
    return dict(reminders=[skill.reminder for skill, row in zip(BANK, rows)
                           if row["action"] == "Targeted review"],
                uncertain=any(row["action"] == "Check independently" for row in rows))
