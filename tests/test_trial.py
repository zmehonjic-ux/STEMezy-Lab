"""The class trial: codes, access, feedback, storage and the export."""
import csv
import json
import re
import sqlite3
import unittest
from collections import defaultdict
from contextlib import closing
from fractions import Fraction
from importlib.util import find_spec
from io import StringIO
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

WEB = all(find_spec(name) for name in ("fastapi", "httpx", "segno"))
if WEB:
    import trial
    from fastapi.testclient import TestClient
    from questions import KINDS, quadratic

PHONE = "192.168.137.20"


def roots(equation):
    """Solve the printed equation, independently of the app."""
    text = equation.replace("−", "-").replace(" ", "")
    a, b, c = re.fullmatch(r"(\d*)x²(?:([+-]\d*)x(?!²))?([+-]\d+)?=0", text).groups()
    one = {"": 1, "+": 1, "-": -1, None: 0}
    a, b, c = (one[n] if n in one else int(n) for n in (a, b, c))
    limit = range(-400, 401)
    found = {Fraction(n, d) for d in (1, 2, 3) for n in limit if a*n*n + b*n*d + c*d*d == 0}
    return sorted(found)


@unittest.skipUnless(WEB, "Install requirements-web.txt")
class TrialTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "trial.sqlite3"
        self.enterContext(patch("trial.DATABASE", self.db))
        self.enterContext(patch("trial.MISSES", defaultdict(list)))
        self.desk = self.device("127.0.0.1")
        self.phone = self.device(PHONE)

    def device(self, address):
        client = TestClient(trial.app, base_url="http://192.168.137.1:8000", client=(address, 50000))
        self.addCleanup(client.close)
        return client

    def start(self, **plan):
        response = self.desk.post("/api/desk/trials", json=plan)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def enter(self, code):
        return self.phone.post("/api/enter", json=dict(code=code))

    def act(self, state, kind="check", *values, slot=None, expect=200):
        body = dict(code=state["code"], serial=state["serial"], kind=kind, values=values, slot=slot)
        response = self.phone.post("/api/act", json=body)
        self.assertEqual(response.status_code, expect, response.text)
        return response.json()

    def solve(self, state):
        return self.act(state, "check", *map(str, roots(state["equation"])))

    def first(self, **plan):
        """Open a trial and enter with the first code."""
        return self.enter(self.start(**plan)["seats"][0]["code"]).json()

    # Codes and access

    def test_codes(self):
        codes = [seat["code"] for seat in self.start(seats=30)["seats"]]
        self.assertEqual(len(codes), 30)
        for code in codes:
            self.assertRegex(code, r"^[1-9]\d{3}$")
        for one, other in combinations(codes, 2):
            self.assertGreater(sum(a != b for a, b in zip(one, other)), 1, "One wrong digit must not open other work")

    def test_a_phone_cannot_open_the_desk(self):
        number = self.start()["trial"]["id"]
        for method, path in [("GET", "/api/desk"), ("POST", "/api/desk/trials"), ("DELETE", f"/api/desk/trials/{number}"),
                             ("POST", f"/api/desk/trials/{number}/close"), ("GET", f"/api/desk/trials/{number}/answers.csv"),
                             ("GET", f"/api/desk/trials/{number}/answers/1234"), ("GET", "/teacher/qr.svg?host=10.0.0.1")]:
            with self.subTest(path=path):
                response = self.phone.request(method, path, json={} if method == "POST" else None)
                self.assertEqual(response.status_code, 401)
        for path in ("/docs", "/openapi.json", "/sheet/teacher"):
            self.assertEqual(self.phone.get(path).status_code, 404)

    def test_pin_opens_the_desk_on_another_device(self):
        self.start()
        self.assertEqual(self.phone.post("/api/pin", json=dict(pin="wrong")).status_code, 401)
        self.assertEqual(self.phone.get("/api/desk").status_code, 401)
        self.assertEqual(self.phone.post("/api/pin", json=dict(pin=trial.PIN)).status_code, 200)
        self.assertEqual(self.phone.get("/api/desk").status_code, 200)
        self.assertEqual(self.device("192.168.137.21").get("/api/desk").status_code, 401)

    def test_guessing_is_slowed_down(self):
        code = self.start()["seats"][0]["code"]
        for _ in range(8):
            self.assertEqual(self.phone.post("/api/pin", json=dict(pin="0")).status_code, 401)
        self.assertEqual(self.phone.post("/api/pin", json=dict(pin=trial.PIN)).status_code, 429)
        other = self.device("192.168.137.21")
        self.assertEqual(other.post("/api/enter", json=dict(code=code)).status_code, 200)

    def test_only_addresses_are_served(self):
        for host, status in [("192.168.137.1:8000", 200), ("localhost:8000", 200), ("evil.example", 400)]:
            self.assertEqual(self.phone.get("/api/welcome", headers=dict(host=host)).status_code, status)

    def test_a_learner_sees_only_their_own_work(self):
        seats = self.start()["seats"]
        state = self.enter(seats[0]["code"]).json()
        self.assertFalse(any(seat["code"] in json.dumps(state) for seat in seats[1:]))
        self.assertNotIn("solution\": \"x", json.dumps(state))
        self.assertEqual(self.enter("0000").status_code, 404)

    # Questions

    def test_same_kinds_with_other_numbers(self):
        seats = self.start(seats=30, questions=8)["seats"]
        with closing(sqlite3.connect(self.db)) as db:
            order = [code for code, in db.execute("SELECT code FROM seats ORDER BY rowid")]
        self.assertEqual(sorted(order), [seat["code"] for seat in seats])
        shapes, texts = set(), []
        for code in order:
            state, mine = self.enter(code).json(), []
            while state["question"] < state["total"]:
                mine.append(state["equation"])
                state = self.solve(state)
                self.assertEqual(state["status"], "correct", mine[-1])
            self.assertEqual(len(set(mine)), 8)
            shapes.add(tuple(re.sub(r"(?<![\dx])\d+(?=x)|(?<=[−+] )\d+", "n", text).replace("+", "±").replace("−", "±")
                             .replace("nx", "x") for text in mine))
            texts.append(mine)
        self.assertEqual(len(shapes), 1)
        for one, other in zip(texts, texts[1:]):
            self.assertFalse(set(one) & set(other), "Neighbours must not share an equation")

    def test_every_equation_and_worked_solution(self):
        for kind in KINDS:
            for coefficients in kind:
                item = quadratic(*coefficients)
                with self.subTest(item.prompt):
                    self.assertEqual(sorted(item.expected), roots(item.prompt))
                    last = " ".join(item.steps[-2:])
                    for root in item.expected:
                        self.assertIn(str(root).replace("-", "−"), last)

    # Feedback

    def test_question_about_the_mistake(self):
        state = self.first()
        state = self.act(state, "check", str(roots(state["equation"])[0]))
        self.assertEqual((state["status"], state["task"]["feedback"]),
                         ("missing", "That root works. Is there another distinct root?"))
        state = self.solve(state)
        state = self.act(state, "check", *(str(-root) for root in roots(state["equation"])))
        self.assertEqual(state["task"]["feedback"], "Set each factor equal to 0. What does each one give?")
        self.assertEqual(state["task"]["steps"], [])
        state = self.solve(state)
        state = self.act(state, "check", *(str(-root) for root in roots(state["equation"])))
        self.assertEqual(state["task"]["feedback"], "What is b in this equation? What is −b?")
        self.assertEqual(len(state["task"]["steps"]), 3)

    def test_same_value_in_both_boxes(self):
        state = self.first(questions=6)
        root = str(roots(state["equation"])[0])
        self.assertEqual(self.act(state, "check", root, root)["status"], "missing")
        state = self.enter(state["code"]).json()
        for _ in range(5):
            state = self.solve(state)
        root, = roots(state["equation"])
        self.assertEqual(self.act(state, "check", str(root), str(root))["status"], "correct")

    def test_notation(self):
        state = self.first()
        self.assertIn("not counted", self.act(state, "check", "3a", expect=422)["detail"])
        self.act(state, "check", "", " ", expect=422)
        self.assertIn("exact value", self.act(state, "check", "0,33", expect=422)["detail"])
        self.assertEqual(self.enter(state["code"]).json()["serial"], 0)
        self.assertEqual(self.act(state, "check", "0,5", "−3/4")["status"], "wrong")

    def test_worked_solution_and_similar_equation(self):
        state = self.first()
        self.act(state, "solution", expect=409)
        for _ in range(3):
            state = self.act(state, "check", "77")
        self.assertTrue(state["task"]["solution"])
        equation, state = state["equation"], self.act(state, "solution")
        self.assertTrue(state["worked"]["similar"])
        self.act(state, "check", "1", expect=409)
        state = self.act(state, "next")
        self.assertEqual(state["question"], 0)
        self.assertNotEqual(state["equation"], equation)
        self.assertEqual(self.solve(state)["question"], 1)

    def test_reload_keeps_the_question_and_a_repeated_request_counts_once(self):
        state = self.first()
        after = self.act(state, "check", "77")
        self.act(state, "check", "77", expect=409)
        again = self.enter(state["code"]).json()
        self.assertEqual(again["task"]["feedback"], after["task"]["feedback"])
        self.assertEqual(self.desk.get("/api/desk").json()["seats"][0]["attempts"], 1)

    # Desk

    def test_new_trial_keeps_every_answer(self):
        state = self.first()
        state = self.solve(self.act(state, "check", "77"))
        old = self.desk.get("/api/desk").json()["trial"]["id"]
        new = self.start(seats=2, lang="sr")
        self.assertEqual((new["trial"]["lang"], len(new["seats"]), len(new["trials"])), ("sr", 2, 2))
        self.act(state, "hint", expect=403)
        self.assertFalse(self.enter(state["code"]).json()["open"])
        rows = self.desk.get(f"/api/desk/trials/{old}/answers/{state['code']}").json()
        self.assertEqual([row["status"] for row in rows], ["wrong", "correct"])
        self.desk.post(f"/api/desk/trials/{old}/open", json={})
        self.assertEqual(self.act(state, "hint")["status"], "hint")
        self.assertEqual([row["open"] for row in self.desk.get("/api/desk").json()["trials"]], [0, 1])

    def test_export(self):
        state = self.first()
        state = self.act(state, "check", "3/4")
        state = self.act(state, "hint")
        self.solve(state)
        response = self.desk.get("/api/desk/trials/1/answers.csv")
        self.assertTrue(response.content.startswith(b"\xef\xbb\xbf"))
        rows = list(csv.DictReader(StringIO(response.content.decode("utf-8-sig")), delimiter=";"))
        self.assertEqual([(row["kind"], row["result"]) for row in rows],
                         [("answer", "wrong"), ("hint", ""), ("answer", "correct")])
        self.assertEqual(rows[0]["entry"], "x = 3/4")
        self.assertEqual(rows[0]["asked"], "Substitute each value into the equation. Does it give 0?")
        self.assertRegex(rows[0]["time"], r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$")
        self.assertEqual({row["code"] for row in rows}, {state["code"]})

    def test_delete_removes_the_answers(self):
        state = self.first()
        self.act(state, "check", "77")
        self.assertEqual(self.desk.delete("/api/desk/trials/1").json()["trials"], [])
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM seats").fetchone(), (0,))
        self.assertEqual(self.enter(state["code"]).status_code, 404)

    def test_what_followed_a_mistake(self):
        def log(*entries):
            return [dict(kind=kind, status=status, targeted=targeted) for kind, status, targeted in entries]
        wrong, asked, missing = ("answer", "wrong", False), ("answer", "wrong", True), ("answer", "missing", False)
        correct, hint, step = ("answer", "correct", False), ("hint", "", False), ("step", "right", False)
        for entries, expected in [
                ([asked, correct], [("question", "fixed")]),
                ([missing, correct], [("question", "fixed")]),
                ([wrong, correct], [("general", "fixed")]),
                ([asked, hint, correct], [("question", "helped")]),
                ([asked, step, correct], [("question", "helped")]),
                ([asked, wrong, correct], [("question", "again"), ("general", "fixed")]),
                ([wrong, wrong, asked, ("solution", "", False), correct],
                 [("general", "again"), ("general", "again"), ("question", "solution")]),
                ([correct, asked], []),
                ([asked, hint], [])]:
            with self.subTest(entries=entries):
                self.assertEqual(list(trial.after_mistakes(log(*entries))), expected)

    def test_slips(self):
        code = self.start()["seats"][0]["code"]
        picture = self.desk.get(f"/teacher/qr.svg?host=192.168.137.1&code={code}")
        self.assertEqual(picture.headers["content-type"], "image/svg+xml")
        self.assertEqual(trial.link("192.168.137.1", 8000, code), f"http://192.168.137.1:8000/#{code}")
        self.assertEqual(self.desk.get("/teacher/qr.svg?host=evil.example").status_code, 422)

    def test_port_stays_the_same(self):
        server, port = trial.listen()
        server.close()
        again, same = trial.listen()
        self.addCleanup(again.close)
        self.assertEqual(port, same)


if __name__ == "__main__":
    unittest.main()
