# Hair

Basis: failures below were seen in this project's tests. This page is the quick version for mock-ups with `k.strand` and `k.scalp`. For a finished character use the `anime3d-hair` skill: same rules, with painted strands and finer points.

## Build order

1. **Scalp layer** (`k.scalp`). Always. Clumps alone leave the crown open.
2. **Parting and crown point.** All roots start there, following the drawing.
3. **Large clumps, 5-9 in all,** that define the outline: bangs, sides, back mass, tail.
4. **Medium clumps** that split the large ones and overlap them by a third.
5. **Small strays, 5-10,** that break the outline: tips flicking out, one or two crossing strands.

## Rules that prevent the helmet look

- Vary width in three sizes, about 1 : 0.6 : 0.25. Equal widths read as a helmet or a pumpkin.
- Vary length and end height. No two neighbours end level.
- Lift the hair off the skull 3-6% of head height at the crown and more at the back. Tight hair looks painted on.
- The outline must have at least 3 clear notches from the front and from the side.
- Leave dark gaps between large clumps. Depth comes from layers, not from surface detail.
- Bangs: curve them away from the forehead and let them fall back to it. The tips point slightly inward.

## Paths

- Use `k.flow` for anything passing the jaw: it keeps the skull's width instead of following the jaw inward.
- Long hair falls from the widest point of the back of the head, not from the neck.
- Tied hair needs a visible tie, tension lines toward it, and volume right after it.

## Checks

Sheets `face` (from above, back) and `clay`. In clay, without colour, can you still see separate clumps and a parting?

## From a generated or artist mesh

See bases-and-generated.md. Generators tend to fuse hair with the scalp and shoulders; ask for the hair alone, or generate on a bald copy of this character's head.
