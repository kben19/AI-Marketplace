# Target notes

Basis: file export and re-import tested. Steps inside Unity, VRChat and games are standard practice and not yet tested by this project.

## VRM 1.0

- Always written in T-pose. When comparing with an A-pose master, read `iou_core` and ignore the arms.
- Shape keys named like the VRM presets become expressions; others become custom ones. `smile`, `joy` and `fun` are mapped.
- Our importer shows VRM unlit, so flat shading in the check sheet is expected.
- **Physics:** the skeleton's custom property `springs` (JSON, format in the header of `export_targets.py`) becomes spring bones and colliders. Written and valid, but not yet seen moving in an app.
- **Sheer cloth:** `export_alpha` and `export_alpha_value` on the material. It writes depth, so hair behind a veil may vanish in some apps: look at it there.
- Some apps read only VRM 0.x. Ask which app before promising.

## VRChat

1. Unity project from the VRChat Creator Companion, import the FBX, Rig type Humanoid, check the bone mapping.
2. Assign the toon shader with the lit and shade textures.
3. Add the avatar descriptor, view point between the eyes, visemes from the mouth shapes, eye bones.
4. PhysBones on the chains listed in `character.json`.
5. The rank is the worst single value. PC Good: 70,000 triangles, 8 material slots, 2 skinned meshes, 150 bones, 75 MB textures. Mobile needs its own reduced version: 15,000 triangles and 2 materials for Medium.

## Game mods

- Read the mod project's own rules first. For the owner's Victoria 3 mod they are in its workshop folder, and win over this file.
- Export parts separately with a shared origin and the game's bone names (`export_parts.py`). Rename in the export copy only.

## Import faults

| Symptom | Cause |
|---|---|
| White or missing texture | mesh without a UV set, or image not packed |
| 100 times too large or small | FBX unit setting in the engine |
| Inside-out parts | flipped normals: recalculate in the master |
| Double, dark shell | an outline modifier was exported as geometry |
| Expressions missing | a modifier was applied after the shape keys, or the parts were joined without them |
