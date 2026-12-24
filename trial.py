"""Class trial of quadratic equations on the learners' own phones. Run: python trial.py

This computer is the teacher's desk. Phones on the same network open its address and enter a
four-digit code. The codes are random and the app never asks for a name.
"""
import argparse
import csv
import hmac
import ipaddress
import json
import secrets
import socket
import sqlite3
import threading
import time
import webbrowser
from collections import Counter, defaultdict
from contextlib import closing, contextmanager, suppress
from datetime import datetime
from io import BytesIO, StringIO
from pathlib import Path
from typing import Annotated, Literal

import pilot
try:
    import segno
except ImportError:
    from reportlab.graphics.barcode import qrencoder
import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from lesson import NONE, SOLUTION_AFTER, Progress, Refused, Rounded, act, hint, number
from questions import KINDS, deal, quadratic
from texts import LANGUAGES, dictionary

DATABASE = Path(__file__).parent / "private" / "trial.sqlite3"
WEB = Path(__file__).parent / "web"
HOTSPOT = "192.168.137.1"  # this computer on the mobile hotspot of Windows
PIN = f"{secrets.randbelow(10**6):06}"  # opens the desk on another device until the app stops
KEY = secrets.token_urlsafe()
MISSES = defaultdict(list)  # recent wrong codes and PINs by address

app = FastAPI(title="STEMezy Class Trial", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/web", StaticFiles(directory=WEB), name="web")


@app.middleware("http")
async def numeric_host(request: Request, call_next):
    """Phones use the address, never a name. A foreign page that points its name here gets nothing."""
    host = request.url.hostname or ""
    try:
        host == "localhost" or ipaddress.ip_address(host)
    except ValueError:
        return PlainTextResponse("Open the address from the slip.", 400)
    return await call_next(request)


DB_LOCK = threading.Lock()


@contextmanager
def storage():
    try:
        DATABASE.parent.mkdir(exist_ok=True)
        with DB_LOCK, closing(sqlite3.connect(DATABASE, timeout=5)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS trials (
                id INTEGER PRIMARY KEY, created TEXT, lang TEXT, questions INTEGER, open INTEGER)""")
            db.execute("""CREATE TABLE IF NOT EXISTS seats (code TEXT PRIMARY KEY,
                trial INTEGER REFERENCES trials ON DELETE CASCADE, equations TEXT, progress TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS pilot (
                code TEXT PRIMARY KEY REFERENCES seats ON DELETE CASCADE,
                arm TEXT, started REAL, survey TEXT)""")
            yield db
    except (OSError, sqlite3.Error) as exc:
        raise HTTPException(503, "Something went wrong. Try again.") from exc


def guess(request, right):
    """Let through a right code or PIN. Slow down an address that keeps guessing."""
    now = time.monotonic()
    recent = MISSES[request.client.host] = [t for t in MISSES[request.client.host] if now - t < 60]
    if len(recent) >= 8:
        raise HTTPException(429, "Too many attempts. Wait a minute.")
    if not right:
        recent.append(now)


# Learner

class Seat(BaseModel):
    code: str = Field(pattern=r"^\d{4}$")


class Move(Seat):
    serial: int = Field(ge=0)  # entries the phone has seen. A repeated request does not count twice.
    kind: Literal["check", "step", "hint", "solution", "next", "skip"]
    slot: int | None = Field(default=None, ge=0, le=2)
    values: list[Annotated[str, Field(max_length=24)]] = Field(default_factory=list, max_length=2)


@app.get("/")
async def learner_page():
    return FileResponse(WEB / "trial.html")


@app.get("/api/welcome")
def welcome():
    with storage() as db:
        row = db.execute("SELECT lang FROM trials ORDER BY open DESC, id DESC LIMIT 1").fetchone()
    lang = row["lang"] if row else "en"
    return dict(lang=lang, words=dictionary(lang))


def sit(db, code, request):
    row = db.execute("SELECT * FROM seats JOIN trials ON trials.id = seats.trial WHERE code=?", (code,)).fetchone()
    guess(request, row is not None)
    if row is None:
        raise HTTPException(404, "This code is not on the list. Check all four digits.")
    return row, Progress.load(json.loads(row["progress"]))


def exercise(row, question, version):
    return quadratic(*json.loads(row["equations"])[question][version])


def view(row, p, status=""):
    state = dict(code=row["code"], open=bool(row["open"]), question=p.question, total=row["questions"],
                 solved=p.solved, serial=len(p.log), status=status, task=None, worked=None)
    if row["questions"] == 10:
        state.update(pilot=True, lang=row["lang"])
    if p.question >= row["questions"]:
        return state
    item = exercise(row, p.question, p.version)
    state["equation"] = item.prompt
    if p.showing:
        state["worked"] = dict(steps=item.steps, similar=not p.version)
        return state
    here = [entry for entry in p.log if entry["kind"] == "answer"
            and (entry["question"], entry["version"]) == (p.question, p.version)]
    state["task"] = dict(feedback=here[-1]["message"] if here else "", hint=hint(item) if p.helped else "",
                         solution=p.retries >= SOLUTION_AFTER,
                         steps=[dict(label=step.label, formula=step.formula, **p.results.get(slot, {}))
                                for slot, step in enumerate(item.checks)])
    if state.get("pilot"):
        state["task"].update(steps=[], solution=False, last=pilot.last(p),
                             lead=here[-1].get("lead", "") if here else "")
    return state


def pilot_view(db,row,p,status=""):
    state = view(row,p,status)
    if state.get("pilot"):
        if row["open"] and p.question < 10:
            db.execute("UPDATE pilot SET started=COALESCE(started,?) WHERE code=?", (time.time(),row["code"]))
        state["surveyed"] = bool(db.execute("SELECT survey FROM pilot WHERE code=?", (row["code"],)).fetchone()[0])
    return state


class Survey(Seat):
    ratings: list[Annotated[int, Field(ge=1,le=5)] | None] = Field(min_length=5,max_length=5)
    comment: str = Field(default="",max_length=240)


@app.post("/api/survey")
def survey(body: Survey, request: Request):
    """Keep a survey even if the teacher closed the trial while the learner was writing."""
    with storage() as db:
        row,p = sit(db,body.code,request)
        if p.question != 10:
            raise HTTPException(409, "This question has changed.")
        db.execute("UPDATE pilot SET survey=? WHERE code=? AND survey IS NULL",
                   (json.dumps([body.ratings,body.comment.strip()]),body.code))
        if not row["open"]:
            with suppress(OSError):  # the copy may be open in Excel, the database still has the survey
                backup(db,row["trial"])
        return {"ok":True}


@app.post("/api/enter")
def enter(seat: Seat, request: Request):
    with storage() as db:
        return pilot_view(db,*sit(db, seat.code, request))


@app.post("/api/act")
def move(m: Move, request: Request):
    with storage() as db:
        row, p = sit(db, m.code, request)
        if not row["open"]:
            raise HTTPException(403, "The trial is closed. Thank you!")
        if m.serial != len(p.log) or p.question >= row["questions"] or p.showing != (m.kind == "next"):
            raise HTTPException(409, "This question has changed.")
        if row["questions"] == 10:
            arm,started = db.execute("SELECT arm,started FROM pilot WHERE code=?", (m.code,)).fetchone()
            if m.kind not in ("check","skip") or started is None:
                raise HTTPException(409, "This question has changed.")
            try:
                before = p.question
                if m.kind == "skip":
                    status = pilot.skip(p,started)
                else:
                    status = pilot.answer(p,exercise(row,before,0),distinct(m.values),arm,started)
            except ValueError as exc:
                raise unreadable(exc) from exc
            if p.question != before:
                db.execute("UPDATE pilot SET started=NULL WHERE code=?", (m.code,))
        elif m.kind == "skip":
            raise HTTPException(409, "This question has changed.")
        elif m.kind == "next":
            p.leave()
            status = "next"
        else:
            item = exercise(row, p.question, p.version)
            try:
                values = m.values if m.kind != "check" else [distinct(m.values)]
                status, _ = act(p, item, m.kind, values, m.slot)
            except Refused as exc:
                raise HTTPException(409, "This question has changed.") from exc
            except ValueError as exc:
                raise unreadable(exc) from exc
        db.execute("UPDATE seats SET progress=? WHERE code=?", (json.dumps(p.saved()), m.code))
        return pilot_view(db,row,p,status)


def unreadable(exc):
    """The reply to an entry that is not counted."""
    if isinstance(exc, Rounded):
        return HTTPException(422, "Enter the exact value as a fraction, such as 3/4. This attempt was not counted.")
    return HTTPException(422, "Check the notation. Enter a whole number, a fraction such as 3/4 or a decimal such "
                              "as 0,75. This attempt was not counted.")


def distinct(values):
    """Join the boxes. The same value twice is one root, as in x₁ = x₂ for D = 0."""
    if values == [NONE]:
        return NONE
    roots = {}
    for text in filter(None, (value.strip() for value in values)):
        roots.setdefault(number(text), text)
    return "; ".join(roots.values())


# Teacher

def desk(request: Request):
    """The desk opens on this computer, and on another device after the PIN."""
    if (request.client.host not in ("127.0.0.1", "::1")
            and not hmac.compare_digest(request.cookies.get("desk", ""), KEY)):
        raise HTTPException(401, "Enter the PIN shown on the teacher's computer.")


Teacher = Depends(desk)


class Pin(BaseModel):
    pin: str = Field(max_length=12)


class Plan(BaseModel):
    research: bool = False
    seats: int = Field(default=10, ge=1, le=30)
    questions: int = Field(default=5, ge=1, le=len(KINDS))
    lang: Literal[LANGUAGES] = "en"


@app.get("/teacher")
async def desk_page():
    return FileResponse(WEB / "teacher.html")


@app.get("/teacher/slips")
async def slips_page():
    return FileResponse(WEB / "slips.html")


@app.get("/api/words/{lang}")
def words(lang: Literal[LANGUAGES]):
    return dictionary(lang)


@app.post("/api/pin")
def open_desk(body: Pin, request: Request, response: Response):
    right = hmac.compare_digest(body.pin.strip(), PIN)
    guess(request, right)
    if not right:
        raise HTTPException(401, "Wrong PIN.")
    response.set_cookie("desk", KEY, httponly=True, samesite="strict")
    return {}


def codes(count, taken):
    """Random codes. Any two differ in at least two digits, so one mistyped digit opens nobody's work."""
    chosen = []
    while len(chosen) < count:
        code = str(1000 + secrets.randbelow(9000))  # no leading zero, spreadsheets would drop it
        if code not in taken and all(sum(a != b for a, b in zip(code, other)) > 1 for other in chosen):
            chosen.append(code)
    return chosen


@app.post("/api/desk/trials", dependencies=[Teacher])
def start(plan: Plan, request: Request):
    """Open a trial. Earlier ones close and keep every answer."""
    with storage() as db:
        db.execute("UPDATE trials SET open=0")
        trial = db.execute("INSERT INTO trials(created, lang, questions, open) VALUES (?,?,?,1)",
                           (datetime.now().isoformat(" ", "minutes"), plan.lang, 10 if plan.research else plan.questions)).lastrowid
        taken = {code for code, in db.execute("SELECT code FROM seats")}
        if plan.research:
            for code,(arm,hand) in zip(codes(plan.seats,taken),pilot.allocate(plan.seats)):
                db.execute("INSERT INTO seats VALUES (?,?,?,?)",(code,trial,json.dumps(hand),json.dumps(Progress().saved())))
                db.execute("INSERT INTO pilot(code,arm) VALUES (?,?)",(code,arm))
            return overview(db,request,trial)
        db.executemany("INSERT INTO seats VALUES (?,?,?,?)", [
            (code, trial, json.dumps(hand), json.dumps(Progress().saved()))
            for code, hand in zip(codes(plan.seats, taken), deal(plan.seats, plan.questions))])
        return overview(db, request, trial)


@app.get("/api/desk", dependencies=[Teacher])
def look(request: Request, trial: int | None = None):
    with storage() as db:
        return overview(db, request, trial)


@app.post("/api/desk/trials/{trial}/{state}", dependencies=[Teacher])
def switch(trial: int, state: Literal["open", "close"], request: Request):
    with storage() as db:
        if state == "open":
            db.execute("UPDATE trials SET open=0")
        db.execute("UPDATE trials SET open=? WHERE id=?", (state == "open", trial))
        if state == "close" and db.execute("SELECT 1 FROM trials WHERE id=? AND questions=10",(trial,)).fetchone():
            backup(db,trial)
        return overview(db, request, trial)


def backup(db, trial):
    """Write the full export of Pilot C next to the database."""
    copy = DATABASE.with_name(f"PilotC-{trial}.csv")
    tmp = copy.with_suffix(".tmp")
    try:
        tmp.write_text(pilot.report(db,trial,class_of(db,trial),exercise),encoding="utf-8",newline="")
        tmp.replace(copy)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise


@app.delete("/api/desk/trials/{trial}", dependencies=[Teacher])
def delete(trial: int, request: Request):
    with storage() as db:
        DATABASE.with_name(f"PilotC-{trial}.csv").unlink(missing_ok=True)
        db.execute("DELETE FROM trials WHERE id=?", (trial,))
        return overview(db, request, None)


def class_of(db, trial):
    return [(row, Progress.load(json.loads(row["progress"])))
            for row in db.execute("SELECT * FROM seats WHERE trial=? ORDER BY code", (trial,))]


def overview(db, request, trial):
    trials = [dict(row) for row in db.execute(
        "SELECT trials.*, COUNT(code) AS seats FROM trials LEFT JOIN seats ON trial = id GROUP BY id ORDER BY id DESC")]
    chosen = next((row for row in trials if row["id"] == trial or trial is None and row["open"]), None)
    state = dict(trials=trials, trial=chosen, addresses=addresses(), port=request.url.port or 80, pin=PIN,
                 most=len(KINDS))
    if chosen:
        if chosen["questions"] == 10:
            state["surveys"] = db.execute("SELECT COUNT(survey) FROM pilot JOIN seats USING(code) WHERE trial=?", (chosen["id"],)).fetchone()[0]
        now, seats, slips = time.time(), class_of(db, chosen["id"]), Counter()
        outcomes = Counter()
        for _, p in seats:
            outcomes.update(after_mistakes(p.log))
            slips.update({cause for entry in p.log for cause in entry["causes"]})
        state["seats"] = [dict(code=row["code"], question=p.question, solved=p.solved, first=p.first,
                               attempts=p.attempts, hints=len(p.hints), worked=len(p.worked),
                               idle=round(now - p.log[-1]["at"]) if p.log else None,
                               advice=p.recommendation(chosen["questions"])) for row, p in seats]
        state["mistakes"] = {asked: dict(fixed=outcomes[asked, "fixed"],
                                         all=sum(n for (kind, _), n in outcomes.items() if kind == asked))
                             for asked in ("question", "general")}
        state["slips"] = slips.most_common()
    return state


def after_mistakes(log):
    """Follow each wrong answer to the next answer on the same equation.

    Yield what the learner was asked, a specific question or the general advice to substitute, and
    what came next: fixed, helped (a hint or a step check came first), again or solution. A mistake
    without a next answer is still open and stays out.
    """
    for i, entry in enumerate(log):
        if entry["kind"] != "answer" or entry["status"] == "correct":
            continue
        asked = "question" if entry["targeted"] or entry["status"] == "missing" else "general"
        helped = entry.get("auto_hint",False)
        for later in log[i + 1:]:
            if later["kind"] == "answer":
                outcome = "again" if later["status"] != "correct" else "helped" if helped else "fixed"
                yield asked, outcome
                break
            if later["kind"] == "solution":
                yield asked, "solution"
                break
            helped = True


@app.get("/api/desk/trials/{trial}/answers/{code}", dependencies=[Teacher])
def answers(trial: int, code: str):
    with storage() as db:
        rows = [(row, p) for row, p in class_of(db, trial) if row["code"] == code]
    if not rows:
        raise HTTPException(404, "This code is not on the list. Check all four digits.")
    return list(entries(*rows[0]))


def entries(row, p):
    for entry in p.log:
        item = exercise(row, entry["question"], entry["version"])
        yield dict(entry, equation=item.prompt, solution=item.answer)


@app.get("/api/desk/trials/{trial}/pilot.csv", dependencies=[Teacher])
def pilot_export(trial: int, blind: bool=False):
    with storage() as db:
        plan = db.execute("SELECT * FROM trials WHERE id=? AND questions=10",(trial,)).fetchone()
        if not plan:
            raise HTTPException(404, "This trial does not exist.")
        data = pilot.report(db,trial,class_of(db,trial),exercise,blind)
    name = f"PilotC-{trial}-{'blind' if blind else 'data'}.csv"
    return Response(data,media_type="text/csv",headers={"Content-Disposition":f"attachment; filename={name}"})


@app.get("/api/desk/trials/{trial}/answers.csv", dependencies=[Teacher])
def export(trial: int):
    """Every entry of the class. Semicolons and the byte order mark suit Excel in the region.

    The "x = " keeps a spreadsheet from reading 3/4 as a date.
    """
    with storage() as db:
        plan = db.execute("SELECT * FROM trials WHERE id=?", (trial,)).fetchone()
        seats = class_of(db, trial)
    if plan is None:
        raise HTTPException(404, "This trial does not exist.")
    output = StringIO(newline="")
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["code", "time", "question", "similar", "equation", "solution", "kind", "entry",
                     "result", "asked", "possible_slips"])
    for row, p in seats:
        for entry in entries(row, p):
            value = f"x = {entry['value']}" if entry["kind"] == "answer" else entry["value"]
            passed = entry["status"] in ("correct", "right")
            writer.writerow([row["code"], datetime.fromtimestamp(entry["at"]).isoformat(" "),
                             entry["question"] + 1, entry["version"], entry["equation"], entry["solution"],
                             entry["kind"], value, entry["status"], "" if passed else entry["message"],
                             ", ".join(entry["causes"])])
    name = f"trial-{trial}-{plan['created'][:10]}.csv"
    return Response("\ufeff" + output.getvalue(), media_type="text/csv; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})


@app.get("/teacher/qr.svg", dependencies=[Teacher])
def qr(host: str, request: Request, code: str = ""):
    try:
        ipaddress.ip_address(host)
    except ValueError as exc:
        raise HTTPException(422, "Invalid address.") from exc
    if code and (not code.isascii() or len(code)!=4 or not code.isdigit()):
        raise HTTPException(422, "Invalid address.")
    if "segno" not in globals():
        matrix = qrencoder.QRCode(None, qrencoder.QRErrorCorrectLevel.M)
        matrix.addData(link(host, request.url.port or 80, code))
        matrix.make()
        size = matrix.getModuleCount()+8
        path = "".join(f"M{x+4} {y+4}h1v1h-1z" for y,line in enumerate(matrix.modules)
                       for x,bit in enumerate(line) if bit)
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size*8}" height="{size*8}" shape-rendering="crispEdges"><rect width="100%" height="100%" fill="white"/><path d="{path}"/></svg>'
        return Response(svg,media_type="image/svg+xml")
    out = BytesIO()
    segno.make(link(host, request.url.port or 80, code), error="m", micro=False).save(
        out, kind="svg", scale=8, border=2, dark="#102d40", light="white")
    return Response(out.getvalue(), media_type="image/svg+xml")


def link(host, port, code=""):
    return f"http://{host}:{port}/" + (f"#{code}" if code else "")


def addresses():
    """IPv4 addresses of this computer, the likeliest one for the phones first."""
    found = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))  # picks the outgoing address and sends nothing
            found.append(probe.getsockname()[0])
        except OSError:
            pass
    try:
        found += [info[4][0] for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)]
    except OSError:
        pass
    known = [ipaddress.ip_address(address) for address in dict.fromkeys(found)]
    usable = [str(address) for address in known if not (address.is_loopback or address.is_link_local)]
    return sorted(usable, key=lambda address: address != HOTSPOT)


def listen(port=None):
    """Take the given port, or the one from the last start so that printed slips stay valid."""
    memo = DATABASE.with_name("trial-port.txt")
    last = int(memo.read_text()) if memo.exists() else 8000
    for candidate in [port] if port else [last, *range(8000, 8020)]:
        try:
            server = socket.create_server(("0.0.0.0", candidate))
        except OSError:
            continue
        memo.parent.mkdir(exist_ok=True)
        memo.write_text(str(candidate))
        return server, candidate
    raise SystemExit("The port is taken by another program. Choose another one with --port.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, help="8000 unless it is taken")
    parser.add_argument("--no-browser", action="store_true", help="do not open the teacher's page")
    args = parser.parse_args()
    server, port = listen(args.port)
    page = f"http://127.0.0.1:{port}/teacher"
    print(f"\n  Teacher's page: {page}\n"
          "  If Windows asks about the network, allow access only on a trusted private network.\n"
          "  Keep this window open during the lesson. Close it to stop.\n", flush=True)
    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, [page]).start()
    uvicorn.Server(uvicorn.Config(app, log_level="warning", proxy_headers=False)).run(sockets=[server])


if __name__ == "__main__":
    main()
