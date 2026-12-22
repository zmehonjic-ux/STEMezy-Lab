"""Ten learners take a trial at the same time over the network address. Needs a running trial.py.

python tests/trial_class.py [port]
"""
import csv
import http.client
import json
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from io import StringIO

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
LEARNERS, EQUATIONS = 10, 8


def request(host, method, path, body=None):
    connection = http.client.HTTPConnection(host, PORT, timeout=30)
    connection.request(method, path, None if body is None else json.dumps(body), {"Content-Type": "application/json"})
    response = connection.getresponse()
    data = response.read()
    connection.close()
    return response.status, data


def call(host, method, path, body=None):
    status, data = request(host, method, path, body)
    assert status == 200, (path, status, data[:200])
    return json.loads(data)


def wait_for_start(minutes=8):
    """The first start on a new computer installs the packages."""
    for _ in range(minutes * 60):
        try:
            return call("127.0.0.1", "GET", "/api/desk")
        except OSError:
            time.sleep(1)
    raise SystemExit("The app did not start.")


def solve(equation):
    text = equation.replace("−", "-").replace(" ", "")
    a, b, c = re.fullmatch(r"(\d*)x²(?:([+-]\d*)x)?([+-]\d+)?=0", text).groups()
    a, b, c = (0 if n is None else int(n + "1") if n in ("", "+", "-") else int(n) for n in (a, b, c))
    root = round((b*b - 4*a*c) ** 0.5)
    return [f"{top}/{2*a}" for top in {-b - root, -b + root}]


def learn(host, code):
    """Solve every equation, with one to three mistakes on some of them. Return the number of entries."""
    rng = random.Random(code)
    state, entries = call(host, "POST", "/api/enter", dict(code=code)), 0
    while state["question"] < state["total"]:
        def act(kind, *values, state=state):
            return call(host, "POST", "/api/act", dict(code=code, serial=state["serial"], kind=kind, values=values))
        if state["worked"]:
            state = act("next")
            continue
        mistakes = rng.choice([0, 0, 1, 2, 3])
        for _ in range(mistakes):
            state = act("check", str(rng.randint(100, 900)), state=state)
            entries += 1
        if mistakes == 3:
            state = act("solution", state=state)
        else:
            state = act("check", *solve(state["equation"]), state=state)
            assert state["status"] == "correct", state
        entries += 1
        time.sleep(rng.random() / 5)
    return entries


def main():
    addresses = wait_for_start()["addresses"]
    host = addresses[0] if addresses else "127.0.0.1"
    desk = call("127.0.0.1", "POST", "/api/desk/trials", dict(seats=LEARNERS, questions=EQUATIONS, lang="bs"))
    if addresses:
        assert request(host, "GET", "/api/desk")[0] == 401, "A phone can open the teacher's page"
    start = time.time()
    with ThreadPoolExecutor(LEARNERS) as phones:
        entries = sum(phones.map(lambda seat: learn(host, seat["code"]), desk["seats"]))
    desk = call("127.0.0.1", "GET", "/api/desk")
    assert all(seat["question"] == EQUATIONS for seat in desk["seats"]), desk["seats"]
    status, data = request("127.0.0.1", "GET", f"/api/desk/trials/{desk['trial']['id']}/answers.csv")
    rows = list(csv.reader(StringIO(data.decode("utf-8-sig")), delimiter=";"))
    assert (status, len(rows) - 1) == (200, entries), (status, len(rows), entries)
    print(f"{LEARNERS} learners at {host}:{PORT}, {entries} entries in {time.time() - start:.0f} s, all in the export")


if __name__ == "__main__":
    main()
