# Eye design

Basis: types and terms are common drawing vocabulary. Proportions were read off six modern examples from the owner (current game and anime faces) and tested here on one head (25 cm high), 7 of the 8 presets in 3D.

## What the shape says

| Type | Reads as | Shape settings | Brow |
|---|---|---|---|
| Round | cute, young, open | narrow and high, `cut_in`/`cut_out` 2.4, large iris; the corners still have an angle | high, short, arched |
| Droopy (tareme) | gentle, sleepy, shy | `tilt` about -.4, `apex` toward the nose, lash tip points down | inner end up |
| Sharp (tsurime) | serious, cool, mature | wide and low, `tilt` +.8, `cut_in`/`cut_out` 1.5, no lower line | low, inner end down |
| Cat | playful, sly, proud | tilted but tall, slit pupil, heavy lash wedge | angled, arched |
| Half-lidded (jitome) | bored, deadpan | `up` about half, `top` .45: the lid cuts the iris straight | low and flat |
| Small iris (sanpaku) | intense, wary | normal opening, iris radius down by a quarter, white below | low, angled |
| Calm, kind | everyday heroine | `tilt` +.4, `cut_out` 1.9 | soft arch |

Corner angles and tilt decide the mood, iris size the age, highlights the energy. Mix freely, but let one feature lead.

## The outline: angles, not ovals

- **Every corner is an angle**, also on round eyes. An outline that leaves the corner vertically looks like a balloon. `cut_*`, `low_*`: 1.5 straight and sharp, 2 soft, 2.5 round; 3 is too round.
- **Upper lid:** highest over the inner half of the iris, then a long, nearly straight run down to the outer corner.
- **Lower lid:** almost flat under the iris (`low` about a third of `up`), rising to the outer corner. It cuts the iris flat.
- **Lower line:** a design choice. Modern default: none or a faint short one, a pale rim instead, and three to five loose lashes on the skin. A full dark lower line looks dated.

## Proportions

- Opening 1.6 to 1.8 times as wide as high; sharp types 2.3, round types 1.35.
- Eye width about .28 of the head width, height about .17. Distance between the eyes .85 to 1.3 eye widths: closer looks childish and cramped.
- Iris about .6 of the opening width, cut by both lids. A gap all round looks startled.
- The face carries the eye: cheeks stay full down to the mouth, then a straight cut to a small chin. An egg-shaped jaw makes good eyes look old-fashioned.

## Layers, back to front

1. **White:** warm off-white, never pure. Cool lilac lid shadow with a drawn edge, a little warm at the corners.
2. **Iris base:** dark at the top, saturated in the middle, light at the bottom. Shift the hue as well: dark and cool to light and warm.
3. **Pattern:** fine dark strokes from the rim inward, light strokes outward from the pupil, then one motif that belongs to the character (facets, petals, rings, stars, glass).
4. **Light pool:** the brightest colour sits at the bottom, opposite the light source.
5. **Pupil:** soft edge, lighter ring below it, faint glow inside. Shapes: round, oval, slit, ring, star.
6. **Lid shadow and sky:** multiply the top third with an uneven edge, then screen a cool colour into it. This is what makes it look wet.
7. **Rim:** dark, thicker at the top, slightly uneven, never black.
8. **Highlights:** one large, one small opposite, at most two sparks. Same side on both eyes.
9. **Upper lash:** a wedge, not a band. Thin at the inner corner, heavy at the outer one, folding round it onto the lower lid. Made of strands with a lighter plane inside. One large point sweeps out near the end, one small one sits over the iris, fine ones leave at the inner corner.
10. **Lower lash:** loose flecks, wide at the root, uneven in length and spacing, a little below the edge.
11. **Eyelid:** the plane between lash and fold is only a breath darker than the skin: measured on the render, at most 10 of 255 steps. More, or more orange, and the lid looks lit or made up, worst when closed. Soft upper edge (`lid.edge`; smaller = harder) and a small light in the middle. Two fine short fold lines, tapering, never one long arc. Wide soft socket shadow, faint flush under the eye.
12. **Brow:** softer than the lash, fades out at the inner end.

## Check list

- At a glance: is the intended personality there without a caption?
- No gap above the iris, unless surprise or sanpaku is meant.
- Do both corners have an angle? Is the lower lid nearly flat?
- Lash heavy outside, light inside; points look grown, not stuck on.
- Iris: at least dark, middle, light and glow; hue changes from top to bottom.
- Lines near skin are red-brown, not black.
- Nothing recognisable from an existing character: shape, iris symbol and colour set together must be our own.
