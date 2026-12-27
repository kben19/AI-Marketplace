# Textures and UVs

Basis: eye texture drawn from code was tested. Sizes are this project's defaults.

| Map | Size |
|---|---|
| Eyes | 1024 |
| Face | 2048 |
| Hair | 1024-2048 |
| Body and clothing | 2048 (hero: 4096) |
| Mobile, all in one | 1024-2048 |

## UV rules

- Seams at real seams, under hair, inside limbs. None across the face front.
- Straighten strips: hair clumps, belts, hems. Straight UVs make shine bands and trims easy.
- Mirror left and right only if no text, logo or asymmetric wear is on them.
- Pixel density: face 2 times the body, hands 1.5 times. 8 px padding at 2048.
- Keep one UV set called `UVMap` on every mesh, or joined exports can reference a missing set.

## Drawing textures from code

- cairo (`pip install cairocffi`) gives clean vector shapes: iris rings, highlights, trims, stitching, emblems.
- Eye recipe that worked: off-white base, soft shadow under the upper lid, dark iris rim, vertical gradient dark to bright, fine radial lines at the bottom, dark pupil, coloured glow at the lower edge, one large and one small highlight.
- Painterly work (skin gradients, fabric) from code looks mechanical. Use soft masks, or let the owner supply painted or generated texture art, then clean it up.
- Never copy textures, logos or patterns from existing games.
