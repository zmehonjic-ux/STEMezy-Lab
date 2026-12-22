# Quadratic equations and classroom feedback in Lean 4

A student submits **−6** for **2x² + 9x − 18 = 0**. The value is a root.
The tutor should ask for the other root without giving it away. A second
submission of **3/2; 1,5** contains the same value twice. It should trigger
a different message. The complete answer is **−6; 3/2**, in either order.

[Read the proofs](Quadratics.lean) · [Compare with Python](compare.py) · [CI workflow](../../.github/workflows/lean.yml)

## What the proofs establish

The pinned [generator](https://github.com/zmehonjic-ux/math-problem-generator/blob/5d07b9fc5d5af98080646f9e5bed44e8f6c6ab62/src/math_gen/generators.py)
starts with two linear factors. Over a field, for nonzero q and s,

$$
qsx^2-(qr+sp)x+pr=(qx-p)(sx-r).
$$

The zero-product property gives exactly the roots p/q and r/s. The
discriminant is $(qr-sp)^2$, which vanishes exactly when those roots agree.
The model grades one or two parsed values against the two formula roots,
keeping multiplicity until the submission is checked.

| Declarations | Claim |
|---|---|
| `expand_factors`, `generated_roots` | The coefficients expand correctly and the two factors account for every root. |
| `square_discriminant`, `repeated_iff` | The discriminant is a square and detects a repeated root. |
| `factor_out_x`, `cancellation_loses_zero` | Factoring preserves zero. Dividing it away loses a solution when the linear coefficient is nonzero. |
| `cancel_with_domain` | Cancelling a common factor preserves the original nonzero restriction. |
| `duplicate_first`, `missing_iff` | Equal submissions trigger duplicate feedback. A single valid root is incomplete exactly when the roots differ. |
| `single_correct`, `pair_correct` | One value must equal both roots. A pair must be distinct and cover exactly the root set. |
| `formula_single`, `formula_pair` | These acceptance conditions coincide with the equation's full solution set when the leading coefficient and 2 are nonzero and a square root of the discriminant is supplied. |

The last two results use Mathlib's `quadratic_eq_zero_iff`. The model
works over fields satisfying the stated assumptions. The executable
comparison uses exact rational numbers. Five concrete examples follow
the 13 named theorems. No proof uses `sorry` or a project-specific axiom.

## Connection to the classroom

[compare.py](compare.py) calls [practice.build](../../practice.py) and
[classroom.grade](../../classroom.py) on 25 exercises for each of four
seeds (4, 17, 31, 42). It sends coefficients, a discriminant witness and
normalized submissions to [Compare.lean](Compare.lean). Lean checks the
witness and derives both roots without reading the Python answer key.

Local run on the pinned generator: **1,089 comparisons, 967 distinct
numeric vectors, zero mismatches**. The outcomes were 200 correct,
196 missing, 300 duplicate and 393 wrong. Repeated vectors include
different spellings of the same numbers.

The theorems apply to the Lean definitions. The comparison samples the
Python implementation. It does not prove the parser, generator code,
wording or teaching effectiveness. The slips in
[error_patterns.py](../../error_patterns.py) are outside the model. The separate SymPy checker in
`quadratics.py` accepts sets and has different duplicate semantics.
The cancellation lemmas illustrate algebraic reasoning independently
of the classroom grader.

## Reproduce

Install elan and Python 3.12. From the repository root run:

```sh
python -m pip install -r requirements-web.txt
cd formal/lean
lake update
lake exe cache get Mathlib.Algebra.QuadraticDiscriminant Mathlib.Tactic.Ring Mathlib.Data.Rat.Defs
lake build
python compare.py
```

Lean and Mathlib are pinned to 4.20.0. The classroom runs without Lean.
