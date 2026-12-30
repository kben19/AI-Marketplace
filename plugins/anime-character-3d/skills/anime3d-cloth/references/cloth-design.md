# Designing the cloth

Basis: one full outfit (kimono, hakama, obi, bow, veil) built and compared with its sheet; fold types from the owner's painting and from VRoid textures. Other garment types follow the same rules but are untested here.

## Folds by cause

| Cause | Kit call | Looks like | Where |
|---|---|---|---|
| Hangs from a line | `hang` | long folds that open toward the hem | skirts, coat hems, bow tails, sleeves |
| Pulled between two points | `pull` | curved ridge, sharp on one side, fading out | armpit to chest, elbow, knot to loop |
| Held and gathered | `gather` | short tucks that die after 4-9 cm | above and below a belt, cuffs |
| Folded on purpose | `pleats` | flat panels with hard steps | hakama, school skirts |

- Three sizes: one or two large folds, a few middle ones, small ones only at the held edge. Even spacing looks like corrugated iron.
- Leave empty cloth. On a white chest two folds from each armpit are enough. More looked like dirt.
- Fold depth: 1.5-1.7 cm for hanging cloth, .3-.8 for pulls, 1.3-1.5 for pleats.

## Values

- White cloth is lit nearly white, its folds are violet (`a9aed6` on `faf9ff`), its shadow is tinted (`cfd1e8`), never grey.
- Dark cloth needs light ridges as well as dark valleys, or folds vanish. Its edge light uses the cloth's own colour.
- Long pieces get a gradient toward the hem.
- Every hem: a dark line, then a thin light line. Trims are bands in a second colour.
- Motifs are 25-40 percent lighter than the cloth, denser toward the hem, and leave the held end empty. Leaves: small, with side twigs; one stem with even pairs looks like a fern.

## Layers

| From inside to outside | Distance |
|---|---|
| Body to tight cloth | 3-5 mm |
| Belt over top, sash over belt | 3-6 mm each |
| Overlapping panels (wrap, collar) | 3-5 mm, and the lower one sinks below the crossing |
| Coat, over-skirt | 10-20 mm, more at the hem |

## Check list

- Same outline as the drawing in front, back and side; belts at the same height.
- No light gap, spike or double edge at armhole, collar crossing, belt edge, middle of the back.
- Open edges are thick; the inside has its own darker lining.
- A fold can be explained by pointing to what holds it.
- Motifs have the same size on neighbouring pieces, and no visible mirror line.
- Readable at 400 px height: large light and dark areas still separate the garments.
