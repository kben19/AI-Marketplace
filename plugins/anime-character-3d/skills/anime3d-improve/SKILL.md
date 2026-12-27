---
name: anime3d-improve
description: Improves the anime3d skills from real project experience without bloating them, by logging lessons, promoting repeated ones into scripts, case cards or rules, and proving changes with evals. Use when a defect repeated, a skill misled an agent, a new technique worked, a new kind of character needs coverage, or skills, case cards or evals should be added, trimmed or tested.
---

# Improving the skills

**Purpose:** each character makes the next one better, while the skills stay as small as they are now.
**Done when:** the lesson sits at the right level, `python3 tools/lint_skills.py` is clean, and the affected evals were run or are named as not run.

## Constraints

- **Log every lesson, promote few.** One event is a note in `lessons.md`, not a rule.
- **Prefer the strongest form:** fix a script > add a check > case card > reference line > rule in SKILL.md.
- **One in, one out near the limit.** Limits are in `docs/skill-standard.md`; the linter enforces them. Merge or delete, never raise a limit.
- **Never weaken an eval to pass it,** and never copy an eval's answer into a skill.
- **Do not open cases tagged `holdout`** while editing skills. They exist to show whether a change generalises.
- **The owner merges.** Propose on a branch, with the evidence.

## Where a lesson goes

| Situation | Goes to |
|---|---|
| Seen once | `lessons.md` in the plugin folder |
| A script or helper caused it | fix the script now, and add a check that would have caught it |
| Seen on 2 characters, only for a kind of part | case card + a line in `cases/INDEX.md` + an eval |
| Seen on 2 characters, for every character | the matching reference, replacing something weaker |
| Changes what must never happen | Constraints in SKILL.md, with the owner's agreement |
| About one character only | that character's `STATE.md` |

## Workflow

1. Read `lessons.md`. Is it there already? Add the date and character to that entry instead of writing a new one.
2. Choose the level from the table.
3. For anything above `lessons.md`: write or extend the eval first, and see it fail without the change if you can run it.
4. Make the smallest edit. State the symptom, cause, action and check. No history, no story.
5. `python3 tools/lint_skills.py`, then the evals of the skill you touched, then its `holdout` cases once.
6. Keep the change only if the target case improves and nothing else drops. Otherwise revert and log that it did not help.

## Trim

Every 5 characters, or when the linter warns: delete rules that no eval or lesson supports, cards not opened since the last trim, and anything the model does correctly without the skill.

## Load when needed

- [references/evals.md](references/evals.md): choosing, writing, running and retiring evals
