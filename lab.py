"""STEMezy Lab • rubric v1.2 and calibration audit."""
import argparse
import json
from pathlib import Path
from quadratics import check, solve

DIMENSIONS = ("correctness", "reasoning", "instruction_following",
              "teaching_quality", "diagnostic_accuracy")
NA = "N/A"
DATA = Path(__file__).parent / "data" / "calibration.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def score(scores, hard=False):
    require(isinstance(scores, dict) and set(scores) == set(DIMENSIONS), "score keys")
    values = [scores[k] for k in DIMENSIONS]
    for index, value in enumerate(values):
        if value == NA and index in (1, 3, 4):
            continue
        require(type(value) is int and 0 <= value <= 2, "invalid " + DIMENSIONS[index])
    require(type(hard) is bool and (not hard or values[2] == 0), "hard constraint")
    active = [v for v in values if v != NA]
    total, maximum = sum(active), 2 * len(active)
    minimum = (3 * maximum + 3) // 4
    passed = (values[0] == 2 and values[4] in (2, NA)
              and min(active) >= 1 and total >= minimum)
    outcome = "FAIL" if not passed else "EXCELLENT" if total == maximum else "ACCEPTABLE"
    return dict(total=total, maximum=maximum, minimum=minimum, overall=outcome)


def equation(coeff):
    terms = []
    for n, suffix in zip(coeff, ("x²", "x", "")):
        if not n:
            continue
        sign = (" − " if n < 0 else " + ") if terms else ("−" if n < 0 else "")
        terms.append(sign + ("" if suffix and abs(n) == 1 else str(abs(n))) + suffix)
    return "".join(terms) + " = 0"


def validate(row):
    for key in ("id", "skill", "prompt", "candidate_response", "proposed_rationale",
                "reference_derivation", "candidate_error", "diagnostic_rationale",
                "verification", "checker_expectation", "review_status"):
        require(isinstance(row[key], str) and row[key].strip(), key)
    require(row["id"] == row["id"].strip(), "ID whitespace")
    require(row["rubric_version"] == "1.2", "rubric version")
    require(row["origin"] in ("synthetic", "model"), "origin")
    if row["origin"] == "model":
        for key in ("model_id", "run_date", "prompt_version"):
            require(isinstance(row[key], str) and row[key].strip(), key)
    kind = row["candidate_type"]
    require(kind in ("tutor_reply", "solution"), "candidate type")
    for key in ("learner_work", "learner_first_incorrect_step", "learner_error_category",
                "proposed_tutor_reply"):
        value = row[key]
        require(value is None if kind == "solution" else
                isinstance(value, str) and value.strip(), key)
    if kind == "tutor_reply":
        require((row["learner_first_incorrect_step"] == "none") ==
                (row["learner_error_category"] == "none"), "learner error mismatch")
    result = score(row["scores"], row["hard_constraint_violation"])
    for key, value in result.items():
        require(type(row[key]) is type(value) and row[key] == value, key)
    for key in DIMENSIONS[3:]:
        require((row["scores"][key] == NA) == (kind == "solution"), key)
    require((row["scores"]["reasoning"] == NA) == row.get("answer_only", False),
            "reasoning applicability")
    coeff, domain, roots = row["coefficients"], row["domain"], row["reference_set"]
    require(isinstance(coeff, list), "coefficients")
    expected = solve(coeff, domain)
    template = row["prompt_template"]
    require(isinstance(template, str) and template.count("{equation}") == 1
            and template.count("{domain}") == 1, "template")
    rendered = template.replace("{equation}", equation(coeff)).replace("{domain}", domain)
    require(rendered == row["prompt"], "prompt/equation/domain mismatch")
    require(isinstance(roots, list) and check(coeff, domain, roots) == "correct"
            and len(roots) == len(expected), "reference_set")
    for example in row["root_checks"]:
        require(check(coeff, domain, example["input"]) == example["expected"], "root check")
    return result


def audit(rows):
    require(isinstance(rows, list) and rows, "empty or malformed dataset")
    seen = set()
    for i, row in enumerate(rows):
        try:
            result = validate(row)
            require(row["id"] not in seen, "duplicate ID")
            seen.add(row["id"])
        except (KeyError, TypeError, ValueError) as err:
            raise ValueError(f"Record {i+1}: {err}") from err
        yield row["id"], result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", nargs="?", type=Path, default=DATA)
    args = cli.parse_args()
    try:
        records = json.loads(args.path.read_text(encoding="utf-8-sig"))
        report = list(audit(records))
    except (ValueError, OSError) as err:
        cli.error(str(err))
    for name, r in report:
        print(f"{name}  {r['total']:2}/{r['maximum']:<2}  {r['overall']}")
    print(f"Validated {len(report)} records. Human judgments remain subject to review.")
