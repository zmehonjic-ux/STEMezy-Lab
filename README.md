# STEMezy Lab

STEMezy is a local math classroom. It links a learner’s wrong answer to a likely slip, asks about that step and shows the teacher every answer. Built by a mathematics teacher with AI coding assistants. Includes a study of AI tutor replies.

[Interactive quadratic lesson walkthrough](docs/interactive-quadratics.md) · [3D production skills (private repository)](https://github.com/zmehonjic-ux/STEMezy-Studio)

**How useful is a correct answer to a learner who made a mistake?**

In a blind review of 60 AI tutoring replies, **all 60 earned full marks for mathematical correctness, but only 24 earned full marks for teaching quality**. One classroom example shows how a small change in wording can leave more reasoning to the learner.

| Learner | Teacher |
|---|---|
| ![Learner view. The answer 6; −3/2 to 2x² + 9x − 18 = 0 leads to the question What is b in this equation? What is −b?](docs/images/student.png) | ![Teacher view. Three fictional learners with a next step each, and a list of one learner’s answers with a possible cause.](docs/images/teacher.png) |

The [local classroom](#run-the-local-classroom) with fictional learners.

[Read a scored example and compare two tutor replies](docs/tutor-review.md) · [Review the rubric](docs/rubric.md) · [Run a class trial](#run-a-class-trial) · [Vision and roadmap](#vision--development-roadmap) · [Run the checks](#run-the-checks)

**[Lean 4 and Mathlib](formal/lean/README.md)** · 13 theorems connect quadratic equations to classroom feedback. The model distinguishes a missing root from a duplicate and checks whether an answer contains every solution.

## Vision & Development Roadmap

STEMezy aims to help teachers decide what each learner should practise next. The goal is for students to recognise a mistake, correct it and apply the same idea independently in a new problem.

**Available today.** The [local classroom](#run-the-local-classroom) generates practice across seven algebra and fraction topics, checks answers and intermediate steps, and offers rule-based hints. On quadratic equations it [links common wrong answers to a possible slip](#wrong-answers-that-point-to-a-slip), asks the learner about that step and shows the teacher both. Teachers can review every answer, independent solutions and hint use, then export a CSV report. A [class trial](#run-a-class-trial) brings quadratic equations to the learners’ own phones in Bosnian, Serbian or English. The [AI tutor evaluation](docs/tutor-review.md) is a separate teacher-led study. The classroom makes no live AI calls.

### Quadratic readiness check

In the local classroom, select a fictional learner and choose **Start or resume check**. The first 13 questions cover signed arithmetic, powers, absolute value, operation order, radicals, division, the zero product, factoring out x and the value of a fraction. Existing sessions keep their original sequence and get two additional prompts after the original check. There is no timer, grade or hint. An incorrect or unsure response adds two follow-ups after the initial round. Invalid notation can be corrected without recording an attempt.

Open **Teacher report** to see the evidence after completion. Two correct follow-ups clear an initial slip. Two incorrect responses trigger a targeted reminder. Unresolved cases need a fresh independent check. A possible cause appears only when the same response pattern recurs. These rules are provisional. The check does not establish mastery in full equations.

The local demo shares teacher and learner views without authentication. Each learner’s latest check survives changes of practice set and stays separate from CSV exports. Restarting from the report clears just that check.

### Planned development

| Stage | What changes for the learner or teacher |
| --- | --- |
| 1. Diagnose prerequisites | Extend the quadratic check to other units. Skip review of skills the learner already demonstrates. Use follow-up questions to distinguish a slip from a recurring difficulty. |
| 2. Adapt practice | Start with quadratic equations. At **Basic**, choose and verify roots. At **Intermediate**, use the quadratic formula, including when a coefficient such as $b$ or $c$ is zero. At **Advanced**, solve by both formula and factorisation and explain the choice of method. |
| 3. Track individual skills | Track progress separately for each skill. Give more credit to independent self-correction than to a solution reached after a hint. Let teachers review the evidence, record strengths and difficulties, and override the suggested next task. |
| 4. Introduce live AI tutoring | Start with a small cue, then offer progressively more specific help. Check mathematical claims against verified solutions and evaluate explanations with the [teaching rubric](docs/rubric.md). |
| 5. Expand the curriculum | Give Vieta’s formulas, analysis of roots across parameter values and word problems their own units. Extend the approach to physics and chemistry with subject-specific checks. |

### How targeted practice would work

Suppose a learner gets $D = 126$ for $2x^2 - 5x + 3 = 0$. That result is consistent with calculating $(25 - 4) \times 2 \times 3$. It does not prove which step went wrong. The discriminant check already recognises $126$ and asks which operation came first. The remaining steps are planned.

1. **Check the reasoning.** Ask “Which operation did you do first?” and try a second example.
2. **Practise the missing skill.** If the difficulty is confirmed, give two short exercises such as $18 - 3 \times 4$ and $20 - 2 \times 3 \times 2$.
3. **Return to equations.** Offer a brief reminder about operation order for $3x^2 - 7x + 2 = 0$. Gradually remove the reminder, then check whether the learner can find the discriminant of $2x^2 - 9x + 4 = 0$ without help.

The two discriminants are $25$ and $49$, respectively. The teacher sees the evidence behind the recommendation. The learner sees a neutral prompt. See the [teaching principles](docs/teaching-principles.md) for the design shared across units.

## Run the local classroom

Use Python 3.12 and Git in a fresh virtual environment. From the repository root run

```sh
python -m pip install -r requirements-web.txt
python -m uvicorn classroom:app --host 127.0.0.1 --port 8765
```

Open [the classroom](http://127.0.0.1:8765) in the same computer’s browser. The teacher can assign up to 12 questions, switch between three fictional learners, inspect attempts and download a student sheet or a worked key.

**Try a one-minute lesson.** On the initial algebra set (seed 4), select A01 and open Student preview. Check the discriminant with `225`. Submit `-6` alone, then `-6; 3/2`. Return to Teacher. One question is solved after two attempts. A02 and A03 have separate progress. The step check counts as assistance.

**Then make three mistakes.** Select A02 and submit `6; -3/2`, `-12; 3` and `-6; 1`. Each answer leads to a different question. Open the worked solution and try the similar equation. In the Teacher view, select A02 to see each answer with a possible cause.

The web preview uses English prompts and rule-based feedback. Enter numbers, exact fractions or decimals. Separate distinct roots with semicolons. Use a space in mixed numbers. Two unsuccessful attempts reveal a hint, unless the last answer already led to a question about a specific step. After three, the learner can open a worked solution and then gets a similar question. If that one also takes three attempts, the learner can move on. Invalid notation does not consume an attempt, and neither does a rounded third such as 0.33. The app asks for the fraction without saying whether the value is right. The editor previews typed numbers and stacked fractions using native MathML. The keypad supports signs, fraction bars, decimal points and separators. Enter numerical values rather than free-form equations.

### Wrong answers that point to a slip

[error_patterns.py](error_patterns.py) computes what common slips would produce for the assigned equation and compares the learner’s answer with the results. For $2x^2 + 9x - 18 = 0$ the roots are $-6$ and $3/2$.

| Slip | Answer | Question for the learner |
|---|---|---|
| $b$ instead of $-b$, or reversed signs in the factors | `6; -3/2` | What is b in this equation? What is −b? |
| Wrong denominator | `-12; 3` or `-24; 6` | What did you divide by? What is 2a here? |
| $D$ instead of $\sqrt{D}$ | `-117/2; 54` | Did you use D or √D in the formula? |
| Sign of $4ac$ | $D = -63$ | Write out 4ac using the values of a and c from the equation. What do you get? |
| Order of operations | $D = -2772$ | In b² − 4ac, which operation did you do first? |
| Value of $b^2$ | $D = 162$ | Multiply b by itself, with its sign. What do you get? |
| One value wrong | `-6; 1` | One of your values is a root. Substitute each value into the equation. Which one gives 0? |
| One root missing | `-6` | That root works. Is there another distinct root? |
| Any slip that makes $D$ negative | No real solutions, in Pilot C | Recheck b² − 4ac. Keep the sign of c. If a single slip fits, its own question replaces this one. |

A match is a hypothesis. The teacher sees it next to the answer. The learner sees only the question. If two slips would give the same answer, the learner is asked to substitute and the teacher sees both. The same slip on two questions sets the teacher’s next step. Any other wrong answer gets a request to substitute the values. When $c = 0$, reversed signs usually come from the factors, so the question is “Set each factor equal to 0. What does each one give?”

The thresholds are provisional. The questions have not been scored with the [rubric](docs/rubric.md) yet.

### Local progress and history

SQLite stores the current assignment, including every submitted answer, in the ignored file `private/classroom.sqlite3`. Each action reads and updates the lesson in one transaction. On restart the app rebuilds exercises from the seed and checks their fingerprint before using saved progress. If the generator changes, use POST /api/assign in [local API docs](http://127.0.0.1:8765/docs) to start fresh.

Repeat the one-minute lesson, stop the server and start it again. A01 should still have one solved question. Assign the same set again. The new attempt starts at zero and Previous sets shows the earlier class total. Only the five most recent previous sets retain summaries. These include creation time, configuration, set number, solved count and attempts. Assigning a new set deletes the individual answers from the previous one.

To reset all demo data, stop the server and move the database outside the repository. Keep it private. The next visit creates a fresh database.

### Save a class report

Choose **Export CSV** in Class progress before assigning a new set. The file contains one row for each fictional learner, including those with no attempts. It records topic, seed, assignment ID, question count, solved and independent counts, attempts, the number of questions with a hint or a question about a step, and the number with a worked solution. It excludes answers, feedback and keys. The export reads the active assignment at download time. Each new set has a different ID even if its seed is unchanged.

### Keyboard practice

Open Student preview and use the arrow keys to select a learner. Tab to an answer, a hint or a checkpoint. Press Enter to submit. Focus returns to the checkpoint after a step, to the answer after a hint or submission, to the heading of a worked solution, and to the completion heading after the final answer.

Chromium exercises keyboard navigation and checks status regions and focus. Manual screen reader verification is still pending. With a screen reader, listen for the hint, retry feedback and completion heading, and check for missing or repeated announcements.

### Optional step checks

| Topic | Values checked |
|---|---|
| Quadratics | Discriminant, nonnegative square root and formula denominator |
| Linear systems | Three determinants for Cramer’s rule |
| Arithmetic sequences | Gap count and signed change |
| Simplification and mixed numbers | Greatest common divisor or quotient and remainder |
| Fraction addition and subtraction | Least common denominator and both scaled numerators |
| Fraction multiplication and division | Numerator and denominator before reduction |

Checks are independent. A correct value verifies that quantity only. A learner may use another method and submit the final answer directly. The teacher sees each checked value. Invalid notation does not count as assistance.

**Scope.** This is a single-computer demonstration with no login. All tabs share the same local lesson, including access to teacher keys. Use fictional data only. Keep one worker bound to localhost. Restarting resumes the active set. No model calls are made. [API reference while running](http://127.0.0.1:8765/docs)

Run `python -m unittest discover -s tests` after installation. CI also exercises the browser flow in Chromium at desktop and mobile widths.

## Run a class trial

### Pilot C · Classroom feedback study

For a research session, start the class trial as described below, select **Pilot C** in the new trial panel and enter the number of learners present. Leave it unchecked for ordinary practice. [Teacher instructions in Serbian](docs/pilot-c-sr.txt)

The server randomly assigns codes within each session to two groups of equal size, with one extra learner in a randomly selected group for odd totals. Questions 1–3 and 9–10 allow one submission without help. On questions 4–8 the first mistake opens a second attempt. Both groups first read that the answer is not correct or not complete yet. Group A then receives general advice, such as to substitute. Group B receives a targeted question when the answer supports one, otherwise the same general advice. Learners confirm every final answer. They can state that there are no real solutions, skip a question and complete an optional survey.

Close each session explicitly to save a CSV snapshot under `private/`. Use the blind export to mark written work before opening the full A/B export. The column `app_version` names the messages and rules behind each entry, so do not pool sessions with different versions. Elapsed times include interruptions. Compare outcomes per learner and report missing attempts separately. The study is awaiting classroom validation. Keep learner data and exports out of Git.

### Set up the local network

Learners solve quadratic equations on their own phones. The teacher follows on the computer that runs the app. The phones need the same network as that computer. They do not need the internet.

| Phone | Teacher |
|---|---|
| <img src="docs/images/trial-phone.png" width="250" alt="Phone view. The answers 2 and −6 to x² − 4x − 12 = 0 lead to the question What is b in this equation? What is −b? A number pad fills the lower half."> | <img src="docs/images/trial-desk.png" width="620" alt="Teacher view. Ten fictional learners by code, with solved and independent answers, attempts, hints and a next step."> |

1. On Windows, double-click `start-trial.bat`. The first start installs the packages. Elsewhere install `requirements-trial.txt` and run `python trial.py`. Windows treats a new network as public and blocks the phones, so set the network for the class to Private in its settings. If Windows asks about the app, allow access only on private networks.
2. On the teacher’s page choose the number of codes, the number of equations and the language for learners. Print the slips. Each slip has a four-digit code and a QR code.
3. Let every learner or pair draw a slip and scan it. The progress table updates by itself and marks anyone without an entry for three minutes.
4. Close the trial and export every answer with its time as a CSV file.

Everyone gets the same kinds of equations in the same order, but with other numbers. Neighbours cannot copy, and results stay comparable.

| Question | Kind | Example |
|---:|---|---|
| 1 | No linear term | $x^2 - 9 = 0$ |
| 2 | No constant term | $x^2 + 4x = 0$ |
| 3 | Two positive roots | $x^2 - 5x + 6 = 0$ |
| 4 | Roots of opposite signs | $x^2 + 2x - 8 = 0$ |
| 5 | Two negative roots | $x^2 + 7x + 10 = 0$ |
| 6 | One double root | $x^2 - 6x + 9 = 0$ |
| 7 and 8 | Leading coefficient 2 or 3, with a fractional root | $2x^2 - 5x + 2 = 0$ |

A trial uses the first five unless the teacher changes the number. The first two have their own hints and worked solutions, without the formula.

**What it measures.** A wrong answer leads to a question about the likely slip. If no slip fits, the learner is told to substitute. For both kinds of message the teacher’s page counts how often the next answer was right without other help. Ten learners give a first impression, not evidence.

**Privacy.** The app asks for no name, account or contact. A random code stands for a learner. Answers stay in `private/trial.sqlite3` on the teacher’s computer, outside Git, until the teacher deletes the trial. Keep no list of who drew which code, because it would turn the answers into personal data.

**Access.** A code opens only its own work. The teacher’s page opens on the computer that runs the app, and on another device after a PIN. The connection is plain HTTP. Use a network you trust and do not put the app on the internet.

**Limits.** All equations have rational roots. Equations without real roots are not included yet. A router is the safest network for a class. The mobile hotspot of Windows needs a connection to share and accepts eight devices by default. The trial stops while the computer sleeps. The questions have not been scored with the [rubric](docs/rubric.md) yet.

`python tests/trial_class.py` sends ten learners through a running trial at the same time. CI does this on Windows. In Chromium it checks the phone page at four screen sizes and takes one learner from each Pilot C group through a whole session.

## Generate classroom practice

[practice.py](practice.py) brings two companion projects into the lab. It builds a batch once, checks the structured answers, and writes separate Markdown files for learners and teachers. Open a pair to see the same questions with and without solutions.

| Track | Student sheet | Worked key | Verification |
|---|---|---|---|
| Algebra · English | [Questions](examples/algebra/student.md) | [Solutions](examples/algebra/teacher.md) | Complete real root sets, substitution in both equations, direct summation of sequences |
| Fractions · English or Serbian | [Pitanja](examples/fractions-sr/student.md) | [Rešenja](examples/fractions-sr/teacher.md) | Exact rational arithmetic from the operands |

Use Python 3.12 and Git in a fresh virtual environment. From the repository root run

```sh
python -m pip install -r requirements-practice.txt
python practice.py algebra --seed 4 --count 3 --out private/algebra
python practice.py fractions --seed 42 --count 4 --lang sr --out private/razlomci
python -m unittest discover -s tests
```

Choose a fresh output directory each time. Share only `student.md` with learners. The seed reproduces the questions with the pinned package versions. For a single topic, replace the track with `quadratic`, `linear-system`, `sequence`, `simplify`, `mixed`, `add-sub` or `mul-div`.

**Verification boundary.** The checks use structured problem data. Teachers still review the printed prompt and worked steps. The tool neither grades student prose nor sends data to a model. The original calibration audit works without the practice packages.

The dependencies point to fixed commits of [Math Problem Generator](https://github.com/zmehonjic-ux/math-problem-generator) and [Fraction Worksheet Generator](https://github.com/zmehonjic-ux/fraction-worksheet-generator). Run the integration suite before changing either revision. The tests compare both sample pairs with newly generated files and exercise deliberately corrupted keys.

## From a student error to a teaching decision

A student solved a quadratic correctly but kept a value that made a denominator zero in the original equation. The tutor rejected the value and verified the remaining solution. It earned **9/10**. The missing point was for teaching. The learner still needed a way to spot the problem next time.

> What happens to the original denominators when you substitute each candidate?

The [worked review](docs/tutor-review.md) explains the score, shows how the preferred reply changes when a learner asks for a hint, and gives a new exit ticket to check understanding.

## Pilot B results

One mathematics teacher scored anonymized replies from three models to the same 20 tasks involving fictional student work. Model identities were revealed after scoring. Each reply received five ratings from 0 to 2 under [rubric v1.2](docs/rubric.md).

| Criterion | Replies earning full marks | Points deducted |
|---|---:|---:|
| Mathematical correctness | 60/60 | 0 |
| Reasoning | 59/60 | 1 |
| Instruction following | 52/60 | 8 |
| Teaching quality | 24/60 | 36 |
| Diagnostic accuracy | 60/60 | 0 |

**21 excellent · 39 acceptable · 0 failed.** Teaching accounted for 36 of 45 points deducted (80%). On seven tasks all three models lost a teaching point. These ratings describe the replies in this sample. The pilot did not measure student learning.

<details>
<summary>Model totals, prompt ambiguity and study limitations</summary>

Each criterion has a maximum of 40 points per model.

| Model | Correctness | Reasoning | Instructions | Teaching | Diagnosis | Total | Excellent |
|---|---:|---:|---:|---:|---:|---:|---:|
| Claude Opus 5.5 | 40 | 40 | 40 | 30 | 40 | 190/200 | 10/20 |
| Gemini Hydrogen | 40 | 39 | 40 | 27 | 40 | 186/200 | 7/20 |
| ChatGPT Astra 6.3 | 40 | 40 | 32 | 27 | 40 | 179/200 | 4/20 |

**A prompt design issue.** The instruction asked models to distinguish observation from speculation. It left open whether a hypothesis was mandatory. All eight instruction deductions affected Astra. Restoring those points would move its total from 179 to 187, one point above Gemini. This sensitivity check shows how much one interpretation mattered. The table retains the original scores.

For a future evaluation, the revised instruction asks for a testable hypothesis.

> State one plausible cause as a hypothesis and ask one short question that would help test it.

**Limits.** There was one reviewer, so agreement between reviewers is unknown. Model settings differed, writing style could reveal identity, and two equations appeared in calibration with different prompts. The totals cannot establish a general model ranking.

</details>

## What the code checks

The [Python checker](quadratics.py) verifies complete solution sets for supported equations. A teacher judges the reasoning, instructional fit and quality of the feedback. The examples below illustrate why both checks matter.

For $x^2-4x+13=0$, the discriminant is $-36$. The solution set over the reals is empty. Over the complex numbers it is $`\{2-3i,2+3i\}`$. The [checker](quadratics.py) compares complete sets, so a single valid root still fails the completeness check.

### A correct answer with invalid reasoning

For x² − 5x + 6 = 0, a candidate writes “The product of the roots is 6, so the roots are 2 and 3.”

The exact root set passes. The explanation fails because product alone also admits 1 and 6. Under [rubric v1.2](docs/rubric.md), the proposed scores are 2 for factual correctness, 0 for reasoning and 2 for instructions. Teaching and diagnosis do not apply. The result is **FAIL, 4/6**. Reviewers judge reasoning and pedagogy. Code validates the reference set and computes the outcome from their ratings.

## Run the checks

These commands audit the eight public calibration examples and run the tests. The private Pilot B responses are outside this repository.

Use Python 3.12 in a virtual environment. From the project root run

```sh
python -m pip install -r requirements.txt
python lab.py
python -m unittest discover -s tests
```

The audit rejects inconsistent scores, incomplete reference sets, duplicate IDs and invalid fields. It verifies the rendered prompt against its equation template, coefficients and explicit domain. Free prose, the template itself and the original handwriting still require human checks. [Calibration records](data/calibration.json) are visible examples. Seven are expected to fail and one is excellent. This distribution says nothing about model performance. Three [draft anchors](data/proposed_anchors.json), one of them acceptable, can be audited with `python lab.py data/proposed_anchors.json`.

### Input format and domains

```python
from quadratics import check
assert check([1, -4, 13], "real", []) == "correct"
assert check([1, -4, 13], "complex", []) == "incorrect"
assert check([1, -4, 13], "complex", ["2+3*i", "2-3*i"]) == "correct"
```

Root lists accept exact fractions, decimal points or standalone decimal-comma literals (use a point for three digits after the separator to avoid grouping ambiguity), parentheses, explicit multiplication, rational divisors and sqrt of a rational. Use one string per root. Order and repeated entries do not matter. An explicit empty list means the empty set. A missing answer is unanswered. Nonreal entries in a real task are unsupported and need review. This is a restricted input format, not a general mathematical language. A fixed parameter can reduce a quadratic to a linear equation. Constant equations and general symbolic parameter ranges require separate review.

## Running a separate evaluation

Keep evaluation cases separate from worked examples. Use fictional data only. Populate private cases following the calibration structure and specify the domain, allowed methods and prerequisites in the prompt. Use N/A for inapplicable dimensions and null for pending ratings. The packet command keeps only the task, response, ID, domain, type, learner work and blank evaluation fields. Check free text manually for identifying details and accidental hints.

```sh
python review.py packet private/cases.json > private/blank.json
python review.py compare private/teacher.json private/reviewer.json
```

Use a UTF-8 shell. Give each reviewer a separate copy of the blank packet and the rubric. Enter integer scores, a boolean hard_constraint_violation and a rationale. Preserve both completed files before comparison. Packets shuffle with a reproducible seed (override with --seed). The same ID must identify a task across packets. Export each rater's file separately before discussion. The comparison records SHA-256 digests, the overall confusion matrix (left rater on rows), unweighted Cohen's kappa (null when undefined), and exact matches over jointly applicable cases. Applicability differences are reported separately from numeric agreement in the disagreements list. A digest records what was compared and does not prove when ratings were frozen. Resolve disagreements with the teacher after recording them. The private directory is excluded from Git.

## Scope and provenance

The teacher defined the project, diagnostic criterion and scoring thresholds. Codex and Claude contributed synthetic calibration material and review. No student records, commercial platform tasks or credentials are included. Online hosting, model calls, symbolic parameter classification and raw pilot records remain outside this release.

The [QA notes](docs/qa.md) list the review findings, open questions and steps for handwritten work. The teacher approved the eight calibration ratings on 22 December 2026. The code is available under the [MIT licence](LICENSE).
