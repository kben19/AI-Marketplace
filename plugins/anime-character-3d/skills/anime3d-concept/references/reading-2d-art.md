# Reading 2D art for 3D

Basis: the measuring steps are standard practice; the default numbers are those of this project's tested head (`Skull.ANIME`).

## Measure

- **Unit = head height:** chin to top of the skull, not the top of the hair. Hair adds roughly 3-8%.
- Heads tall = figure height without hair volume and heels / head height. Stylised game adults are usually 6.5-7.5.
- Eye line, nose tip and mouth as a fraction of head height from the chin. Tested defaults: 0.36, 0.235, 0.13.
- Eye spacing: distance between eye centres / head height. Tested default: 0.29. Eye width about 0.19.
- Take colours from flat lit areas and flat shadow areas as two values. Do not average, do not pick inside gradients or line art.

## What drawings cheat on

| In the drawing | In 3D | Decide in the spec |
|---|---|---|
| Three-quarter view shows both eyes full width | the far eye narrows | which angle is the hero angle |
| Mouth drawn to one side in a side view | centred mouth disappears in profile | accept, or add a side-mouth shape |
| Eyebrows and eyes drawn over the hair | hair covers them | thinner bangs, or an engine shader effect |
| Hair with no visible root | clumps need a parting and a crown | where the parting is |
| Perfect flat face | needs nose, socket and cheek planes for shadows | how strong the planes are |
| Cloth that never collides | layers need gaps | which layer hides which, and delete what is hidden |

## Perspective art

Splash art is posed and foreshortened. Take design facts from it (colours, parts, materials) but not proportions, unless a straight view exists.
