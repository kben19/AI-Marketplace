# Building the face

Basis: tested on two characters and with 6 presets on the same head, in Blender and in the exported GLB and VRM. Not tested in a game engine.

## How the 3D eye works

- The head has real openings. Rings of points follow the eye outline, so lids close cleanly.
- Behind the skin: highlight .13 cm, iris .22 cm (a shallow bowl), white .36 cm. The depth makes the eye look alive from the side. More than about .5 cm shows a dark wall in three-quarter view.
- Lashes stand up to .25 cm off the skin, so they also exist in profile.
- The outer lash wedge is two strips: one on the upper lid, one tucked behind it that follows the lower lid.
- The iris hangs on the eye bone and is a full disc: the lid hides what should not show.
- The face picture is projected from the front and fades to plain skin before the side of the head.

## Whole head

`head_build.Head` takes chin and crown height. `rows=SOFT` is young and round, `rows=SLIM` adult with the wider cranium of measured models. Crown means the skull, not the hair: subtract 2-3 cm from the top of the drawing.

## Expressions

- Everything on the lid moves with `Face.lid`. Add or tune one in `EXPR`; `drop`, `tilt` and `low` keep the lid's arch.
- Closed eyes are a line, not a squeezed eye: hanging for blink, arched for a smile.
- For closed lids the skin stretches only below the fold (falloff .15). Wider, and the fold bends. The strip hidden under the lashes becomes the closed lid: it is painted light on purpose.
- Lash tips keep part of their own direction, otherwise the wing curls into a hook.

## Usual failures

| Looks wrong | Cause | Fix |
|---|---|---|
| Startled stare | iris fully visible, lid too high | lower `up`, raise `gaze.y` |
| Black thread round the opening | outline shell follows the hole | `OutlineMask` |
| Skin round the eye missing | shell thickness 0, two surfaces in one place | `thickness_vertex_group` .12 |
| Skin shows through a lash piece | flat faces under a curved skin | 3 rows, more distance from the skin |
| Lash tip far too long when the head turns | the side of the head stretches it | `tail` at most about .6 |
| Pink patch on a closed lid | skin and inner wall share points, normals turn | separate points for the wall |
| Streaks on the side of the head | front picture reaches surfaces that turn away | earlier fade, plain skin for faces behind |
| Faceted nose or chin | too few rows and columns in front | denser columns in front, more rows at nose and chin |
| Good eyes, still cheap | hair or bangs below the level of the face | improve the hair next |

White, lashes and brow share one picture (`EyeParts`), so the face needs three textured materials plus the mouth.
