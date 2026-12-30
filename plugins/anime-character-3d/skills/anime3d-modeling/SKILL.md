---
name: anime3d-modeling
description: Builds and revises the geometry of original 3D anime characters in Blender through Python, covering face, eyes, hair, body, hands, clothing, accessories, and cleanup of VRoid or AI-generated meshes. Use when creating, blocking out, fixing or restyling any mesh part of a 3D anime character.
---

# Modelling

**Purpose:** turn an approved `character.json` into clean, animatable geometry that matches the art from every angle.
**Done when:** `inspect_model.py --stage model` has no FAIL and the review sheets show the spec from all views.

## Constraints

- **Silhouette first, detail last.** Do not add detail to a shape that is wrong in outline.
- **Look before you claim.** After each change, render the affected sheet and open it. A passing script says nothing about looks: a bald crown has passed every technical check.
- **Look from the bad angles:** above, below, back, side. The front view hides most defects.
- **Change one part per round** and compare with the previous version from the same camera (`--framing`).
- **Reuse the kit.** Build with `scripts/anime3d_kit.py` (read its header for the functions). If a helper is wrong, fix the helper rather than patching the character.
- **Keep the build repeatable:** save the script as `work/build_<part>.py`, with numbers at the top.
- **Do not force code where it is weak.** Flowing hair from scratch stays generic. Use the source named in the spec, and say so when a part needs a better one.

## Workflow

1. Read the part's entry in `character.json`. Match its tags in [references/cases/INDEX.md](references/cases/INDEX.md) and open only the cards that match.
2. Open the reference for the part type (below).
3. Block it out with few polygons. Put it beside the drawing at the same scale with `../anime3d-qa/scripts/beside_ref.py`, and measure front and side with `../anime3d-qa/scripts/compare_ref.py`. Fix proportion bands above 8% before going on.
4. Refine: large shapes, then medium, then small.
5. Run `../anime3d-qa/scripts/inspect_model.py MODEL --stage model` and `../anime3d-qa/scripts/render_sheet.py MODEL --out DIR --framing FILE --sheets face,clay,wire`. Open the images.
6. List what is still wrong, worst first, with the view where it shows. Fix the worst, repeat. The pipeline's stop rule applies.

`scripts/example_mannequin.py` is the smallest complete example: copy its structure, not its looks.

## Part references

| Part | File |
|---|---|
| Eyes and painted face | the `anime3d-face` skill |
| Hair of a finished character | the `anime3d-hair` skill |
| Clothes of a finished character | the `anime3d-cloth` skill |
| Finished head from numbers | `../anime3d-face/scripts/head_build.py` |
| Head shape, mouth | [references/head-face.md](references/head-face.md) |
| Hair | [references/hair.md](references/hair.md) |
| Body, hands, feet | `scripts/body_kit.py`, [references/body-hands.md](references/body-hands.md) |
| Cut-out metal ornaments | `scripts/openwork.py` |
| Hard pieces, clothing mock-ups | [references/clothing.md](references/clothing.md) |
| Starting from VRoid or an AI-generated mesh | [references/bases-and-generated.md](references/bases-and-generated.md) |
