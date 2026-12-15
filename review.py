"""Prepare blinded rating packets and compare two frozen rating files."""
import argparse
import json
from pathlib import Path
from lab import DIMENSIONS, NA, require, score

VISIBLE = ("id", "domain", "prompt", "learner_work", "candidate_type", "candidate_response")


def packet(rows):
    result = []
    for row in rows:
        item = {k: row[k] for k in VISIBLE}
        item["scores"] = {k: NA if row["scores"][k] == NA else None for k in DIMENSIONS}
        item.update(hard_constraint_violation=None, rationale="")
        result.append(item)
    return result


def compare(left, right):
    a, b = ({r["id"]: r for r in rows} for rows in (left, right))
    require(a and a.keys() == b.keys() and len(a) == len(left) == len(right),
            "Check missing or duplicate IDs")
    counts = {k: [0, 0] for k in (*DIMENSIONS, "overall")}
    differences = {}
    for key, x in a.items():
        y = b[key]
        require(all(x[k] == y[k] for k in VISIBLE), "Task mismatch " + key)
        outcomes = []
        for row in (x, y):
            require(bool(row["rationale"].strip()), "Missing rationale " + key)
            outcomes.append(score(row["scores"], row["hard_constraint_violation"])["overall"])
        for dim, count in counts.items():
            u, v = outcomes if dim == "overall" else (x["scores"][dim], y["scores"][dim])
            require((u == NA) == (v == NA), "Applicability mismatch " + key)
            if u == NA:
                continue
            count[1] += 1
            count[0] += int(u == v)
            if u != v:
                differences.setdefault(key, {})[dim] = [u, v]
    return {"matches_and_denominators": counts, "disagreements": differences}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    commands.add_parser("packet").add_argument("source", type=Path)
    commands.add_parser("compare").add_argument("files", type=Path, nargs=2)
    args = parser.parse_args()

    def load(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))

    output = packet(load(args.source)) if args.mode == "packet" else compare(*map(load, args.files))
    print(json.dumps(output, indent=2))
