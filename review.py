"""Prepare blinded rating packets and compare two frozen rating files."""
import argparse
import random
import hashlib
import json
from pathlib import Path
from lab import DIMENSIONS, NA, require, score

VISIBLE = ("id", "domain", "prompt", "learner_work", "candidate_type", "candidate_response")


def packet(rows, seed=20261215):
    result = []
    for row in rows:
        item = {k: row[k] for k in VISIBLE}
        item["scores"] = {k: NA if row["scores"][k] == NA else None for k in DIMENSIONS}
        item.update(hard_constraint_violation=None, rationale="")
        result.append(item)
    random.Random(seed).shuffle(result)
    return result


def compare(left, right):
    a, b = ({r["id"]: r for r in rows} for rows in (left, right))
    require(a and a.keys() == b.keys() and len(a) == len(left) == len(right),
            "Check missing or duplicate IDs")
    counts = {k: [0, 0] for k in (*DIMENSIONS, "hard_constraint_violation", "overall")}
    differences = {}
    labels = ("FAIL", "ACCEPTABLE", "EXCELLENT")
    matrix = {u: {v: 0 for v in labels} for u in labels}
    for key, x in a.items():
        y = b[key]
        require(all(x[k] == y[k] for k in VISIBLE), "Task mismatch " + key)
        outcomes = []
        for row in (x, y):
            try:
                require(isinstance(row.get("rationale"), str) and row["rationale"].strip(),
                        "missing rationale")
                outcomes.append(score(row["scores"], row["hard_constraint_violation"])["overall"])
            except (ValueError, KeyError, TypeError) as exc:
                raise ValueError(f"{key}: {exc}") from exc
        matrix[outcomes[0]][outcomes[1]] += 1
        for dim, count in counts.items():
            if dim == "overall":
                u, v = outcomes
            elif dim == "hard_constraint_violation":
                u, v = x[dim], y[dim]
            else:
                u, v = x["scores"][dim], y["scores"][dim]
            if u != v:
                differences.setdefault(key, {})[dim] = [u, v]
            if NA not in (u, v):
                count[1] += 1
                count[0] += int(u == v)
    n = len(a)
    expected = sum(sum(matrix[k].values()) * sum(matrix[r][k] for r in labels)
                   for k in labels)
    kappa = ((counts["overall"][0] * n - expected) / (n*n - expected)
             if n*n != expected else None)
    return {"matches_and_denominators": counts, "disagreements": differences,
            "overall_matrix": matrix, "cohen_kappa": kappa}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    prepare = commands.add_parser("packet")
    prepare.add_argument("source", type=Path)
    prepare.add_argument("--seed", type=int, default=20261215)
    commands.add_parser("compare").add_argument("files", type=Path, nargs=2)
    args = parser.parse_args()

    def load(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))

    if args.mode == "packet":
        output = packet(load(args.source), args.seed)
    else:
        raw = [f.read_bytes() for f in args.files]
        output = compare(*(json.loads(data.decode("utf-8-sig")) for data in raw))
        output["sha256"] = [hashlib.sha256(data).hexdigest() for data in raw]
    print(json.dumps(output, indent=2))
