# anime-character-3d

Original 3D anime characters, from 2D art to checked GLB, FBX and VRM files. Runs without a GPU, in the cloud or on a PC.

| Skill | Job |
|---|---|
| `anime3d-pipeline` | entry point: stages, owner gates, saved state, briefs for fresh agents |
| `anime3d-concept` | 2D art to `character.json` |
| `anime3d-modeling` | face, hair, body, clothing; the `anime3d_kit.py` building blocks |
| `anime3d-face` | eye types, painted irises, recessed 3D eyes, lids, face painting |
| `anime3d-hair` | hair from a table of locks, strand texture, shine, tied hair |
| `anime3d-surface` | toon shading, textures, material budget |
| `anime3d-rigging` | skeleton, weights, expressions, physics bones |
| `anime3d-export` | GLB, FBX, VRM per target |
| `anime3d-qa` | technical checks, review sheets, reference comparison, rubric |
| `anime3d-improve` | lessons, case cards, evals, trimming |

A working session loads two: the pipeline and the current stage.

## Start

```
python3 skills/anime3d-pipeline/scripts/setup_env.py
```

Then ask: "Start a new character from this drawing", with the image and your project folder.

## Known limits (0.1)

- Eyes, faces and hair have their own skills now (`anime3d-face`, `anime3d-hair`), each tested on one full character. A VRoid base, or a generated or artist-made mesh with cleanup here, stays the other route for hero characters. That route is written down but not yet tested.
- No tested fix yet for short skirts when seated.
- Nothing has been tested inside Unity, VRChat or a game.
- Quick evals pass, but show no clear gain over the bare model yet. The Blender evals have not been run. See [evals/RESULTS.md](evals/RESULTS.md).
