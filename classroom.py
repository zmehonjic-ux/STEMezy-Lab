"""Local teacher workspace and student preview. Run with one Uvicorn worker."""
import csv
import json
from io import StringIO
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from dataclasses import asdict
from functools import lru_cache
from hashlib import sha256
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

import readiness
from error_patterns import SLIPS, SUBSTITUTE, explain_discriminant, explain_roots
from practice import build, render, similar

app = FastAPI(title="STEMezy Classroom")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
WEB = Path(__file__).parent / "web"
app.mount("/web", StaticFiles(directory=WEB), name="web")

HINT = {
    "quadratic": "Identify a, b and c with their signs. What does b² − 4ac tell you?",
    "linear-system": "Eliminate one variable. Substitute the pair into both equations.",
    "sequence": "Count the gaps from the first term. Then multiply the mean of the endpoints by n.",
    "simplify": "Find the greatest common divisor. Divide both numbers by it.",
    "mixed": "Divide the numerator by the denominator. What remains after the whole units?",
    "add-sub": "Find a common denominator before combining the numerators.",
    "mul-div": "For division, invert the second fraction first. Then multiply across.",
}
LABELS = {"quadratic": ["Distinct roots, separated by ;"],
          "linear-system": ["x", "y"], "sequence": ["Last term", "Sum"],
          "mixed": ["Mixed number (e.g. 2 1/3)"]}
SOLUTION_AFTER = 3  # unsuccessful attempts before a worked solution opens. Provisional.


class Assignment(BaseModel):
    topic: Literal["algebra", "fractions", "quadratic", "linear-system", "sequence",
                   "simplify", "mixed", "add-sub", "mul-div"] = "algebra"
    seed: int = Field(default=4, ge=0, le=999999)
    count: int = Field(default=3, ge=1, le=12)


class Action(BaseModel):
    revision: str = Field(max_length=40)
    learner: int = Field(ge=0, le=2)
    index: int = Field(ge=0, le=11)
    version: int = Field(default=0, ge=0, le=1)
    kind: Literal["hint", "check", "discriminant", "step", "solution", "next"]
    slot: int | None = Field(default=None, ge=0, le=2)
    values: list[str] = Field(default_factory=list, max_length=2)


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

    def record(self, kind, status="", value="", causes=(), note=""):
        self.log.append(dict(question=self.question, version=self.version, kind=kind, status=status,
                             value=value, causes=list(causes), note=note))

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
            for cause in entry["causes"]:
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


DATABASE = Path(__file__).parent / "private" / "classroom.sqlite3"


@contextmanager
def transaction():
    try:
        DATABASE.parent.mkdir(exist_ok=True)
        with closing(sqlite3.connect(DATABASE, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS lessons (
                id INTEGER PRIMARY KEY, revision TEXT UNIQUE, created TEXT DEFAULT CURRENT_TIMESTAMP,
                config TEXT, fingerprint TEXT, progress TEXT, solved INTEGER, attempts INTEGER)""")
            yield db
    except (OSError, sqlite3.Error) as exc:
        raise HTTPException(503, "Local storage unavailable. Check the database and retry.") from exc


@lru_cache(maxsize=16)
def exercises(topic, count, seed):
    items = build(topic, count, seed)
    return items, sha256(repr(items).encode()).hexdigest()


@lru_cache(maxsize=128)
def exercise(topic, count, seed, question, version):
    """The assigned question, or a similar one fixed by the set and the question."""
    items, _ = exercises(topic, count, seed)
    if version == 0:
        return items[question]
    return similar(items[question], (seed + 1)*10**6 + question*10**4, {i.prompt for i in items})


def open_exercise(config, p):
    return exercise(config.topic, config.count, config.seed, p.question, p.version)


def save(db, lesson):
    revision, _, _, group = lesson
    data = [dict(asdict(p), hints=sorted(p.hints), worked=sorted(p.worked)) for p in group]
    db.execute("UPDATE lessons SET progress=?, solved=?, attempts=? WHERE revision=?",
               (json.dumps(data), sum(p.solved for p in group),
                sum(p.attempts for p in group), revision))


def assign(db, config):
    items, fingerprint = exercises(config.topic, config.count, config.seed)
    revision = uuid4().hex
    db.execute("UPDATE lessons SET progress=NULL WHERE progress IS NOT NULL")
    db.execute("INSERT INTO lessons(revision,config,fingerprint) VALUES(?,?,?)",
               (revision, config.model_dump_json(), fingerprint))
    db.execute("DELETE FROM lessons WHERE id NOT IN (SELECT id FROM lessons ORDER BY id DESC LIMIT 6)")
    current = (revision, config, items, [Progress() for _ in range(3)])
    save(db, current)
    return current


def current_lesson(db):
    row = db.execute("SELECT revision,config,fingerprint,progress FROM lessons ORDER BY id DESC LIMIT 1").fetchone()
    if row is None:
        return assign(db, Assignment())
    revision, raw, fingerprint, progress = row
    config = Assignment.model_validate_json(raw)
    items, actual = exercises(config.topic, config.count, config.seed)
    if fingerprint != actual:
        raise HTTPException(409, "Exercise generator changed. Assign a new set via /docs.")
    group = []
    for data in json.loads(progress):
        if "question" not in data:
            data = upgrade(data)
        data["hints"], data["worked"] = set(data["hints"]), set(data["worked"])
        data["results"] = {int(k): v for k, v in data["results"].items()}
        group.append(Progress(**data))
    return revision, config, items, group


def upgrade(data):
    """Read progress saved before answers were stored. The old log kept messages only."""
    log = []
    for line in data["log"]:
        place, _, message = line.partition(" · ")
        log.append(dict(question=int(place) - 1, version=0, kind="message", status="", value="",
                        causes=[], note=message))
    return dict(data, log=log, question=data["solved"], worked=[], helped=data["solved"] in data["hints"])


def number(text):
    text = text.strip().replace("−", "-").replace(",", ".")
    if not re.fullmatch(r"[+-]?\d{1,10}(?:[.]\d{1,10}|/[1-9]\d{0,9})?", text):
        raise ValueError
    return Fraction(text)


def grade(item, values):
    """Judge an answer. For quadratics, look for a slip that explains it."""
    if len(values) != len(LABELS.get(item.topic, ["Answer"])):
        raise ValueError
    raw = values[0].strip()
    if item.topic == "quadratic":
        roots = [number(x) for x in raw.split(";")]
        if len(roots) > 2:
            raise ValueError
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


@app.get("/")
async def home():
    return FileResponse(WEB / "index.html")


@app.post("/api/assign")
def new(config: Assignment):
    with transaction() as db:
        return snapshot(db, assign(db, config), 0)


def snapshot(db, current, learner):
    revision, config, items, group = current
    history = [dict(id=i, created=date, config=json.loads(raw), solved=solved, attempts=attempts)
               for i, date, raw, solved, attempts in db.execute(
                   "SELECT id,created,config,solved,attempts FROM lessons WHERE progress IS NULL ORDER BY id DESC")]
    selected = group[learner]
    task = worked = None
    if selected.question < len(items):
        it = open_exercise(config, selected)
        if selected.showing:
            worked = dict(prompt=it.prompt, topic=it.topic, steps=it.steps, similar=not selected.version)
        else:
            task = dict(prompt=it.prompt, labels=LABELS.get(it.topic, ["Answer"]), topic=it.topic,
                        checks=[dict(label=step.label, formula=step.formula, result=selected.results.get(i))
                                for i, step in enumerate(it.checks)],
                        hint=HINT[it.topic] if selected.helped else None,
                        solution=selected.retries >= SOLUTION_AFTER)
    rows = [dict(question=p.question, version=p.version, solved=p.solved, first=p.first,
                 attempts=p.attempts, hints=len(p.hints), worked=len(p.worked),
                 started=bool(p.log), advice=p.recommendation(len(items))) for p in group]
    entries = [dict(entry, prompt=exercise(config.topic, config.count, config.seed,
                                           entry["question"], entry["version"]).prompt)
               for entry in selected.log]
    return dict(revision=revision, config=config, rows=rows, history=history, task=task,
                worked=worked, entries=entries, learner=learner)


@app.get("/api/lesson")
def lesson(learner: int = 0):
    if learner not in range(3):
        raise HTTPException(422, "Unknown learner")
    with transaction() as db:
        return snapshot(db, current_lesson(db), learner)


@app.post("/api/action")
def action(a: Action):
    with transaction() as db:
        current = current_lesson(db)
        status, message = apply_action(current, a)
        save(db, current)
        return {**snapshot(db, current, a.learner), "status": status, "message": message}


def apply_action(current, a):
    """Apply one learner action. Return its status and the message for the learner."""
    rev, config, items, group = current
    p = group[a.learner]
    if (rev != a.revision or (a.index, a.version) != (p.question, p.version)
            or a.index >= len(items) or p.showing != (a.kind == "next")):
        raise HTTPException(409, "Lesson changed. Reload the page.")
    if a.kind == "next":
        p.leave()
        return "next", ""
    item = open_exercise(config, p)
    if a.kind == "hint":
        p.hints.add(p.question)
        p.helped = True
        p.record("hint")
        return "hint", HINT[item.topic]
    if a.kind == "solution":
        if p.retries < SOLUTION_AFTER:
            raise HTTPException(409, f"A worked solution opens after {SOLUTION_AFTER} attempts.")
        p.worked.add(p.question)
        p.showing = True
        p.record("solution")
        return "solution", ""
    if any(len(x) > 48 for x in a.values):
        raise HTTPException(422, "Use shorter numeric answers.")
    try:
        return check_answer(p, item, a) if a.kind == "check" else check_step(p, item, a)
    except ValueError:
        raise HTTPException(422, "Check notation. Use 3/4, 0.75 or the format shown. No attempt recorded.")


def check_step(p, item, a):
    slot = 0 if a.kind == "discriminant" else a.slot
    if (a.kind == "discriminant" and item.topic != "quadratic"
            or slot is None or slot >= len(item.checks) or len(a.values) != 1):
        raise ValueError
    step, value = item.checks[slot], number(a.values[0])
    passed, found = value == step.expected, None
    if not passed and item.topic == "quadratic" and slot == 0:
        found = explain_discriminant(item.coefficients, value)
    if passed:
        message = f"{step.label} verified."
    else:
        message = found.question if found and found.question else step.retry
    p.steps += 1
    p.results[slot] = dict(value=a.values[0], passed=passed, message=message)
    status = "right" if passed else "retry"
    p.record("step", status, f"{step.label}: {a.values[0].strip()}",
             found.causes if found else (), found.note if found else "")
    return status, message


def check_answer(p, item, a):
    verdict = grade(item, a.values)
    labels = LABELS.get(item.topic, ["Answer"])
    entry = a.values[0].strip()
    if len(labels) > 1:
        entry = ", ".join(f"{label}: {value.strip()}" for label, value in zip(labels, a.values))
    p.attempts += 1
    p.record("answer", verdict.status, entry, verdict.causes, verdict.note)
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
    message = verdict.message
    if p.retries == SOLUTION_AFTER:
        message += " You can also open a worked solution."
    return verdict.status, message


@app.get("/api/progress.csv")
def export_progress():
    with transaction() as db:
        revision, config, _, group = current_lesson(db)
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["learner", "topic", "seed", "assignment_id", "questions",
                     "solved", "independent", "attempts", "hints", "worked_solutions"])
    for i, p in enumerate(group, 1):
        writer.writerow([f"A{i:02}", config.topic, config.seed, revision, config.count,
                         p.solved, p.first, p.attempts, len(p.hints), len(p.worked)])
    return PlainTextResponse(output.getvalue(), media_type="text/csv", headers={
        "Content-Disposition": f'attachment; filename="progress-{revision}.csv"',
        "Cache-Control": "no-store",
    })


@app.get("/sheet/{kind}")
def sheet(kind: Literal["teacher", "student"]):
    with transaction() as db:
        items = current_lesson(db)[2]
    return PlainTextResponse(render(items, "en", kind == "teacher"),
                             headers={"Content-Disposition": f'attachment; filename="{kind}.md"'})


class ReadinessAction(BaseModel):
    revision: str = Field(max_length=40)
    index: int = Field(ge=0)
    answer: str | None = Field(max_length=64)
    reset: bool = False


@app.get("/readiness")
def readiness_page():
    return FileResponse(WEB / "readiness.html")


@app.get("/api/readiness/{learner}")
@app.post("/api/readiness/{learner}")
def readiness_session(learner: int, request: Request, action: ReadinessAction | None = None,
                      report: bool = False):
    if learner not in range(3):
        raise HTTPException(404, "Unknown learner.")
    with transaction() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS readiness_v1 (
            learner INTEGER PRIMARY KEY, revision TEXT, answers TEXT)""")
        db.execute("INSERT OR IGNORE INTO readiness_v1 VALUES (?, ?, '[]')", (learner, "v2-" + uuid4().hex))
        revision, saved = db.execute(
            "SELECT revision, answers FROM readiness_v1 WHERE learner=?", (learner,)).fetchone()
        answers = json.loads(saved)
        if request.method == "POST":
            if action is None:
                raise HTTPException(422, "Missing submission.")
            if (action.revision, action.index) != (revision, len(answers)):
                raise HTTPException(409, "Session changed. Reload to continue.")
            if action.reset:
                answers, revision = [], "v2-" + uuid4().hex
            else:
                order = readiness.plan(answers, legacy=not revision.startswith("v2-"))
                if len(answers) >= len(order):
                    raise HTTPException(409, "Check already complete.")
                i, j = order[len(answers)]
                try:
                    answers.append(readiness.normalize(action.answer, readiness.BANK[i].items[j], number))
                except ValueError:
                    raise HTTPException(422, "Check the answer format. No response was recorded.")
            db.execute("UPDATE readiness_v1 SET revision=?, answers=? WHERE learner=?",
                       (revision, json.dumps(answers), learner))
        return dict(revision=revision, index=len(answers), **readiness.view(answers, report, legacy=not revision.startswith("v2-")))
