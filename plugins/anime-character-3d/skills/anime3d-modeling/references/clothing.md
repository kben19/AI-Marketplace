# Clothing and hard pieces

Basis: gaps, joins and skirt behaviour seen in this project's tests; the rest is standard practice. This page is the quick version for mock-ups. For a finished character use the `anime3d-cloth` skill.

## Cloth

- Build outward in layers with real gaps: 3-5 mm for tight cloth, 8-15 mm for jackets, more at hems.
- Every open edge needs thickness (2-4 mm) or a folded hem. Paper-thin edges look unfinished at once.
- Sleeves start inside the torso shell and share its curve at the shoulder. Do not butt two tubes together.
- Folds come from tension: elbows, armpits, waist, knees, where cloth is held. 3 strong folds beat 12 weak ones.
- Pleats: overlapping flat panels, not a sine wave, for anything seen close up. `loft(mod=...)` is fine at a distance.
- Skirts and long coats need enough loops for bones: a ring every 4-6 cm down the length, and a multiple of 8 columns around.
- Split materials along seams, so that seams fall where the drawing has lines.

## Hard pieces

- Good work for code: buckles, clips, armour, straps, soles, gadgets.
- Bevel every visible edge (1-2 mm, 2 segments) and shade flat faces flat. Sharp unbevelled boxes look like placeholders.
- Attach to one bone. A hard piece that bends breaks the illusion, so put it where one bone rules, or split it.
- Flat ornaments with holes (wings, combs, crests): `scripts/openwork.py`. Set its corner smoothing low: one pin reached 165,000 triangles by accident, 4,000 look the same.
- Straps on a foot or hand: push every point out of the body surface, then add half the strap thickness.
- Large, medium and small shapes together make a piece believable: main body, panel line or step, one small detail.

## Checks

Pose sheet: sit, arms up, twist. Clothing is not done until it survives these or the defect is logged for the rig stage.
