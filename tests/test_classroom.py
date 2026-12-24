"""End-to-end HTTP checks for the optional classroom."""
import csv
import json
import sqlite3
import unittest
from contextlib import closing
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from importlib.util import find_spec

WEB = all(find_spec(name) for name in ("fastapi", "httpx", "math_gen", "fraction_gen"))
if WEB:
    from fastapi.testclient import TestClient
    from classroom import app, exercise
    from lesson import grade
    from practice import build


@unittest.skipUnless(WEB, "Install requirements-web.txt")
class ClassroomTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "test.sqlite3"
        self.enterContext(patch("classroom.DATABASE", self.db))
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.initial = self.client.post("/api/assign", json={}).json()

    ready = ["-3", "-11", "12", "25", "-25", "6", "1", "49", "7", "-1", "5;0", "3x - 5", "1/2"]

    def check_session(self, values):
        path = "/api/readiness/0"
        state = self.client.get(path).json()
        for value in values:
            self.assertNotIn("rows", state)
            payload = dict(index=state["index"], revision=state["revision"], answer=value)
            response = self.client.post(path, json=payload)
            self.assertEqual(response.status_code, 200)
            state = response.json()
        return state

    def test_readiness_independent_and_isolated(self):
        before = self.client.get("/api/progress.csv").content
        state = self.check_session(self.ready)
        self.assertEqual((state["index"], state["reminders"], state["uncertain"]), (13, [], False))
        self.assertEqual(self.client.get("/api/readiness/1").json()["index"], 0)
        self.assertEqual(before, self.client.get("/api/progress.csv").content)
        self.client.post("/api/assign", json={})
        self.assertEqual(self.check_session([]), state)
        self.assertEqual(self.client.post("/api/readiness/0", json=dict(state, answer="4")).status_code, 409)

    def test_readiness_slip_and_repeated_pattern(self):
        values = self.ready.copy()
        values[0], values[6] = "-11", "126"
        self.assertEqual(self.check_session(values)["total"], 4)
        state = self.check_session(["-7", "3", "60", "8"])
        self.assertEqual(len(state["reminders"]), 1)
        self.assertNotIn("126", str(state))
        rows = self.client.get("/api/readiness/0?report=true").json()["rows"]
        self.assertEqual(rows[0]["action"], "Continue")
        self.assertIn("subtracting", rows[6]["hypothesis"])
        self.assertEqual(len(rows[6]["evidence"]), 3)

    def test_readiness_unsure_and_notation(self):
        values = self.ready.copy()
        values[1], values[8], values[10] = None, "±7", "5"
        state = self.check_session(values + [None, "-8", "6", "9", "−3;0", "0;4"])
        self.assertEqual(state["reminders"], [])
        self.assertTrue(state["uncertain"])

    def test_readiness_factoring_and_reciprocals(self):
        first = self.check_session(self.ready[:11])
        self.assertIn("brackets", first["format"])
        self.check_session(["3x-5x", "2"])
        final = self.check_session(["2x+7x", "x-4", "4", "0,5"])
        self.assertEqual(len(final["reminders"]), 2)
        rows = self.client.get("/api/readiness/0?report=true").json()["rows"]
        self.assertIn("first term", rows[11]["hypothesis"])
        self.assertIn("reciprocals", rows[12]["hypothesis"])

    def test_readiness_equivalent_forms_and_invalid_entries(self):
        path = "/api/readiness/0"
        state = self.check_session(self.ready[:11])
        for bad in ("x/0", "3x--5", "x(x-2)", "3 4x"):
            self.assertEqual(self.client.post(path, json=dict(state, answer=bad)).status_code, 422)
        fraction = self.check_session(["-5 + 3*x"])
        self.assertEqual(self.client.post(path, json=dict(fraction, answer="2/4")).status_code, 422)
        self.assertEqual(self.check_session(["0,5"])["reminders"], [])

    def test_readiness_legacy_followups_retain_positions(self):
        old = ["-11", *self.ready[1:10], "0;5", "-7", "3"]
        self.check_session([])
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("UPDATE readiness_v1 SET revision='old', answers=? WHERE learner=0",
                       (json.dumps(old),))
        state = self.check_session([])
        self.assertEqual((state["phase"], state["total"]), ("Additional check", 2))
        final = self.check_session(["3x-5", "2", "1/4", "1/2"])
        self.assertEqual(final["reminders"], [])
        rows = self.client.get("/api/readiness/0?report=true").json()["rows"]
        self.assertEqual(len(rows[0]["evidence"]), 3)
        self.assertEqual(rows[11]["action"], "Continue")
        self.assertFalse(rows[12]["hypothesis"])

    def test_readiness_conflict_and_invalid_input(self):
        path = "/api/readiness/0"
        state = self.check_session([])
        payload = dict(revision=state["revision"], index=0, answer="1/0")
        self.assertEqual(self.client.post(path, json=payload).status_code, 422)
        self.assertEqual(state, self.check_session([]))
        partial = self.check_session(["-3"])
        self.assertEqual(self.client.post(path, json=payload).status_code, 409)
        reset = self.client.post(path, json=dict(partial, answer=None, reset=True)).json()
        self.assertEqual(reset["index"], 0)
        self.assertNotEqual(state["revision"], reset["revision"])
        self.assertEqual(self.client.post(path, json=payload).status_code, 409)

    def send(self, *values, kind="check", learner=0, index=0, version=0):
        return self.client.post("/api/action", json={
            "revision": self.initial["revision"], "learner": learner,
            "index": index, "version": version, "kind": kind, "values": values,
        })

    def assign(self, **config):
        self.initial = self.client.post("/api/assign", json=config).json()

    def test_targeted_questions(self):
        # Three mistakes on 2x² + 9x − 18 = 0 get three questions, not one message.
        for entry, question, note in [("6; -3/2", "What is −b?", "Reversed signs"),
                                      ("-12; 3", "What is 2a here?", "dividing by 2"),
                                      ("-6; 1", "Which one gives 0?", "One value is a root")]:
            data = self.send(entry).json()
            self.assertEqual(data["status"], "wrong")
            self.assertIn(question, data["message"])
            self.assertIsNone(data["task"]["hint"])
            self.assertEqual(data["entries"][-1]["value"], entry)
            self.assertIn(note, data["entries"][-1]["note"])
            self.assertIn("2x² + 9x - 18", data["entries"][-1]["prompt"])
        self.assertEqual(data["rows"][0]["hints"], 1)
        # An unexplained answer asks for substitution. The second one opens the topic hint.
        first = self.send("1; 2", learner=1).json()
        self.assertIn("Substitute each value", first["message"])
        self.assertIsNone(first["task"]["hint"])
        self.assertTrue(self.send("1; 2", learner=1).json()["task"]["hint"])

    def test_discriminant_question(self):
        # (81 − 4) · 2 · (−18) subtracts before multiplying.
        data = self.send("-2772", kind="discriminant").json()
        self.assertIn("which operation", data["message"])
        self.assertEqual(data["entries"][0]["value"], "Discriminant: -2772")
        self.assertIn("instead of 225", data["entries"][0]["note"])
        self.assertIn("Recheck", self.send("7", kind="discriminant").json()["message"])

    def test_every_answer_is_kept(self):
        for i in range(15):
            self.send(f"{i + 20}; 90")
        self.send("x=3")
        entries = self.client.get("/api/lesson").json()["entries"]
        self.assertEqual([e["value"] for e in entries], [f"{i + 20}; 90" for i in range(15)])
        self.assertEqual(self.client.get("/api/lesson?learner=1").json()["entries"], [])
        self.client.post("/api/assign", json={})
        with closing(sqlite3.connect(self.db)) as db:
            old = db.execute("SELECT progress FROM lessons ORDER BY id LIMIT 1").fetchone()
        self.assertEqual(old, (None,))

    def test_repeated_slip_sets_next_step(self):
        self.assign(topic="quadratic", count=3, seed=4)
        self.assertEqual(self.send("6; -3/2").json()["rows"][0]["advice"], "In progress")
        self.send("-6; 3/2")
        data = self.send("7; 7/3", index=1).json()  # 3x² + 28x + 49 = 0
        self.assertEqual(data["rows"][0]["advice"], "Check the sign of −b")
        self.send("-7; -7/3", index=1)
        data = self.send("7; 8", index=2).json()
        self.assertEqual(data["rows"][0]["advice"], "Check the sign of −b")

    def test_worked_solution_then_similar_question(self):
        for _ in range(2):
            self.assertFalse(self.send("1; 2").json()["task"]["solution"])
        self.assertEqual(self.send(kind="solution").status_code, 409)
        third = self.send("1; 2").json()
        self.assertTrue(third["task"]["solution"])
        self.assertIn("worked solution", third["message"])
        shown = self.send(kind="solution").json()
        self.assertIsNone(shown["task"])
        self.assertTrue(shown["worked"]["similar"])
        self.assertIn("225", " ".join(shown["worked"]["steps"]))
        self.assertEqual(self.send("-6; 3/2").status_code, 409)
        with TestClient(app) as other:  # the solution stays open after a restart
            self.assertEqual(other.get("/api/lesson").json()["worked"], shown["worked"])
        fresh = self.send(kind="next").json()
        self.assertNotEqual(fresh["task"]["prompt"], self.initial["task"]["prompt"])
        self.assertIn("²", fresh["task"]["prompt"])
        self.assertFalse(fresh["task"]["solution"])
        self.assertEqual(self.send("-6; 3/2").status_code, 409)  # stale question
        roots = exercise("algebra", 3, 4, 0, 1).expected
        data = self.send("; ".join(map(str, roots)), version=1).json()
        row = data["rows"][0]
        self.assertEqual((row["question"], row["solved"], row["first"], row["worked"]), (1, 1, 0, 1))
        self.assertEqual(row["advice"], "Targeted support")
        self.assertIn("system", data["task"]["prompt"])

    def test_learner_can_always_finish(self):
        self.assign(topic="quadratic", count=1, seed=4)
        for version in (0, 1):
            for _ in range(3):
                self.send("1; 2", version=version)
            self.assertEqual(self.send(kind="solution", version=version).json()["worked"]["similar"],
                             version == 0)
            data = self.send(kind="next", version=version).json()
        self.assertIsNone(data["task"])
        row = data["rows"][0]
        self.assertEqual((row["question"], row["solved"], row["attempts"], row["worked"]), (1, 0, 6, 1))
        self.assertEqual(row["advice"], "Targeted support")

    def test_similar_question_keeps_the_kind(self):
        for topic, seed in [("quadratic", 14), ("mul-div", 1), ("add-sub", 2), ("sequence", 3)]:
            with self.subTest(topic=topic):
                first, second = (exercise(topic, 1, seed, 0, version) for version in (0, 1))
                self.assertEqual(first.kind, second.kind)
                self.assertNotEqual(first.prompt, second.prompt)
        self.assertEqual(len(exercise("quadratic", 1, 14, 0, 1).expected), 1)

    def test_progress_saved_by_an_older_version(self):
        old = [dict(solved=1, first=0, attempts=3, hints=[0, 1], retries=1, steps=1,
                    results={"0": dict(value="7", passed=True, message="Determinant verified.")},
                    log=["1 · That root works. Is there another distinct root?", "1 · Correct"])]
        old += [dict(solved=0, first=0, attempts=0, hints=[], retries=0, steps=0, results={}, log=[])]*2
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("UPDATE lessons SET progress=? WHERE progress IS NOT NULL", (json.dumps(old),))
        state = self.client.get("/api/lesson").json()
        self.assertIn("system", state["task"]["prompt"])
        self.assertTrue(state["task"]["hint"])
        self.assertTrue(state["task"]["checks"][0]["result"]["passed"])
        self.assertEqual([e["note"] for e in state["entries"]],
                         ["That root works. Is there another distinct root?", "Correct"])
        row = self.send("7", "-4", index=1).json()["rows"][0]
        self.assertEqual((row["question"], row["solved"], row["attempts"]), (2, 2, 4))

    def test_reopen(self):
        self.send("225", kind="discriminant")
        self.send(kind="hint")
        self.send("-6")
        self.send("-6;3/2", learner=1)
        with TestClient(app) as other:
            state = other.get("/api/lesson").json()
        self.assertEqual(state["revision"], self.initial["revision"])
        self.assertTrue(state["task"]["checks"][0]["result"]["passed"])
        self.assertTrue(state["task"]["hint"])
        self.assertEqual([r["solved"] for r in state["rows"]], [0, 1, 0])
        row = self.send("-6;3/2").json()["rows"][0]
        self.assertEqual((row["attempts"], row["first"]), (2, 0))

    def test_same_seed_history_and_limit(self):
        self.send("-6;3/2")
        state = self.client.post("/api/assign", json={}).json()
        self.assertEqual(state["rows"][0]["solved"], 0)
        self.assertEqual(state["history"][0]["solved"], 1)
        self.assertNotIn("log", state["history"][0])
        self.assertEqual(self.send("-6").status_code, 409)
        for i in range(7):
            state = self.client.post("/api/assign", json={"seed": i}).json()
        self.assertEqual([h["config"]["seed"] for h in state["history"]], [5, 4, 3, 2, 1])

    def test_storage_failure(self):
        with patch("classroom.DATABASE", self.db.parent):
            self.assertEqual(self.send("-6;3/2").status_code, 503)
        self.assertEqual(self.client.get("/api/lesson").json()["rows"][0]["solved"], 0)

    def test_progress_csv(self):
        self.send("-6")
        self.send("-6;3/2")
        self.send(kind="hint", learner=1)
        self.send(kind="hint", learner=1)
        self.send("-6;3/2", learner=2)
        response = self.client.get("/api/progress.csv")
        self.assertTrue(response.headers["content-type"].startswith("text/csv"))
        self.assertIn(self.initial["revision"], response.headers["content-disposition"])
        rows = list(csv.reader(StringIO(response.text)))
        self.assertEqual(rows[0], ["learner", "topic", "seed", "assignment_id", "questions",
                                   "solved", "independent", "attempts", "hints", "worked_solutions"])
        common = ["algebra", "4", self.initial["revision"], "3"]
        self.assertEqual(rows[1:], [
            ["A01", *common, "1", "0", "2", "0", "0"],
            ["A02", *common, "0", "0", "0", "1", "0"],
            ["A03", *common, "1", "1", "1", "0", "0"],
        ])
        new = self.client.post("/api/assign", json={}).json()
        self.assertNotEqual(new["revision"], self.initial["revision"])
        fresh = list(csv.DictReader(StringIO(self.client.get("/api/progress.csv").text)))
        self.assertEqual(len(fresh), 3)
        for row in fresh:
            self.assertEqual(row["assignment_id"], new["revision"])
            for key in ("solved", "independent", "attempts", "hints"):
                self.assertEqual(row[key], "0")

    def test_preview(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/web/ui.js").status_code, 200)
        self.assertNotIn("expected", self.initial["task"])
        self.assertNotIn("-6, 3/2", self.client.get("/sheet/student").text)
        self.assertIn("-6, 3/2", self.client.get("/sheet/teacher").text)

    def test_invalid_notation(self):
        for text in ["2;3;4", "5/0", "", "x=3", "1"*49]:
            self.assertEqual(self.send(text).status_code, 422)
        self.assertIn("exact value", self.send("1.33; -6").json()["detail"])
        self.assertEqual(self.client.get("/api/lesson").json()["rows"][0]["attempts"], 0)

    def test_complete(self):
        self.assertEqual(self.send("1,5; −6").json()["message"], "Correct")
        self.assertEqual(self.send("-6;1.5").status_code, 409)
        self.send("7", "-4", index=1)
        state = self.send("36", "252", index=2).json()
        self.assertIsNone(state["task"])
        self.assertEqual(state["rows"][0]["first"], 3)
        self.assertEqual(state["rows"][0]["advice"], "Independent")
        self.assertEqual(state["rows"][1]["solved"], 0)

    def test_help_and_progress(self):
        self.assertIn("another", self.send("-6").json()["message"])
        data = self.send("4").json()
        self.assertTrue(data["task"]["hint"])
        self.assertEqual(data["rows"][0]["advice"], "Targeted support")
        self.assertEqual(self.send("-6;3/2").json()["rows"][0]["first"], 0)
        self.assertEqual(self.send(kind="hint", learner=1).json()["rows"][1]["attempts"], 0)
        self.assertEqual(self.send("1.5;-6", learner=1).json()["rows"][1]["first"], 0)

    def test_duplicate_roots_before_partial_feedback(self):
        for seed, duplicate, complete in [(4, "-6;-6", "-6;3/2"), (20, "1/2;0.5", "0.5;-6")]:
            with self.subTest(seed=seed):
                self.initial = self.client.post("/api/assign", json={
                    "topic": "quadratic", "count": 1, "seed": seed,
                }).json()
                data = self.send(duplicate).json()
                self.assertEqual(data["message"], "You entered the same value twice. Enter each distinct root once.")
                row = data["rows"][0]
                self.assertEqual((row["attempts"], row["solved"]), (1, 0))
                row = self.send(complete).json()["rows"][0]
                self.assertEqual((row["attempts"], row["solved"], row["first"]), (2, 1, 0))

    def test_zero_discriminant_needs_one_entry(self):
        # Seed 14 gives (x + 1)^2 = 0.
        self.initial = self.client.post("/api/assign", json={
            "topic": "quadratic", "count": 1, "seed": 14,
        }).json()
        data = self.send("-1").json()
        self.assertIsNone(data["task"])
        row = data["rows"][0]
        self.assertEqual((row["attempts"], row["solved"], row["first"]), (1, 1, 1))
        duplicate = self.send("-1;-1", learner=1).json()
        self.assertIn("same value twice", duplicate["message"])
        row = duplicate["rows"][1]
        self.assertEqual((row["attempts"], row["solved"]), (1, 0))

    def test_discriminant(self):
        self.assertIn("Recheck", self.send("1", kind="discriminant").json()["message"])
        self.assertIn("verified", self.send("225", kind="discriminant").json()["message"])
        self.assertEqual(self.send("1.5;-6").json()["rows"][0]["first"], 0)

    def test_assignment(self):
        self.assertEqual(self.client.post("/api/assign", json={"count": 13}).status_code, 422)
        self.client.post("/api/assign", json={"topic": "fractions"})
        self.assertEqual(self.send("-6;1.5").status_code, 409)
        self.assertEqual(self.client.get("/api/lesson?learner=3").status_code, 422)

    def test_fractions(self):
        items = build("fractions", 4, 42)
        self.assertIn("lowest", grade(items[0], ["6/78"]).message)
        for item, answer in zip(items, ["1/13", "2 1/6", "13/18", "2.7"]):
            self.assertEqual(grade(item, [answer]).status, "correct")


    def step(self, slot, value):
        return self.client.post("/api/action", json={
            "revision": self.initial["revision"], "learner": 0, "index": 0,
            "kind": "step", "slot": slot, "values": [value],
        })

    def test_checkpoint_feedback(self):
        self.assertTrue(all(x["result"] is None and "expected" not in x
                            for x in self.initial["task"]["checks"]))
        wrong = self.step(1, "-15").json()
        self.assertFalse(wrong["task"]["checks"][1]["result"]["passed"])
        for slot, value in enumerate(["225", "15", "4"]):
            response = self.step(slot, value).json()
            self.assertTrue(response["task"]["checks"][slot]["result"]["passed"])
        self.assertEqual(response["rows"][0]["attempts"], 0)
        other = self.client.get("/api/lesson?learner=1").json()
        self.assertTrue(all(x["result"] is None for x in other["task"]["checks"]))
        nxt = self.send("-6;3/2").json()
        self.assertEqual(nxt["rows"][0]["first"], 0)
        self.assertTrue(all(x["result"] is None for x in nxt["task"]["checks"]))

    def test_reject_invalid_step(self):
        self.assertEqual(self.step(1, "0/0").status_code, 422)
        self.assertEqual(self.step(3, "1").status_code, 422)
        self.assertEqual(self.step(None, "1").status_code, 422)
        self.assertEqual(self.send("-6;3/2").json()["rows"][0]["first"], 1)

    def test_numerical_checkpoints(self):
        items = build("algebra", 3, 4) + build("fractions", 4, 42)
        self.assertEqual([[x.expected for x in it.checks] for it in items],
                         [[225, 15, 4], [7, 49, -28], [8, 16],
                          [6], [2, 1], [18, 4, 9], [27, 10]])

    def test_division_and_negative_difference(self):
        from checkpoints import checkpoints
        from fractions import Fraction
        steps = checkpoints("mul-div", dict(f1=Fraction(4, 3), f2=Fraction(10, 7), op="/"))
        self.assertEqual([s.expected for s in steps], [28, 30])
        self.assertEqual(checkpoints("sequence", dict(n=9, d=-3))[1].expected, -24)
