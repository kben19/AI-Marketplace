---
name: anime3d-concept
description: Turns 2D concept art or a written idea into a buildable specification (character.json) for an original 3D anime character, covering proportions, face landmarks, palette, part list and hidden sides. Use when given a character drawing, design sheet or description to be modelled in 3D, before any modelling starts.
---

# From 2D concept to buildable spec

**Purpose:** settle on paper what a drawing leaves open, because a wrong guess costs far more after modelling.
**Done when:** `character.json` passes `../anime3d-pipeline/scripts/check_spec.py` and the owner approved it (G1).

## Constraints

- **Original design.** If the request names an existing character, say so once and offer an original one that keeps what the owner likes in general terms (role, mood, material feel). Do not list or reuse signature features.
- **Separate seen from guessed.** Everything not visible in a reference goes in `assumptions` with the choice you made. Never present a guess as if the art showed it.
- **Match the drawing's age read**, keep it safe for work, and ask if the age read is unclear.
- **Ask little.** Put at most 3 questions to the owner, the ones that change geometry. Decide the rest and list it.

## Workflow

1. **Look at the art at full size**, then crop and enlarge the head, hands, each fastening and each pattern. Small views hide layers.
2. **List the views** (front, side, back, three-quarter) and where they disagree. Pick one as the truth for proportions, normally the front, and note it.
3. **Measure** heads tall, eye line, eye spacing, shoulder, waist and hip width against head height. Use pixels, not impressions. See [references/reading-2d-art.md](references/reading-2d-art.md).
4. **Break it into parts.** One entry per separately built piece, inside to outside: body, face, hair groups, clothing layers, hard pieces, props. Give each a source: `base` (VRoid or own base), `code`, `generated`, `artist`. Default: face and body from a base, hard pieces and simple clothing from code, complex hair and layered cloth generated or from an artist.
5. **Tag parts** with the words used in `../anime3d-modeling/references/cases/INDEX.md`, so that the modeller finds the right cards.
6. **Resolve hidden sides:** back of the hair, back of the outfit, inside of coats, soles, what is under each layer.
7. **Set targets** from `../anime3d-qa/assets/targets.json`. The strictest one decides the part budget.
8. Run the checker, then show the owner: a short summary, the assumptions, the questions.

## 3D warnings to raise now

Tell the owner early when the design will be costly or will not move well: skirts above mid-thigh that must sit, hair crossing the shoulders, floating pieces, transparent layers, thin straps, long open coats, patterns that cross seams.

## Missing views

With one view only, offer to work from a clean front, side and back sheet first; it improves the result more than anything done later. The owner can draw it or produce it with an image tool. If they prefer to go on, continue with written assumptions.
