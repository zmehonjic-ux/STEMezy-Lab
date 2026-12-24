"""Local teacher workspace and student preview. Run with one Uvicorn worker."""
import csv
import json
import sqlite3
from contextlib import closing, contextmanager
from functools import lru_cache
from hashlib import sha256
from io import StringIO
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

import readiness
from lesson import LABELS, SOLUTION_AFTER, Progress, Refused, Rounded, act, hint, number
from practice import build, render, similar

app = FastAPI(title="STEMezy Classroom")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
WEB = Path(__file__).parent / "web"
app.mount("/web", StaticFiles(directory=WEB), name="web")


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
    db.execute("UPDATE lessons SET progress=?, solved=?, attempts=? WHERE revision=?",
               (json.dumps([p.saved() for p in group]), sum(p.solved for p in group),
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
    group = [Progress.load(data if "question" in data else upgrade(data)) for data in json.loads(progress)]
    return revision, config, items, group


def upgrade(data):
    """Read progress saved before answers were stored. The old log kept messages only."""
    log = []
    for line in data["log"]:
        place, _, message = line.partition(" · ")
        log.append(dict(question=int(place) - 1, version=0, kind="message", status="", value="",
                        causes=[], note=message))
    return dict(data, log=log, question=data["solved"], worked=[], helped=data["solved"] in data["hints"])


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
                        hint=hint(it) if selected.helped else None,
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
    if any(len(x) > 48 for x in a.values):
        raise HTTPException(422, "Use shorter numeric answers.")
    item = open_exercise(config, p)
    slot = 0 if a.kind == "discriminant" and item.topic == "quadratic" else a.slot
    try:
        status, message = act(p, item, a.kind, a.values, slot)
    except Refused as exc:
        raise HTTPException(409, str(exc)) from exc
    except Rounded as exc:
        raise HTTPException(422, "Enter the exact value as a fraction, such as 3/4. No attempt recorded.") from exc
    except ValueError as exc:
        raise HTTPException(422, "Check notation. Use 3/4, 0.75 or the format shown. No attempt recorded.") from exc
    if a.kind == "check" and p.retries == SOLUTION_AFTER:
        message += " You can also open a worked solution."
    return status, message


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
