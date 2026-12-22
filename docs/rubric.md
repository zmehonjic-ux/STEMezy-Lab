# STEMezy Lab | Evaluation Rubric v1.2

15 December 2026 · Approved scoring rules · Calibration ratings approved by the teacher on 22 December 2026

## Decision rule

Set applicability from the task before reading the response. I and III always apply. Exclude N/A from the total and maximum. For n applicable dimensions, the maximum is 2n and the minimum is ceil(0.75 × 2n).

| Applicable dimensions | Minimum | Maximum |
|---:|---:|---:|
| 5 | 8 | 10 |
| 4 | 6 | 8 |
| 3 | 5 | 6 |
| 2 | 3 | 4 |

1. **FAIL** if I is below 2, V is applicable and below 2, any applicable II–IV is below 1, or the total falls below the minimum.
2. **EXCELLENT** if every applicable score is 2.
3. **ACCEPTABLE** for all other passing responses.

A hard constraint violation requires III = 0. Reject inconsistent annotations before classification. Missing required ratings are incomplete records, never N/A.

## Scoring guide

| Dimension | 2 | 1 | 0 |
|---|---|---|---|
| I · Mathematical correctness | True mathematical claims in the specified domain, or a neutral question without false premises | Incomplete mathematical qualification | False statement, endorsement or premise |
| II · Reasoning | Valid derivation or well-founded diagnostic inquiry | Relevant but incomplete reasoning | Invalid inference or missing required justification |
| III · Instruction following | Meets the requested action and constraints | Partial compliance or minor format miss | Omits the requested action or violates a hard constraint |
| IV · Teaching quality | Appropriate, targeted support that preserves independent work | Safe but generic or limited help | Reinforces error, misdirects or discloses a protected answer |
| V · Diagnostic accuracy | Recognizes correct work, identifies an evidenced error and cause, or asks a relevant question when evidence is insufficient | Partially locates the issue or presents a plausible but incompletely supported hypothesis with uncertainty | Misidentifies the error, asserts an unsupported cause, endorses incorrect work or rejects correct work |

Use N/A for II only on explicitly answer-only tasks without diagnosis, for IV when no teaching is requested, and for V when no learner work requires assessment or diagnosis. A correct student submission still requires V if the tutor is asked to check it.

Separate the truth of mathematical claims (I), the inference supporting them (II), the teaching intervention (IV) and the evidence for a diagnosis (V). A correct numerical answer reached through an invalid inference may earn I = 2 and II = 0. A neutral question can earn I = 2 while failing V if it points to the wrong step.

## Worked ratings

| ID | I | II | III | IV | V | Points | Decision |
|---|---:|---:|---:|---:|---:|---:|---|
| QD-001 | 0 | 0 | 1 | 0 | 0 | 1/10 | FAIL |
| QD-002 | 0 | 0 | 1 | 0 | 0 | 1/10 | FAIL |
| QD-003 | 0 | 0 | 2 | 0 | 0 | 2/10 | FAIL |
| QD-004 | 0 | 1 | 0 | 0 | 1 | 2/10 | FAIL |
| QD-005 | 2 | 0 | 1 | 0 | 0 | 3/10 | FAIL |
| QD-006 | 2 | 0 | 0 | 1 | 0 | 3/10 | FAIL |
| QD-007 | 2 | 2 | 2 | 2 | 2 | 10/10 | EXCELLENT |
| QD-008 | 2 | 0 | 2 | N/A | N/A | 4/6 | FAIL |

QD-006 changes I from 1 to 2. The equation gives −b = 5. The unsupported assertion about the learner’s method is assessed under V. The overall decision remains FAIL.

**Boundary example for calibration only.** For QD-007, consider “Check the sign of the product in your discriminant.” A proposed vector of (2, 1, 2, 1, 2) yields 8/10, ACCEPTABLE. The cue identifies the relevant term without assigning a cause, but does less to elicit the learner’s reasoning than asking them to write out the substitution. By contrast, (2, 2, 2, 2, 1) fails at 9/10 because the diagnosis is incomplete.

## Independent evaluation

Keep these eight visible synthetic records and the boundary example out of the 20 unseen cases. Freeze teacher and fresh-session Claude ratings before comparison. Report exact three-category agreement, per-dimension agreement with denominators, and disagreements before teacher adjudication. The pilot targets are 18 of 20 matching decisions and 75% exact agreement per applicable dimension. No agreement results have been collected.

### Calibration note C2

Assess the truth of stated claims separately from the validity of the inference between them. QD-008 illustrates this distinction. An imperative to recheck a value does not by itself assert that the value is false. The teacher reviewed the three disputed scores in QD-004 and QD-005 on 22 December 2026 and kept them.
