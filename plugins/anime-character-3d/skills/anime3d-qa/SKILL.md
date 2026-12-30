---
name: anime3d-qa
description: Reviews 3D anime characters and their exports with measured technical checks plus visual inspection from fixed cameras, and reports a verdict with ranked defects. Use when checking, reviewing, comparing versions of, or approving a 3D character model, or before any pipeline gate.
---

# Quality review

**Purpose:** find what is wrong before the owner does, and say it so that a fresh agent can fix it.
**Done when:** a report in `reviews/` gives a verdict, ranked defects with the view that shows each, and the sheets as evidence.

## Constraints

- **Both halves, always.** Scripts find broken data, eyes find bad looks. Neither replaces the other: a character with a bald crown passed every script.
- **Open every sheet you cite.** Do not describe an image that you did not open.
- **Review, do not repair.** Report the defect and the likely stage; the maker fixes it.
- **Compare with the reference and the previous version**, not with your expectation of what a first pass should be.
- **No praise padding, no invented defects.** If a view is clean, say so in a word.
- **Owner gates stay open.** Your verdict is a recommendation.

## Workflow

1. `python3 scripts/inspect_model.py MODEL --stage model|rig|export --target <target> --json reviews/<v>.json`
2. `python3 scripts/render_sheet.py MODEL --out reviews/<v> --framing framing.json` (about a minute for all sheets)
3. Open the sheets one at a time in this order: `turnaround`, `face`, `clay`, `poses`, `expressions`, `wire`. Write down what you see before you read the maker's notes.
4. With a drawn sheet: `python3 scripts/beside_ref.py MODEL character.json OUT.png` puts drawing and model side by side at one scale. Then measure a straight view: `python3 scripts/compare_ref.py reviews/<v>/front.png refs/front.png --out reviews/<v>/overlay.png`
5. Single spots, such as armhole, collar or bun: `python3 scripts/quick_shots.py`, also as clay.
6. Score with [references/rubric.md](references/rubric.md).
7. Write the report. Copy open defects to `STATE.md`.

## Report

```
# <id> <version>: <ACCEPT | FIX | REBUILD PART>
Scripts: <FAIL and WARN lines, or "clean">
Scores: silhouette _ face _ hair _ outfit _ surface _ motion _   (0-4, blank if not in this stage)
Defects, worst first:
1. [blocker|major|minor] <view>: <what is seen> | likely cause | stage to return to
Better or worse than <previous version>: <one line per change>
Not checked: <what and why>
```

ACCEPT needs: no FAIL, no blocker, no score under 3 for the stages reached. FIX: the shape is right, details are not. REBUILD PART: the basic shape or source is wrong, or 3 rounds brought no gain.

## Reading the scripts

- WARN needs a decision. A skirt open at the bottom is fine, unweighted hair is not.
- `compare_ref.py` locates proportion errors by height band. A high value does not mean that the model looks good.
