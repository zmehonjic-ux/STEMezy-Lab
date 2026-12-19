"""Local teacher workspace and student preview. Run with one Uvicorn worker."""
import csv
import json
from io import StringIO
import re
import sqlite3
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
from practice import build, render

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


class Assignment(BaseModel):
    topic: Literal["algebra", "fractions", "quadratic", "linear-system", "sequence",
                   "simplify", "mixed", "add-sub", "mul-div"] = "algebra"
    seed: int = Field(default=4, ge=0, le=999999)
    count: int = Field(default=3, ge=1, le=12)


class Action(BaseModel):
    revision: str = Field(max_length=40)
    learner: int = Field(ge=0, le=2)
    index: int = Field(ge=0, le=11)
    kind: Literal["hint", "check", "discriminant", "step"]
    slot: int | None = Field(default=None, ge=0, le=2)
    values: list[str] = Field(default_factory=list, max_length=2)


@dataclass
class Progress:
    solved: int = 0
    first: int = 0
    attempts: int = 0
    hints: set = field(default_factory=set)
    retries: int = 0
    steps: int = 0
    results: dict = field(default_factory=dict)
    log: list = field(default_factory=list)

    def recommendation(self, total):
        if self.retries >= 2:
            return "Targeted support"
        if self.solved < total:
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


def save(db, lesson):
    revision, _, _, group = lesson
    data = [dict(asdict(p), hints=sorted(p.hints)) for p in group]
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
        data["hints"] = set(data["hints"])
        data["results"] = {int(k): v for k, v in data["results"].items()}
        group.append(Progress(**data))
    return revision, config, items, group


def number(text):
    text = text.strip().replace("−", "-").replace(",", ".")
    if not re.fullmatch(r"[+-]?\d{1,10}(?:[.]\d{1,10}|/[1-9]\d{0,9})?", text):
        raise ValueError
    return Fraction(text)


def grade(item, values):
    if len(values) != len(LABELS.get(item.topic, ["Answer"])):
        raise ValueError
    raw = values[0].strip()
    if item.topic == "quadratic":
        roots = [number(x) for x in raw.split(";")]
        if len(roots) > 2:
            raise ValueError
        distinct = set(roots)
        if len(distinct) != len(roots):
            return "You entered the same value twice. Enter each distinct root once."
        expected = set(item.expected)
        if distinct < expected:
            return "That root works. Is there another distinct root?"
        correct = distinct == expected
    elif item.topic == "mixed":
        if not re.fullmatch(r"\d{1,8} \d{1,8}/[1-9]\d{0,7}", raw):
            raise ValueError
        whole, part = raw.split()
        correct = 0 < number(part) < 1 and int(whole) + number(part) == item.expected[0]
    elif item.topic == "simplify":
        value = number(raw)
        if value == item.expected[0] and raw != str(value):
            return "The value is correct. Write it as a fraction in lowest terms."
        correct = value == item.expected[0]
    else:
        correct = tuple(map(number, values)) == item.expected
    return "Correct" if correct else "Check your calculation and try again."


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
    idx = group[learner].solved
    task = None
    if idx < len(items):
        it = items[idx]
        task = dict(prompt=it.prompt, labels=LABELS.get(it.topic, ["Answer"]), topic=it.topic,
                    checks=[dict(label=step.label, formula=step.formula,
                                 result=group[learner].results.get(i))
                            for i, step in enumerate(it.checks)],
                    hint=HINT[it.topic] if idx in group[learner].hints else None)
    rows = [dict(solved=p.solved, first=p.first, attempts=p.attempts, hints=len(p.hints),
                 advice=p.recommendation(len(items)), log=p.log[-12:]) for p in group]
    return dict(revision=revision, config=config, rows=rows, history=history, task=task, learner=learner)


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
        message = apply_action(current, a)
        save(db, current)
        return {**snapshot(db, current, a.learner), "message": message}


def apply_action(current, a):
    rev, _, items, group = current
    p = group[a.learner]
    if rev != a.revision or a.index != p.solved or a.index >= len(items):
        raise HTTPException(409, "Lesson changed. Reload the page.")
    item = items[a.index]
    if any(len(x) > 48 for x in a.values):
        raise HTTPException(422, "Use shorter numeric answers.")
    try:
        if a.kind == "hint":
            p.hints.add(a.index)
            message = HINT[item.topic]
        elif a.kind in ("step", "discriminant"):
            slot = 0 if a.kind == "discriminant" else a.slot
            if (a.kind == "discriminant" and item.topic != "quadratic"
                    or slot is None or slot >= len(item.checks) or len(a.values) != 1):
                raise ValueError
            step = item.checks[slot]
            passed = number(a.values[0]) == step.expected
            message = f"{step.label} verified." if passed else step.retry
            p.steps += 1
            p.results[slot] = dict(value=a.values[0], passed=passed, message=message)
        else:
            message = grade(item, a.values)
            p.attempts += 1
            if message == "Correct":
                if not p.retries and a.index not in p.hints and not p.steps:
                    p.first += 1
                p.solved += 1
                p.retries = p.steps = 0
                p.results.clear()
            else:
                p.retries += 1
                if p.retries >= 2:
                    p.hints.add(a.index)
    except ValueError:
        raise HTTPException(422, "Check notation. Use 3/4, 0.75 or the format shown. No attempt recorded.")
    p.log = (p.log + [f"{a.index + 1} · {message}"])[-12:]
    return message


@app.get("/api/progress.csv")
def export_progress():
    with transaction() as db:
        revision, config, _, group = current_lesson(db)
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["learner", "topic", "seed", "assignment_id", "questions",
                     "solved", "independent", "attempts", "hints"])
    for i, p in enumerate(group, 1):
        writer.writerow([f"A{i:02}", config.topic, config.seed, revision, config.count,
                         p.solved, p.first, p.attempts, len(p.hints)])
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
