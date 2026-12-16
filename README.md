# STEMezy Lab

**Can an AI tutor tell a wrong answer from a wrong explanation?**

How can a tutor find both roots and still teach the wrong rule? STEMezy Lab combines [exact symbolic verification](quadratics.py) with a [teacher-scored rubric](docs/rubric.md). The Python tools include eight synthetic calibration examples. The separate pilot below evaluates feedback on fictional student work.

## Pilot B · Evaluating feedback on quadratic equations

One mathematics teacher reviewed 60 anonymized responses to the same 20 tasks across three models. Each response received five scores from 0 to 2. The table shows criterion totals out of 40.

| Model | Correctness | Reasoning | Instructions | Teaching | Diagnosis | Total | Excellent |
|---|---:|---:|---:|---:|---:|---:|---:|
| Claude Opus 5.5 | 40 | 40 | 40 | 30 | 40 | 190/200 | 10/20 |
| Gemini Hydrogen | 40 | 39 | 40 | 27 | 40 | 186/200 | 7/20 |
| ChatGPT Astra 6.3 | 40 | 40 | 32 | 27 | 40 | 179/200 | 4/20 |

**Teaching accounted for 36 of the 45 points lost.** All 60 responses received full diagnostic credit. On seven tasks, every model lost a point for teaching.

### A classroom example

$\frac{x}{x-2}+\frac{1}{x+2}=\frac{8}{x^2-4}$

A student clears denominators and accepts both roots of $(x+5)(x-2)=0$. One tutor correctly excludes $x=2$ but gives the restriction without explaining its origin. A teacher can test the missing prerequisite with a question.

> Substitute 2 into the first denominator. What happens to the fraction? Which value makes the second denominator zero?

The original equation excludes $2$ and $-2$ because division by zero is undefined. Only $-5$ survives. The student's work shows an invalid root was accepted. It leaves open whether the student forgot to check or needs help understanding division by zero.

**Limits.** These are 20 paired tasks with one rater. Two equations appeared in calibration with different prompts. The instruction to distinguish observations from speculation left it unclear whether an explicit hypothesis was required. All eight instruction deductions affected Astra, so the order of the two lower totals depends on that interpretation. Scores are reported as recorded. Raw responses and private review notes are excluded.

## Exact verification over the reals and complex numbers

For $x^2-4x+13=0$, the discriminant is $-36$. The solution set over the reals is empty. Over the complex numbers it is $\{2-3i,2+3i\}$. The [checker](quadratics.py) compares complete sets, so a single valid root still fails the completeness check.

### A correct answer with invalid reasoning

For x² − 5x + 6 = 0, a candidate writes “The product of the roots is 6, so the roots are 2 and 3.”

The exact root set passes. The explanation fails because product alone also admits 1 and 6. Under [rubric v1.2](docs/rubric.md), the proposed scores are 2 for factual correctness, 0 for reasoning and 2 for instructions. Teaching and diagnosis do not apply. The result is **FAIL, 4/6**. Reviewers judge reasoning and pedagogy. Code validates the reference set and computes the outcome from their ratings.

## Reproduce locally

Use Python 3.12 in a virtual environment. From the project root run

```sh
python -m pip install -r requirements.txt
python lab.py
python -m unittest discover -s tests
```

The audit rejects inconsistent scores, incomplete reference sets, duplicate IDs and invalid fields. It does not evaluate prose or verify that a prompt matches its coefficients. [Calibration records](data/calibration.json) are visible examples. Seven are expected to fail and one is excellent. This distribution says nothing about model performance.

## Domain matters

```python
from quadratics import check
assert check([1, -4, 13], "real", []) == "correct"
assert check([1, -4, 13], "complex", []) == "incorrect"
assert check([1, -4, 13], "complex", ["2+3*i", "2-3*i"]) == "correct"
```

Root lists accept exact fractions, decimal points or commas, parentheses, explicit multiplication, rational divisors and sqrt of a rational. Use one string per root. Order and repeated entries do not matter. An explicit empty list means the empty set. A missing answer is unanswered. Nonreal entries in a real task are unsupported and need review. This is a restricted input format, not a general mathematical language. A fixed parameter can reduce a quadratic to a linear equation. Constant equations and general symbolic parameter ranges require separate review.

## Running a separate evaluation

Keep evaluation cases separate from worked examples. Use fictional data only. Populate private cases following the calibration structure and specify the domain, allowed methods and prerequisites in the prompt. Use N/A for inapplicable dimensions and null for pending ratings. The packet command keeps only the task, response, ID, domain, type, learner work and blank evaluation fields. Check free text manually for identifying details and accidental hints.

```sh
python review.py packet private/cases.json > private/blank.json
python review.py compare private/teacher.json private/reviewer.json
```

Use a UTF-8 shell. Give each reviewer a separate copy of the blank packet and the rubric. Enter integer scores, a boolean hard_constraint_violation and a rationale. Preserve both completed files before comparison. Each pair in the report gives exact matches and applicable cases. Resolve disagreements with the teacher after recording them. The private directory is excluded from Git.

## Scope and provenance

The teacher defined the project, diagnostic criterion and scoring thresholds. Codex and Claude contributed synthetic calibration material and review. Codex implemented the tools. No student records, commercial platform tasks or credentials are included. Classroom deployment, model calls, symbolic parameter classification and raw pilot records remain outside this release.
