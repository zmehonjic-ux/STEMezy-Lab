"""End-to-end HTTP checks for the optional classroom."""
import unittest
from importlib.util import find_spec

WEB = all(find_spec(name) for name in ("fastapi", "httpx", "math_gen", "fraction_gen"))
if WEB:
    from fastapi.testclient import TestClient
    from classroom import app, grade
    from practice import build


@unittest.skipUnless(WEB, "Install requirements-web.txt")
class ClassroomTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.initial = self.client.post("/api/assign", json={}).json()

    def send(self, *values, kind="check", learner=0, index=0):
        return self.client.post("/api/action", json={
            "revision": self.initial["revision"], "learner": learner,
            "index": index, "kind": kind, "values": values,
        })

    def test_preview(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/web/ui.js").status_code, 200)
        self.assertNotIn("expected", self.initial["task"])
        self.assertNotIn("-6, 3/2", self.client.get("/sheet/student").text)
        self.assertIn("-6, 3/2", self.client.get("/sheet/teacher").text)

    def test_invalid_notation(self):
        for text in ["2;3;4", "5/0", "", "x=3", "1"*49]:
            self.assertEqual(self.send(text).status_code, 422)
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
        self.assertIn("lowest", grade(items[0], ["6/78"]))
        for item, answer in zip(items, ["1/13", "2 1/6", "13/18", "2.7"]):
            self.assertEqual(grade(item, [answer]), "Correct")
