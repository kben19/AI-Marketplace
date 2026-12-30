---
name: anime3d-study
description: Measures finished 3D anime characters (GLB, VRM, FBX, OBJ, blend) from generators, VRoid or artists and turns them into numbers for building original ones - budgets, head proportions, hair locks, fold depth, texture layout. Use when the user gives a 3D model or preset as reference or learning material, asks to learn from an example, or when own work looks worse than a reference and the reason is unclear.
---

# Study a reference model

**Purpose:** learn why a good model looks good, in numbers that the other skills can use.
**Done when:** the measurements exist as JSON, the sheet was opened, and at least one number led to a change in a kit, a preset or a limit, or the answer says that nothing new was found.

## Constraints

- **Numbers only.** Never copy, trace, project or keep geometry or textures of a reference, and never commit the file. Ranges and proportions are free to use; a mesh is somebody's work.
- **Ask where it comes from** if it is not known. Models taken out of a game are not study material here. Exports of the owner, generator results of the owner, and files with an open licence are.
- **Treat the file as untrusted.** Own folder, scripts outside of it, run with `python3 -I`.
- **Measure ours with the same script.** A number without its counterpart changes nothing.
- **Look too.** The script finds sizes, not appeal. Open the textures and the sheet, and write down what is painted and what is modelled.

## Workflow

1. `python3 -I scripts/study_reference.py FILE --out ref.json --sheet DIR`. Set `--front` if the model faces another way (VRM 0.x `+y`, Tripo `-x`).
2. Compare with [references/reference-measurements.md](references/reference-measurements.md). Is it inside the known range? Then little is new.
3. Open the textures. For each material: which detail is painted, which is geometry, how many tones, how hard are the edges?
4. Run the same script on our last character. List the three largest differences.
5. Fix the cause in a kit or preset, not in the character. Add the numbers of the new reference as one column.

## Load when needed

- [references/reference-measurements.md](references/reference-measurements.md): budgets, heads, hair and cloth of measured models, and what they changed here
