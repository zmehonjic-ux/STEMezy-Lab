# v0.1.1 review notes

The baseline tree matches v0.1.0 (70584a5). The external suite reproduced 53 of 69 passing checks locally. The candidate retest passed 65 of 69 before the documentation update. DS-07 then passed in isolation, leaving three differing expectations. The external fixture was aligned by ID before assigning ratings because it zipped shuffled rows against the original order. Its assertions were unchanged. All 4,500 sampled root checks and 1,152 scoring inputs matched the external expectations. These are software checks, not agreement evidence.

| Finding | Disposition | Evidence or follow-up |
|---|---|---|
| F-01 | Partially fixed | Reject malformed commas and ambiguous three-digit groups. A single field 1,5 remains one decimal. Confirm handwritten separators manually. |
| F-02 | Fixed for templates | Compare rendered prompts with the domain and equation. The handwritten original still needs an independent read. |
| F-03 | Partially fixed | Renamed draft rationales. No teacher sign-off is claimed. |
| F-04 | Partial | Seeded shuffle and comparison digests. Freeze files before inspecting results. Author familiarity and reviewer independence remain design issues. |
| F-05 | Partial | Overall kappa and matrix added. Preregister sampling, thresholds and dimension analysis before collecting ratings. |
| F-06 | Proposed | Separate draft anchors cover an acceptable response, complex roots and a linear specialization. Run python lab.py data/proposed_anchors.json. |
| F-07, F-08 | Fixed | Report applicability and hard-flag differences. Locate invalid scores by ID. |
| F-09 | Revised scope | Structured numeric inputs only. DS-05 expects prose labels. DS-06 expects irrational denominators while MV-16 rejects the identical input. Both unsupported formats require review. |
| F-10 | Fixed | Removed stale link and documented C2. |
| F-11 | Fixed with changed limit | Bound numerator and denominator by 5 × 10^16. MV-25 expects the old limit to reject a mathematically valid equivalent expression. Both MV-24 and MV-25 now return correct. |
| F-12 | Fixed | Whitespace-only single answers are unanswered. Padded IDs rejected. |
| F-13 | Deferred | Current data contract targets diagnostic tutor replies and standalone solutions. Expand task-based applicability before other question formats. |
| F-14 | Partial | Both hard-flag states tested locally. Retain the external oracle for independent verification. |
| F-15 | Deferred | Decide licensing before publication. CI and version metadata pending. |
| F-16 | Owner review | QD-004 reasoning and QD-005 correctness and instructions remain disputed. Original proposed scores retained. |

Do not use these examples in the unseen sample. They say nothing about model performance.

## Status after the merge into main

The table records the review of 15 December 2026. Two findings have moved since then.

- **F-15.** CI runs on every push and pull request. The repository now uses the MIT licence, like both exercise generators. Version metadata is still missing.
- **F-16.** Closed. The teacher approved all eight ratings on 22 December 2026 without changes, including the disputed scores for reasoning in QD-004 and for correctness and instructions in QD-005. The three draft anchors in `data/proposed_anchors.json` are still proposals.

## Handwritten intake

Keep originals in `private/` and use fictional learner work. Transcribe the original task before translating it. Mark ambiguous signs, exponents, denominators, parameters or domains for teacher confirmation. Do not infer a domain from the language or country. Verify the transcription separately before rendering the English prompt with `{equation}` and `{domain}`. Use the template only for supported equations. Store general parameter problems for manual review.

Keep the calibration data separate from the unseen tasks. Rating a task one has authored is not fully blind.
