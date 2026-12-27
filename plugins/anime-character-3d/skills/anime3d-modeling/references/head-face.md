# Head and face

Basis: sizes and decal method tested in this project; loops and shading advice are standard practice.

## Shape

- Start from `k.Skull`. Change `Skull.ANIME` rows to fit the art: cheek width sits at t .28-.40, the jaw at .10-.18, the chin at 0-.04.
- The appealing range is narrow. Move one value at a time by 2-4% and compare front, three-quarter and below.
- Profile: forehead, nose tip, lips and chin form a shallow zigzag. A straight line from nose to chin looks flat from three-quarter. Too much brow or lip looks realistic and older.
- The three-quarter view decides whether the face is good. Check the far cheek line: one smooth curve from brow to chin.

## Eyes

- Finished characters: use the `anime3d-face` skill. Strips laid on the face (`k.decal`) are for blockouts only: they look like stickers up close.
- The upper lash carries the character: thickest above the outer third, tapering inward, with a small wing. The lower lash is a short outer stroke.
- Iris taller than wide, top cut by the upper lid, bottom just touching the lower lid. A gap all round looks startled.
- Highlights are painted in the texture, the same side on both eyes: mirror the shape, not the highlight.
- For eye tracking, the iris needs its own mesh or UV area. Decide that before texturing.

## Mouth

- A small, thin line reads best closed. Give it slight curvature so that neutral is not grim.
- An open mouth needs an interior (dark cavity, tongue, upper teeth strip). A flat coloured shape is acceptable for blockout only.

## Topology when the face must deform as a mesh

- Closed loops around each eye and the mouth, quads only, no pole on the lid or lip edge.
- At least 3 loops between eye and brow, 4 around the lips.
- Mirror by construction: build one half, copy with x negated.

## Usual failures

| Looks wrong | Usual cause |
|---|---|
| Older than intended | eyes too high, chin too long, nose or lip relief too strong |
| Mannequin stare | iris fully visible, brows flat, lash even in thickness |
| Alien from three-quarter | eyes too far round the side of the head, no socket |
| Dirty shadows on the face | shading, not geometry: see anime3d-surface |
