# STEMezy Lab

**Can an AI tutor tell a wrong answer from a wrong explanation?**

This teacher-led evaluation project separates mathematical verification from the quality of tutoring. Version 0.1.1 (review branch) covers quadratic equations with integer coefficients. It contains eight synthetic calibration examples awaiting teacher review. There are no independent model results yet.

## One example

For x² − 5x + 6 = 0, a candidate writes “The product of the roots is 6, so the roots are 2 and 3.”

The exact root set passes. The explanation fails because product alone also admits 1 and 6. Under [rubric v1.2](docs/rubric.md), the proposed scores are 2 for factual correctness, 0 for reasoning and 2 for instructions. Teaching and diagnosis do not apply. The result is **FAIL, 4/6**. Reviewers judge reasoning and pedagogy. Code validates the reference set and computes the outcome from their ratings.

## Reproduce locally

Use Python 3.12 in a virtual environment. From the project root run

```sh
python -m pip install -r requirements.txt
python lab.py
python -m unittest discover -s tests
```

The audit rejects inconsistent scores, incomplete reference sets, duplicate IDs and invalid fields. It verifies the rendered prompt against its equation template, coefficients and explicit domain. Free prose, the template itself and the original handwriting still require human checks. [Calibration records](data/calibration.json) are visible examples. Seven are expected to fail and one is excellent. This distribution says nothing about model performance.

## Domain matters

```python
from quadratics import check
assert check([1, -4, 13], "real", []) == "correct"
assert check([1, -4, 13], "complex", []) == "incorrect"
assert check([1, -4, 13], "complex", ["2+3*i", "2-3*i"]) == "correct"
```

Root lists accept exact fractions, decimal points or standalone decimal-comma literals (use a point for three digits after the separator to avoid grouping ambiguity), parentheses, explicit multiplication, rational divisors and sqrt of a rational. Use one string per root. Order and repeated entries do not matter. An explicit empty list means the empty set. A missing answer is unanswered. Nonreal entries in a real task are unsupported and need review. This is a restricted input format, not a general mathematical language. A fixed parameter can reduce a quadratic to a linear equation. Constant equations and general symbolic parameter ranges require separate review.

## Independent evaluation

Keep the 20 unseen cases outside the eight worked examples. Use fictional data only. Populate private cases following the calibration structure and specify the domain, allowed methods and prerequisites in the prompt. Use N/A for inapplicable dimensions and null for pending ratings. The packet command keeps only the task, response, ID, domain, type, learner work and blank evaluation fields. Check free text manually for identifying details and accidental hints.

```sh
python review.py packet private/cases.json > private/blank.json
python review.py compare private/teacher.json private/reviewer.json
```

Use a UTF-8 shell. Give each reviewer a separate copy of the blank packet and the rubric. Enter integer scores, a boolean hard_constraint_violation and a rationale. Preserve both completed files before comparison. Packets shuffle with a reproducible seed (override with --seed). The same ID must identify a task across packets. Export each rater's file separately before discussion. The comparison records SHA-256 digests, the overall confusion matrix (left rater on rows), unweighted Cohen's kappa (null when undefined), and exact matches over jointly applicable cases. Applicability differences are reported separately from numeric agreement in the disagreements list. A digest records what was compared and does not prove when ratings were frozen. Resolve disagreements with the teacher after recording them. The private directory is excluded from Git.

## Scope and provenance

The teacher defined the project, diagnostic criterion and scoring thresholds. Codex and Claude contributed synthetic calibration material and review. Codex implemented the tools. No student records, commercial platform tasks or credentials are included. Classroom deployment, model calls, symbolic parameter classification and the independent sample remain outside this release.

## Handwritten intake and QA

Keep originals in private/ and use fictional learner work. Transcribe the original task before translating it. Mark ambiguous signs, exponents, denominators, parameters or domains for teacher confirmation. Do not infer a domain from the language or country. Verify the transcription separately before rendering the English prompt with {equation} and {domain}. Use the template only for supported equations. Store general parameter problems for manual review.

See [QA decisions](docs/qa.md). The preliminary ratings in proposed_rationale have no teacher sign-off. Keep the calibration data separate from the 20 planned tasks. Rating a task one has authored is not fully blind.
