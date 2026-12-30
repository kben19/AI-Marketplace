---
name: anime3d-cloth
description: Designs and builds original clothes for 3D anime characters - kimono, robes, coats, skirts, pleats, wide sleeves, bows, belts, veils and sheer cloth - as pattern pieces with modelled folds and matching painted fold, seam and motif textures in one atlas. Use when creating, restyling or repairing an outfit, or when cloth looks flat, empty, plastic, like tubes, or its folds look noisy.
---

# Cloth

**Purpose:** clothes that look drawn: few clear folds with a cause, dark seams, thick edges, rich small motifs.
**Done when:** the outfit was compared with the drawing from three sides (`../anime3d-qa/scripts/beside_ref.py`), looked at up close at every join, survived the pose sheet with arms up and seated, and passes the list in [references/cloth-design.md](references/cloth-design.md).

## Constraints

- **One fold field per piece.** The same function moves the mesh, bends the normals and is painted. Separate folds in mesh and picture fight each other.
- **Every fold has a cause:** a place where cloth is held, pulled, pressed or hangs. No cause, no fold.
- **Pattern pieces, not tubes.** A top is one surface from the front waist over the shoulder to the back waist. The sleeve starts on its armhole.
- **Real centimetres.** The size given to a piece decides the density of its picture. Wrong sizes stretch motifs.
- **Original motifs.** Paint them with the kit. Never take patterns or textures from a game or another artist.
- **Measure the drawing first.** Convert its pixels to metres once and read all heights from it. Guessing cost two rounds on the first outfit.

## Workflow

1. Read heights and half widths of every garment from the sheet; note them in the build file.
2. List the pieces from the body outward, with layer distance and what holds each one ([references/cloth-design.md](references/cloth-design.md)).
3. Copy the structure of `scripts/example_robe.py`. Surfaces first, without folds: fix the outline beside the drawing.
4. Add fold fields, then paint motifs, hems and bands. Judge a tile alone with `python3 scripts/cloth_paint.py demo OUT.png`.
5. `finish()` measures how open each point is on the finished scene and packs the atlas. Work at 1024 to 2048 px in a separate texture folder, deliver at 4096.
6. Close-ups at armhole, collar, belt and hem. Then weights and poses: loose cloth needs its own weights (`../anime3d-rigging/references/deformation.md`).

## Load when needed

- [references/cloth-design.md](references/cloth-design.md): fold types, values, layers, check list
- [references/cloth-build.md](references/cloth-build.md): how the kit works, sheer cloth, defects and causes
