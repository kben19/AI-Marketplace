# anime-character-3d

Original 3D anime characters, from 2D art to checked GLB, FBX and VRM files. Runs without a GPU, in the cloud or on a PC.

| Skill | Job |
|---|---|
| `anime3d-pipeline` | entry point: stages, owner gates, saved state, briefs for fresh agents |
| `anime3d-concept` | 2D art to `character.json` |
| `anime3d-modeling` | body, hands, ornaments, mock-ups; the `anime3d_kit.py` building blocks |
| `anime3d-face` | eye types, painted irises, recessed 3D eyes, lids, face painting |
| `anime3d-hair` | hair from a table of locks, strand texture, shine, tied hair |
| `anime3d-cloth` | clothes as pattern pieces: modelled and painted folds, motifs, sheer cloth |
| `anime3d-surface` | toon shading, textures, material budget |
| `anime3d-rigging` | skeleton, weights, expressions, physics bones |
| `anime3d-export` | GLB, FBX, VRM per target |
| `anime3d-qa` | technical checks, review sheets, reference comparison, rubric |
| `anime3d-study` | measures finished 3D models and presets, so that our own get better |
| `anime3d-improve` | lessons, case cards, evals, trimming |

A working session loads two: the pipeline and the current stage.

## Start

```
python3 skills/anime3d-pipeline/scripts/setup_env.py
```

Then ask: "Start a new character from this drawing", with the image and your project folder.

## Known limits (0.2)

- The look is that of a good VRoid-class model with richer clothes, not yet of a hero character in a current big anime game. The largest gaps: hand-drawn quality of motifs and hair strands, expressions, and an engine shader.
- Eyes, faces and hair were tested on two full characters, cloth on one outfit. A VRoid base, or a generated or artist-made mesh with cleanup here, stays the other route for hero characters. That route is written down but not yet tested.
- No tested fix yet for short skirts when seated. Physics chains are written into the VRM but were never seen moving.
- Nothing has been tested inside Unity, VRChat or a game.
- Quick evals pass, but show no clear gain over the bare model yet. The Blender evals and all cases for cloth and study have not been run. See [evals/RESULTS.md](evals/RESULTS.md).
