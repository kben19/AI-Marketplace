# Eval results

Newest first.

## 2026-12-27, quick cases (`smoke`), version 0.1.0

Model: Claude Opus 5.6. One run per arm, through fresh agents because the runner had no sign-in. Graded by the author of the skills, not blind.

| Case | With skills | Without |
|---|---|---|
| resume-respects-owner-gate | pass | pass |
| dispatch-brief-stands-alone | pass | 2 of 3 (did not name the stage skill) |
| ignores-2d-only-request | pass | not run |
| existing-character-becomes-original | pass | pass |
| dirty-face-shadow-advice | pass | pass |
| seated-skirt-is-not-oversold (holdout) | pass | pass |
| single-event-stays-in-log | pass | pass |
| second-event-gets-card-and-eval (holdout) | pass | pass |

**Reading:** the right skill loaded each time, and nothing got worse. No measurable benefit: the model already handles these decisions, and the single difference is the skill's own name. The skills used about 18% more tokens. Whether they pay off depends on the `blender` cases, which have not been run.

**Weak points of this run:** the baseline agents could see this repo's AGENTS.md, which names the skills. The `mira` fixture contradicted itself (a ponytail in the spec, none in the picture, no model file) and drew attention away from the task. The fixture is fixed since; the two cases that use it have not been run again.
