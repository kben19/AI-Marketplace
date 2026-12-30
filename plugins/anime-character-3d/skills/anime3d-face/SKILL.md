---
name: anime3d-face
description: Designs and builds original anime eyes and painted faces for 3D characters - eye type (round, sharp, droopy, cat, half-lidded), iris painting, pupils, lashes, eyelid folds, brows, blush, recessed 3D eyes and lids that close. Use when creating, restyling or repairing the eyes or face of an anime character, when eyes look flat, uncanny or cartoony, or when an eye design has to express a personality.
---

# Eyes and face

**Purpose:** eyes with the depth and finish of current anime games, as an original design that fits the character.
**Done when:** the 2D pair and the 3D face were opened and pass the check list in [references/eye-design.md](references/eye-design.md), from the front, three-quarter, side and below, and blink, happy, angry and sad were opened too.

## Constraints

- **Original only.** Study how good eyes are built; never extract, trace or recolour eye textures from a game, VRoid or another artist. Examples from the owner show the wanted quality and mood, not a pattern to copy.
- **Paint in 2D first.** A round there takes seconds. Go to 3D when the flat pair already looks right.
- **Shape before detail.** The outline and the lid carry the expression. A rich iris in a staring outline still looks uncanny.
- **One source for all.** Texture, geometry and expressions come from the same preset. Change the preset, not the mesh or the picture.
- **Look at it small and large.** The face at 200 px must read; the eye at 600 px must have no nicks, gaps or leaks.

## Workflow

1. From the spec, choose the type and the impression ([references/eye-design.md](references/eye-design.md), first table). Copy the nearest preset of `assets/eye_presets.json` into the project (`design/eyes.json`) and change shape, colours, pattern, highlights, lashes and brow.
2. `python3 scripts/eye_paint.py sheet design/eyes.json OUT.png`. Open it, fix the worst point, repeat. Show the owner two or three candidates if the type is open.
3. For a whole head start with `scripts/head_build.py`: skull, eyes, ears, mouth and 13 shapes from numbers. For an existing head use `scripts/face_kit.py` (its header lists the calls): cut the openings, paint the face, add the eyes. Set the Solidify outline's vertex group to `OutlineMask` with `thickness_vertex_group` about .12; 0 makes the skin vanish.
4. Write a test that builds only the head and renders six views and six expressions at texture size 1024. It should take under half a minute.
5. Render the exported file as well, not only the master.

## Load when needed

- [references/eye-design.md](references/eye-design.md): eye types and what they say, proportions, how each layer is painted, check list
- [references/face-build.md](references/face-build.md): how the 3D eye works, expressions, defects and causes
