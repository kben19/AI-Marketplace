# Building the hair in 3D

Basis: tested on two characters and three further styles in Blender; exports checked as GLB, FBX and VRM files, not in an engine. `fan`, `sweep` and `bun` were used on one character.

## How the kit works

- **Surface:** a smooth dome from the crown to the widest line of the head, straight below it. Locks live on it in degrees round the head and centimetres from the crown, so they follow the head without modelling.
- **Lock:** a lens-shaped strip, closed at the inside, ending in one point. Rows are dense on the dome, at the shoulders and in the point.
- **Texture:** one picture with cells per kind of lock. Every lock takes a whole cell, so its painted edges are its real edges, and the shine lands at one height.
- **Light:** normals are half lock, half smooth head. Only the lock: busy. Only the head: plastic.
- **Under layers** (`under` cell) close crown, forehead and back. They are always in shadow. Give them `saw` or `hem`, never a straight edge.
- **Shoulders:** `fitter` makes one height field from the clothes for all locks, so layers stay in order.
- **Tied hair:** `comb` with `tie` runs from the hairline over the head to the tie; `path` makes the tail. Both take widths in metres.
- **Parted or swept hair:** `fan` spreads locks between two or three guide lines that start at the parting. Small `jit`, `comb_lean` 1 for a swept fringe. A single odd lock is a `sweep`.
- **Bun:** `bun()` gives crescents that start behind the rim and end near the middle. They must reach 2-5 degrees from the axis, or the bun is open in the middle.
- **Dyed tips:** `v_by_z` lets the colour follow the height, so one gradient runs through the whole bun. Separate light locks look like stripes.
- **Shadow on the forehead** is thin geometry of the hair object, so it leaves with the hair when the owner swaps styles.

## Weights

Fringe to the head only. Side locks: two bones each. Back: five chains of four. Physics is set up in the engine.

## Defects and causes

| Seen | Cause | Fix |
|---|---|---|
| Side lock bumpy in the middle | widening for long hair starts there | `flare` .03 to .05 on locks in front of the ear |
| Lock looks chopped although it narrows | a pull or offset not scaled with the taper | scale it with `fw` |
| Long hair pinched near the sleeves | each point pushed on its own | one smooth height field (`fitter`) |
| Pinhole on the crown | locks start 2 mm from the pole | `Crown` layer that starts at the pole |
| Hard flat strip between fringe and forehead | straight lower edge of the under layer | `saw`, and end it behind the slits |
| Dark teeth under short hair | under layer without a real inside | two-sided sheet (done for `under`) |
| Pale flecks on the iris | shadow of the fringe reaches the eye | `zmin` above the upper lash |
| Head too tall and wide | skull top set at the top of the drawn hair | skull 2-3 cm lower than the hair; compare beside the sheet |
| Combed hair crosses the cheek | hairline too low in front of the ear | raise the hairline between 80 and 120 degrees |
