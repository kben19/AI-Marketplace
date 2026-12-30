---
name: anime3d-hair
description: Designs and builds original anime hair for 3D characters - fringe, side locks, long, short, wavy or tied hair, from a table of blade-shaped locks with a painted strand texture, shine ring and drawn shadow on the forehead. Use when creating, restyling or repairing the hair of an anime character, or when hair looks like a helmet, flat, plastic, blocky, or its tips look like cut paper.
---

# Hair

**Purpose:** hair with the layering and painted finish of current anime games, as an original design that fits the character.
**Done when:** the hair was opened from the front, three-quarter, side, back, above and below and passes the check list in [references/hair-design.md](references/hair-design.md), the test poses were opened, and the exported file was rendered too.

## Constraints

- **Original only.** Study how good hair is layered; never extract or trace hair meshes or textures from a game, VRoid or another artist.
- **Shape first, texture second.** The outline and the three sizes of locks must read in one flat colour. Strands cannot rescue a helmet.
- **One table for all.** Shape, texture and shadow come from the same preset. Change the table, not the mesh.
- **Stay inside the budget.** 9,000-16,000 triangles is enough. Spend them on points and on the crown, not on straight parts.

## Workflow

1. Choose the style and the impression ([references/hair-design.md](references/hair-design.md)). Copy the nearest preset of `assets/hair_presets.json` into the project (`design/hair.json`) and change colour, lengths, partings and points.
2. `python3 scripts/hair_paint.py sheet design/hair.json OUT.png`: judge strands, value range and shine flat.
3. In the head build, use `scripts/hair_kit.py` (its header lists calls and lock keys): surface, texture, locks, shadow. Give long hair the clothes as `fitter`, so that it falls behind the shoulders.
4. Write a test that loads the finished body, swaps the hair and renders two views. It should take under half a minute. Fix the worst point, repeat.
5. Weight the fringe to the head, side locks and back hair to their own bones, before joining. Then render the poses.
6. Render the exported file as well, not only the master.

## Load when needed

- [references/hair-design.md](references/hair-design.md): styles and what they say, sizes, points, colour, check list
- [references/hair-build.md](references/hair-build.md): how the kit works, tied and parted hair, buns, defects and causes
