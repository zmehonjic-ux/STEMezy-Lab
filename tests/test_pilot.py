import csv
import unittest
from concurrent.futures import ThreadPoolExecutor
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


class PilotTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(trial,"DATABASE",Path(tmp)/"trial.sqlite3"))
        self.enterContext(patch.object(trial,"addresses",return_value=["192.168.1.10"]))
        self.desk = self.enterContext(TestClient(trial.app,base_url="http://127.0.0.1:8000",client=("127.0.0.1",9000)))
        self.phone = self.enterContext(TestClient(trial.app,base_url="http://192.168.1.10:8000",client=("192.168.1.20",9001)))

    def start(self,n):
        return self.desk.post("/api/desk/trials",json=dict(research=True,lang="bs",seats=n)).json()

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
                self.assertEqual(r["message_en"]==SUBSTITUTE,r["arm"]=="A")
            else:
                self.assertEqual(r["feedback"],"none")
            self.assertGreaterEqual(int(r["elapsed_ms"]),0)
