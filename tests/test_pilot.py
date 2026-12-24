import csv
import json
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from importlib.util import find_spec

if not (find_spec("fastapi") and find_spec("httpx") and (find_spec("segno") or find_spec("reportlab"))):
    raise unittest.SkipTest("Install requirements-web.txt to run Pilot C tests")

from fastapi.testclient import TestClient
import trial
from test_trial import roots
from error_patterns import SUBSTITUTE
from pilot import NOT_YET, RECHECK, VERSION


class PilotTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(trial,"DATABASE",Path(tmp)/"trial.sqlite3"))
        self.enterContext(patch.object(trial,"addresses",return_value=["192.168.1.10"]))
        self.desk = self.enterContext(TestClient(trial.app,base_url="http://127.0.0.1:8000",client=("127.0.0.1",9000)))
        self.phone = self.enterContext(TestClient(trial.app,base_url="http://192.168.1.10:8000",client=("192.168.1.20",9001)))

    def start(self,n):
        return self.desk.post("/api/desk/trials",json=dict(research=True,lang="bs",seats=n)).json()

    def rows(self,blind=False):
        text = self.desk.get("/api/desk/trials/1/pilot.csv",params=dict(blind=blind)).text
        return list(csv.DictReader(StringIO(text.lstrip("\ufeff")),delimiter=";"))

    def send(self,state,*values,kind="check",expect=200):
        r = self.phone.post("/api/act",json=dict(code=state["code"],serial=state["serial"],kind=kind,values=values))
        self.assertEqual(r.status_code,expect,r.text)
        return r.json()

    def one_in_each_group(self,question):
        """Two learners, both on this question. Everything before it is skipped."""
        self.start(2)
        states = {}
        for row in self.rows()[::10]:
            state = self.phone.post("/api/enter",json=dict(code=row["code"])).json()
            for _ in range(question-1):
                state = self.send(state,kind="skip")
            states[row["arm"]] = state
        self.assertEqual(sorted(states),["A","B"])
        return states

    def test_distribution_and_qr(self):
        for n in (7,8,7):
            d = self.start(n)
            path = "/api/desk/trials/%s/pilot.csv" % d["trial"]["id"]
            rows = list(csv.DictReader(StringIO(self.desk.get(path).text.lstrip("\ufeff")), delimiter=";"))
            self.assertEqual(len(rows),10*n)
            self.assertLessEqual(abs(sum(1 if r["arm"]=="A" else -1 for r in rows)),10)
            self.assertEqual(self.phone.get(path).status_code,401)
            picture = self.desk.get("/teacher/qr.svg?host=192.168.1.10&code="+d["seats"][0]["code"])
            self.assertIn("<svg",picture.text)
            self.assertEqual(picture.status_code,200)

    def learn(self,seat):
        code = seat["code"]
        def enter():
            r = self.phone.post("/api/enter",json=dict(code=code))
            self.assertEqual(r.status_code,200,r.text)
            return r.json()
        s = enter()
        self.assertNotIn("arm",s)
        payload = dict(code=code,serial=0,kind="hint")
        self.assertEqual(self.phone.post("/api/act",json=payload).status_code,409)
        def send(values):
            payload.update(serial=s["serial"],kind="check",values=values)
            r = self.phone.post("/api/act",json=payload)
            self.assertEqual(r.status_code,200,r.text)
            return r.json()
        for i in range(10):
            self.assertEqual(s["question"],i)
            self.assertFalse(s["task"]["steps"])
            sol = list(map(str,roots(s["equation"])))
            if i in (3,4):
                s = send(sol[:1])
                self.assertTrue(s["task"]["feedback"])
                self.assertEqual(self.phone.post("/api/act",json=payload).status_code,409)
                self.assertEqual(enter()["task"],s["task"])
            s = send(["999"] if i in (0,4,8) else sol)
            self.assertEqual(s["status"],"recorded")
        self.assertEqual((s["question"],s["solved"]),(10,7))
        self.assertEqual(self.phone.post("/api/survey",json=dict(code=code,ratings=[4,None,3,4,5],comment="=1+2")).status_code,200)
        self.assertTrue(enter()["surveyed"])

    def test_both_groups_learn_that_one_root_is_not_enough(self):
        for arm,state in self.one_in_each_group(4).items():
            self.assertFalse(state["task"]["last"])
            state = self.send(state,str(roots(state["equation"])[0]))
            task = state["task"]
            self.assertEqual((state["status"],task["lead"],task["last"]),("wrong",NOT_YET,True))
            self.assertEqual(task["feedback"],
                             SUBSTITUTE if arm=="A" else "That root works. Is there another distinct root?")
            state = self.send(state,*map(str,roots(state["equation"])))
            self.assertEqual((state["status"],state["question"],state["task"]["lead"]),("recorded",4,""))
        for row in self.rows():
            if row["attempt"]=="1" and row["question"]=="4":
                self.assertTrue(row["message_en"].startswith(NOT_YET+" "))

    def test_no_real_solutions(self):
        for arm,state in self.one_in_each_group(4).items():
            self.send(state,"∅","3",expect=422)
            state = self.send(state,"∅")
            self.assertEqual((state["status"],state["task"]["lead"]),("wrong",NOT_YET))
            if arm=="A":
                self.assertEqual(state["task"]["feedback"],RECHECK)
            else:
                self.assertIn("4ac",state["task"]["feedback"])  # c is negative here, so the slip is in −4ac
            self.send(state,"∅")
        for blind in (False,True):
            entries = [r["entry"] for r in self.rows(blind) if r["question"]=="4"]
            self.assertEqual(entries,["no real solutions"]*4)
        results = [(r["result"],r["feedback"]) for r in self.rows() if r["question"]=="4"]
        self.assertEqual(sorted(results),[("wrong","general"),("wrong","none"),("wrong","none"),("wrong","targeted")])

    def test_rounded_thirds_do_not_cost_an_attempt(self):
        for state in self.one_in_each_group(8).values():
            exact = roots(state["equation"])
            typed = [str(x) if x.denominator==1 else f"{float(x):.2f}".replace(".",",") for x in exact]
            # The reply is the same for a wrong third. It must not reveal which one is right.
            replies = [self.send(state,*values,expect=422)["detail"] for values in (typed,["7,33"],["−7,67"])]
            self.assertEqual(len(set(replies)),1)
            self.assertIn("exact value",replies[0])
            self.assertEqual(self.phone.post("/api/enter",json=dict(code=state["code"])).json()["serial"],state["serial"])
            self.assertEqual(self.send(state,*map(str,exact))["solved"],1)

    def test_only_final_answers_are_announced_as_last(self):
        state = self.one_in_each_group(1)["A"]
        for question in range(10):
            self.assertEqual(state["task"]["last"],question not in range(3,8))
            state = self.send(state,kind="skip")

    def test_version_and_entries_saved_before_it(self):
        states = self.one_in_each_group(4)
        self.send(states["A"],"999")
        with closing(sqlite3.connect(trial.DATABASE)) as db,db:
            code,saved = db.execute("SELECT code,progress FROM seats WHERE code=?",(states["B"]["code"],)).fetchone()
            progress = json.loads(saved)
            for entry in progress["log"]:
                del entry["app"],entry["lead"]
            db.execute("UPDATE seats SET progress=? WHERE code=?",(json.dumps(progress),code))
        for row in self.rows():
            recorded = row["result"]!="unanswered"
            self.assertEqual(row["app_version"],VERSION if recorded and row["arm"]=="A" else "")
        self.assertNotIn("app_version",self.rows(blind=True)[0])
        self.assertEqual(self.phone.post("/api/enter",json=dict(code=code)).json()["task"]["lead"],"")

    def test_survey_after_the_trial_is_closed(self):
        states = self.one_in_each_group(11)
        self.desk.post("/api/desk/trials/1/close",json={})
        copy = trial.DATABASE.with_name("PilotC-1.csv")
        survey = dict(code=states["A"]["code"],ratings=[5,4,3,2,1],comment="late")
        self.assertEqual(self.phone.post("/api/survey",json=survey).status_code,200)
        self.assertIn("Text: late",copy.read_text(encoding="utf-8"))
        with patch.object(trial,"backup",side_effect=PermissionError):  # the copy is open in Excel
            self.assertEqual(self.phone.post("/api/survey",json=dict(survey,code=states["B"]["code"])).status_code,200)
        self.assertEqual(self.desk.get("/api/desk?trial=1").json()["surveys"],2)

    def test_skip_and_backup(self):
        d = self.start(7)
        code = d["seats"][0]["code"]
        self.phone.post("/api/enter",json=dict(code=code))
        for i in range(10):
            r = self.phone.post("/api/act",json=dict(code=code,kind="skip",serial=i))
            self.assertEqual(r.json()["question"],i+1)
        path = "/api/desk/trials/%s/" % d["trial"]["id"]
        self.desk.post(path+"close",json={})
        copy = trial.DATABASE.with_name("PilotC-1.csv")
        self.assertEqual(copy.read_bytes(),self.desk.get(path+"pilot.csv").content)
        self.assertEqual(copy.read_text(encoding="utf-8").count("skipped"),10)
        self.desk.delete(path[:-1])
        self.assertFalse(copy.exists())

    def test_concurrent(self):
        d = self.start(30)
        with ThreadPoolExecutor(30) as pool:
            list(pool.map(self.learn,d["seats"]))
        path = "/api/desk/trials/%s/" % d["trial"]["id"]
        self.assertEqual(self.desk.post(path+"close",json={}).json()["surveys"],30)
        data = self.desk.get(path+"pilot.csv").text.lstrip("\ufeff")
        blind = self.desk.get(path+"pilot.csv?blind=true").text.lstrip("\ufeff")
        self.assertNotIn("arm",blind)
        self.assertNotIn("=1+2",blind)
        rows = list(csv.DictReader(StringIO(data),delimiter=";"))
        self.assertEqual(len(rows),360)
        self.assertEqual(sum(r["comment"]=="Text: =1+2" for r in rows),30)
        for r in rows:
            if r["question"] in ("4","5") and r["attempt"]=="1":
                self.assertEqual(r["message_en"]==f"{NOT_YET} {SUBSTITUTE}",r["arm"]=="A")
            else:
                self.assertEqual(r["feedback"],"none")
            self.assertEqual(r["app_version"],VERSION)
            self.assertGreaterEqual(int(r["elapsed_ms"]),0)
