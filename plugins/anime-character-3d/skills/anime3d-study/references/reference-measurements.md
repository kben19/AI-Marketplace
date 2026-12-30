# Measured references

Basis: measured with `study_reference.py` in Dec 2026 on five files. Budgets of commercial games are published statements, not measurements. No geometry or texture of these models is kept.

Files: T = modular character from Tripo3D, the owner's export. V1 to V3 = VRoid samples under CC0 (base female, long hair sample, Sendagaya Shino). Own = butterfly_veil v004.

## Budgets

| | T | V1 | V2 | V3 | Own |
|---|---|---|---|---|---|
| Triangles | 60.7k | 14.8k | 27.1k | 31.2k | 66.4k |
| Materials | 6 | 15 | 14 | 17 | 12 |
| Largest texture | 4096 | 2048 | 2048 | 2048 | 4096 |
| Hair triangles | 16.0k | - | 12.3k | 16.8k | 13.7k |
| Face skin triangles | - | 1.35k | 1.35k | 1.34k | 6.7k with ears |

Arknights Endfield: 80-100k polygons per character on PC, 40-50k on mobile (automaton-media.com, Nov 2025). No official number was found for Zenless Zone Zero or Wuthering Waves: say so instead of quoting one.

## Head

Width and depth in head heights (chin 0, crown 1), skull without hair. Heads tall: T 7.1, V 6.6 to 6.9.

| Height | .05 | .10 | .18 | .28 ears | .40 ears | .52 | .64 | .76 | .87 | .95 |
|---|---|---|---|---|---|---|---|---|---|---|
| T width | .39 | .52 | .62 | .85 | .92 | .85 | .85 | .79 | .65 | .43 |
| V width | .29 | .38 | .54 | .84 | .88 | .77 | .79 | .74 | .63 | .42 |
| T depth | .62 | .68 | .75 | .88 | .86 | .94 | .96 | .89 | .72 | .48 |
| V depth | .54 | .58 | .69 | .77 | .81 | .87 | .88 | .83 | .68 | .46 |

The widest part above the ears is about .8 of the head height. The first kit skull had .67: hair on it looked thin or needed too much distance. `head_build.WIDE` corrects this.

## Hair

| | T | V2 | V3 | Own |
|---|---|---|---|---|
| Separate locks | 18, fused | 101 | 49 | 82 |
| Relief of the surface above the chin, percent of radius | 6.5-12 | 9-27 | 4-12 | 6-11 |
| Notches round the head at mid height | 21 | 25 | 42 | 24 |
| Thickness / width of a lock (middle value) | .28 | .31 | .45 | .32 |
| Points per lock (middle value) | 105 | 56 | 184 | 103 |

A lock is a thick lens, not a flat strip. In these files no hair is below 4 percent relief.

## Painted or modelled

- VRoid cloth is almost plain geometry. Folds, seams, thickness and the darkening at edges are in the texture, violet on white cloth.
- The generator puts folds in the mesh and uses 4096 px textures. Use it for proportions and big folds; as a texture for toon shading check first for baked-in light.
- Consequence here: big folds in the mesh, sharp folds in the picture, both from the same height field (`anime3d-cloth`).
