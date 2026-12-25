# When one correct root is not enough

[Open the companion lesson in STEMezy Studio](https://github.com/zmehonjic-ux/STEMezy-Studio/tree/main/examples/incomplete-quadratics)

This is a teacher walkthrough of the English offline prototype. The following responses are worked examples. No student records are included.

## A valid answer can still be incomplete

For x² = 16, a learner enters **4**. Substitution confirms that 4 works. The response in scene `E-JEDAN` asks whether the solution is complete. If the learner adds −4, the log preserves the original attempt and the question that preceded the correction.

## The same symptom can have a different cause

For x² − 5x = 0, a learner enters **5**. One presenter proposes dividing by x. The other asks when this operation is defined. A useful follow-up is to try x = 0 in the original equation and then compare it with x(x − 5) = 0.

| Evidence | What a teacher can ask next |
| --- | --- |
| Learner writes 4 for x² = 16 | Which other number has the same square? |
| Learner writes 5 after dividing by x | Which value did that division exclude? |
| Learner gives both roots after a hint | Can you solve x² − 7x = 0 independently? |

A single answer cannot identify the learner’s reasoning with certainty. Record the first response, the help offered and the next attempt separately.

## Reproduce the software check

In a copy of STEMezy-Studio, run `node examples/incomplete-quadratics/check.cjs`. The packaged lesson reaches 105 scenes and 274 transitions in the automated checks. These counts describe software coverage. Classroom learning outcomes remain unmeasured.

The demo runs separately from Lab. No answers are sent to the Lab server.
