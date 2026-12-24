"""Rules of a lesson, shared by the demo and the class trial. Judge an entry, keep progress, open help."""
import re
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from fractions import Fraction

from error_patterns import SLIPS, SUBSTITUTE, explain_discriminant, explain_none, explain_roots

HINT = {
    "quadratic": "Identify a, b and c with their signs. What does b² − 4ac tell you?",
    "linear-system": "Eliminate one variable. Substitute the pair into both equations.",
    "sequence": "Count the gaps from the first term. Then multiply the mean of the endpoints by n.",
    "simplify": "Find the greatest common divisor. Divide both numbers by it.",
    "mixed": "Divide the numerator by the denominator. What remains after the whole units?",
    "add-sub": "Find a common denominator before combining the numerators.",
    "mul-div": "For division, invert the second fraction first. Then multiply across.",
}
# Incomplete quadratics have a shorter way than the formula.
NO_LINEAR_TERM = "Leave x² alone on one side. Which numbers have that square?"
NO_CONSTANT = "Take x out as a common factor. When is a product equal to 0?"
LABELS = {"quadratic": ["Distinct roots, separated by ;"],
          "linear-system": ["x", "y"], "sequence": ["Last term", "Sum"],
          "mixed": ["Mixed number (e.g. 2 1/3)"]}
SOLUTION_AFTER = 3  # unsuccessful attempts before a worked solution opens. Provisional.
NONE = "∅"  # the answer that no real solution exists


class Refused(Exception):
    """The action is not available for the open question."""


class Rounded(ValueError):
    """The entry is a decimal cut off or rounded from a third. Ask for the fraction."""


@dataclass(frozen=True)
class Verdict:
    status: str
    message: str
    causes: tuple = ()
    note: str = ""
    targeted: bool = False  # the message asks about a specific step


@dataclass
class Progress:
    question: int = 0  # questions finished, solved or not
    version: int = 0  # 1 for the similar question after a worked solution
    solved: int = 0
    first: int = 0
    attempts: int = 0
    hints: set = field(default_factory=set)
    worked: set = field(default_factory=set)
    log: list = field(default_factory=list)  # every answer, step check and hint
    # State of the open question
    retries: int = 0
    steps: int = 0
    results: dict = field(default_factory=dict)
    helped: bool = False  # the topic hint is visible
    showing: bool = False  # the worked solution is open

    def record(self, kind, status="", value="", causes=(), note="", message="", targeted=False):
        self.log.append(dict(question=self.question, version=self.version, kind=kind, status=status,
                             value=value, causes=list(causes), note=note, message=message,
                             targeted=targeted, at=round(time.time())))

    def leave(self, solved=False):
        """Close the open question. A similar one follows the first worked solution."""
        if solved or self.version:
            self.question, self.version = self.question + 1, 0
        else:
            self.version = 1
        self.solved += solved
        self.retries = self.steps = 0
        self.results.clear()
        self.helped = self.showing = False

    def recommendation(self, total):
        """Suggest a next step from this set alone. Two questions with one slip make a pattern."""
        places, failed = defaultdict(set), Counter()
        for entry in self.log:
            where = entry["question"], entry["version"]
            for cause in entry["causes"] if len(entry["causes"]) == 1 else ():
                places[cause].add(where)
            if entry["kind"] == "answer" and entry["status"] != "correct":
                failed[where] += 1
        slip = max(places, key=lambda cause: len(places[cause]), default=None)
        if slip and len(places[slip]) >= 2:
            return SLIPS[slip][1]
        if self.retries >= 2 or max(failed.values(), default=0) >= SOLUTION_AFTER:
            return "Targeted support"
        if self.question < total:
            return "In progress" if self.log else "Not started"
        return "Independent" if self.first == total else "Consolidate"

    def saved(self):
        """Plain values for JSON."""
        return dict(vars(self), hints=sorted(self.hints), worked=sorted(self.worked))

    @classmethod
    def load(cls, data):
        return cls(**dict(data, hints=set(data["hints"]), worked=set(data["worked"]),
                          results={int(slot): result for slot, result in data["results"].items()}))


def number(text):
    text = text.strip().replace("−", "-").replace(",", ".")
    if not re.fullmatch(r"[+-]?\d{1,10}(?:[.]\d{1,10}|/[1-9]\d{0,9})?", text):
        raise ValueError
    return Fraction(text)


def rounded(text):
    """Recognise 0,33 or 1,67, which stand for thirds.

    The answer itself is not consulted, so the request for a fraction does not give away a right one.
    """
    digits = text.strip().replace(",", ".").partition(".")[2]
    if not digits:
        return False
    value, scale = number(text), 10**len(digits)
    third = Fraction(round(value*3), 3)
    return third.denominator == 3 and value*scale in (int(third*scale), round(third*scale))


def hint(item):
    if item.coefficients and 0 in item.coefficients[1:]:
        return NO_CONSTANT if item.coefficients[1] else NO_LINEAR_TERM
    return HINT[item.topic]


def grade_none(item):
    """Judge the answer that no real solution exists. Every equation here has one, so D went wrong."""
    step = item.checks[0].retry if item.checks else hint(item)
    found = explain_none(item.coefficients)
    if found is None:
        return Verdict("wrong", step, targeted=True)
    return Verdict("wrong", found.question or step, found.causes, found.note, targeted=True)


def grade(item, values):
    """Judge an answer. For quadratics, look for a slip that explains it."""
    if len(values) != len(LABELS.get(item.topic, ["Answer"])):
        raise ValueError
    raw = values[0].strip()
    if item.topic == "quadratic":
        if raw == NONE:
            return grade_none(item)
        roots = [number(x) for x in raw.split(";")]
        if len(roots) > 2:
            raise ValueError
        if any(map(rounded, raw.split(";"))):
            raise Rounded
        distinct = set(roots)
        if len(distinct) != len(roots):
            return Verdict("duplicate", "You entered the same value twice. Enter each distinct root once.")
        expected = set(item.expected)
        if distinct == expected:
            return Verdict("correct", "Correct")
        found = explain_roots(item.coefficients, distinct, expected)
        if distinct < expected:
            return Verdict("missing", "That root works. Is there another distinct root?",
                           found.causes, found.note)
        if found is None:
            return Verdict("wrong", SUBSTITUTE)
        return Verdict("wrong", found.question or SUBSTITUTE, found.causes, found.note,
                       targeted=bool(found.question))
    elif item.topic == "mixed":
        if not re.fullmatch(r"\d{1,8} \d{1,8}/[1-9]\d{0,7}", raw):
            raise ValueError
        whole, part = raw.split()
        correct = 0 < number(part) < 1 and int(whole) + number(part) == item.expected[0]
    elif item.topic == "simplify":
        value = number(raw)
        if value == item.expected[0] and raw != str(value):
            return Verdict("unreduced", "The value is correct. Write it as a fraction in lowest terms.")
        correct = value == item.expected[0]
    else:
        correct = tuple(map(number, values)) == item.expected
    return Verdict("correct", "Correct") if correct else Verdict("wrong", "Check your calculation and try again.")


def act(p, item, kind, values=(), slot=None):
    """Apply one learner action to the open question. Return its status and message.

    Raise ValueError for notation that cannot be read. Such an entry is not an attempt.
    """
    if kind == "hint":
        p.hints.add(p.question)
        p.helped = True
        p.record("hint")
        return "hint", hint(item)
    if kind == "solution":
        if p.retries < SOLUTION_AFTER:
            raise Refused(f"A worked solution opens after {SOLUTION_AFTER} attempts.")
        p.worked.add(p.question)
        p.showing = True
        p.record("solution")
        return "solution", ""
    return check_answer(p, item, values) if kind == "check" else check_step(p, item, slot, values)


def check_step(p, item, slot, values):
    if slot is None or slot >= len(item.checks) or len(values) != 1:
        raise ValueError
    step, value = item.checks[slot], number(values[0])
    passed, found = value == step.expected, None
    if not passed and item.topic == "quadratic" and slot == 0:
        found = explain_discriminant(item.coefficients, value)
    if passed:
        message = f"{step.label} verified."
    else:
        message = found.question if found and found.question else step.retry
    p.steps += 1
    p.results[slot] = dict(value=values[0], passed=passed, message=message)
    status = "right" if passed else "retry"
    p.record("step", status, f"{step.label}: {values[0].strip()}", found.causes if found else (),
             found.note if found else "", message, targeted=bool(found and found.question))
    return status, message


def check_answer(p, item, values):
    verdict = grade(item, values)
    labels = LABELS.get(item.topic, ["Answer"])
    entry = values[0].strip()
    if len(labels) > 1:
        entry = ", ".join(f"{label}: {value.strip()}" for label, value in zip(labels, values))
    p.attempts += 1
    p.record("answer", verdict.status, entry, verdict.causes, verdict.note, verdict.message,
             verdict.targeted)
    if verdict.status == "correct":
        if not (p.version or p.retries or p.steps or p.question in p.hints):
            p.first += 1
        p.leave(solved=True)
        return verdict.status, verdict.message
    p.retries += 1
    if verdict.targeted:
        p.hints.add(p.question)
    elif p.retries >= 2:  # nothing specific to ask about, so open the topic hint
        p.hints.add(p.question)
        p.helped = True
    if p.helped:
        p.log[-1]["auto_hint"] = True
    return verdict.status, verdict.message
