---
name: anime3d-surface
description: Handles colour, UVs, hand-painted textures and toon shading for 3D anime characters, including clean face shadows, outlines and reducing material count. Use when a character needs materials, textures, cel shading or an atlas, when face shadows look dirty, or when a target's material limit is exceeded.
---

# Surface and toon look

**Purpose:** make the model read like the drawing under any light, within the material budget.
**Done when:** the owner approves the look (G4) and `inspect_model.py --stage export --target <target>` accepts the material count.

## Constraints

- **Two values per colour,** lit and shadow, from `character.json`. Shadow is a shift in hue and saturation, not grey: skin toward red, white toward blue-violet.
- **Baked light is forbidden** in base textures. Painted form accents (blush, fold lines, hair shine) are fine.
- **Shaders do not travel.** Blender's toon nodes are a preview. What travels: base texture, shade texture, UVs, normals, and for VRM the MToon settings.
- **Every material carries `export_color` and `export_shade`** (`k.toon` sets them), or the export guesses.
- **The face is lit by its own rules.** Never let it share a shadow threshold with cloth.

## Workflow

1. Create materials from the palette with `k.toon`. Threshold: face about .22, skin .36, cloth .5.
2. Check `turnaround` and `face`. Fix shadow shapes before painting anything.
3. Unwrap only what will be painted. Flat colours need no unwrap.
4. Paint eyes first, then hair shine and face accents, then cloth detail. Stop when it matches the art at normal viewing distance.
5. Over the material limit: `python3 scripts/palette_atlas.py IN.blend OUT.blend --keep Face` merges the flat materials. Tested: 7 materials to 3 with the same look.
6. Outline width .0011 for body, .0007 for fingers and ears, none on eye and mouth strips.

## Load when needed

- [references/toon-shading.md](references/toon-shading.md): face shadows, hair shine, per-engine shaders
- [references/textures-uv.md](references/textures-uv.md): texture sizes, UV rules, drawing textures from code
