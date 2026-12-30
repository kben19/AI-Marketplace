---
name: anime3d-export
description: Exports rigged 3D anime characters from a master .blend to GLB, FBX and VRM, and prepares them for VRChat, Unity, Unreal, VTuber apps and game mods with checked budgets. Use when a character has to be delivered, converted, optimised for a platform, or when an exported file looks or behaves wrong.
---

# Export

**Purpose:** one master, many targets, no hand edits in between.
**Done when:** each target's file passes `inspect_model.py --target <target>`, was re-imported and looked at (G6), and the owner knows what is left to do on their side.

## Constraints

- **Exports are disposable, the master is not.** A defect in an export is fixed in the master or in the script.
- **Check the exported file, not the master.** Problems appear in conversion.
- **"Valid" and "works in the engine" are different claims.** Only say what was tested. Unity, VRChat and in-game tests need the owner's PC.
- **Reduce per target in a copy.** Never lower the master's quality to meet a budget.
- **Metres, Z up in Blender, facing -Y.** The exporters convert axes.

## Workflow

1. Read `targets` in `character.json`; budgets are in `../anime3d-qa/assets/targets.json`.
2. Over budget: materials with `../anime3d-surface/scripts/palette_atlas.py`, meshes with `--meshes`, triangles by deleting hidden faces first, then fewer hair and hem segments in the build script. Decimate last, and never on the face.
3. `python3 scripts/export_targets.py MASTER.blend --out exports/ --name <id> --formats glb,fbx,vrm --meshes 2 --author "<owner>"`
4. Modular parts: `python3 scripts/export_parts.py MASTER.blend PARTS.json exports/parts/` writes each part alone, with the same origin and skeleton.
5. Format errors must be 0. The warnings `NODE_SKINNED_MESH_NON_ROOT` and `MULTIPLE_EXTENSIONS` are known and harmless.
6. Run `inspect_model.py` on each file with its target, and `render_sheet.py --sheets turnaround,expressions,poses`. Open them beside the master's sheets.
7. Tell the owner, per file: passed, not tested, and their next step.

## Which file

| Use | File | Left for the owner |
|---|---|---|
| Web, Godot, general | GLB | engine shader |
| Unity, Unreal | FBX | humanoid setup, toon shader |
| VTuber and VRM apps | VRM 1.0 | load test in the app |
| VRChat | FBX into Unity | SDK, shader, PhysBones, visemes, upload |
| Game mod | FBX or GLB, parts separate (no `--meshes`) | the mod project's own converter and rules |

## Load when needed

- [references/targets.md](references/targets.md): VRChat steps, VRM details and physics, sheer cloth, mods, common import faults
