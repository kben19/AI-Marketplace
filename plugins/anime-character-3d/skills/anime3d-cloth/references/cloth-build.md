# Building the cloth

Basis: tested on one full outfit and on `example_robe.py`, in Blender, in GLB and VRM files that were imported again, and in ten poses. Not tested in a game engine.

## How the kit works

- **Surface:** a function of (U, V). U runs across, V from the held edge to the hem. `rings` for skirts and belts, `net` for tops, collars and bow loops, `sleeve`, `strip` for ribbons, `drape` for loose sheets.
- **Rows of a `net` by real length** (`vat`), or the picture stretches where rows are close.
- **Fold field:** height in cm at (X, Y) cm. The mesh gets it smoothed to its own cell size, the picture gets it sharp. This is why 2,000 triangles can show fine folds.
- **Pleats:** put mesh columns on both sides of every pleat edge (`us`) and use `soft=(.25, 2)`.
- **Openness:** Cycles measures it on the finished scene, so belts darken the cloth beside them. .07 m distance; wider turns white cloth lavender.
- **Twins:** `like="SleeveL"` lets the right piece use the left picture. Asymmetric motifs need their own.
- **Triangles:** give an inside (`inner`) only where it can be seen: cuffs, hems, open coats. Belts and closed tops need none.

## Sheer cloth

- Its own `Wardrobe`, because transparency needs its own material: `finish(..., alpha=.87)`.
- Bright skin shines through strongly. .80 looked thin and brown over a face; .85-.90 reads as dark gauze.
- Opaque trims (gold edge) belong to the main wardrobe, about 1 mm in front of the sheet.
- After smoothing, press the sheet out again in front of nose and chin.

## Defects and causes

| Seen | Cause | Fix |
|---|---|---|
| Rows of bumps along a fold | fold narrower than a mesh cell | leave `soft` at its default |
| Pinched sleeve, a peak on the arm | rings disagree which side is the back | `ck.sleeve` with the armhole in the same order |
| Ragged line at the armhole | sleeve as wide as the hole, folds start at once | sleeve 4-8 percent smaller there, folds fade in over 4 cm |
| Torn edge between two collars | both at the same height | constant distance (5 mm) along the whole band, not only at one end |
| Lower collar crosses the upper panel | mirrored piece not lowered | sink it below the crossing |
| Gap in the middle of the back | halves end exactly at x = 0 | 2 mm overlap |
| Folds jump at the back of a belt | field not periodic | add the field shifted by the full length on both sides |
| Lining outside | piece turned over | automatic (`flip=None`); force it only for odd shapes |
| Diagonal line of a veil in profile | cloth pulled taut | loose fall: `drape(tight=.2)` |
| Pale streaks on dark cloth | white edge light | the kit adds the cloth's own colour |
