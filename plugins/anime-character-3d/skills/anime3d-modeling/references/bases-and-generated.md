# Starting from VRoid or a generated mesh

Basis: provisional. Three VRoid files and one Tripo character were measured (`anime3d-study`), but no character was built on such a base yet. Record what happens on first use.

## VRoid base

- Runs only on the owner's PC. Ask for a VRM export with the hair removed or minimal, at the highest polygon setting.
- Licence: VRoid's guidelines allow selling and editing exported models, unless an item carries its own terms. Note the source of each preset in `character.json`.
- Load it with `render_sheet.py` and `inspect_model.py` first, to get true proportions and bone names. The helpers recognise `J_Bip_*` names.
- Keep its face topology and shape keys. Move vertices only; adding or deleting them destroys the expressions.
- Push away from the default look early: eye outline, jaw, nose and proportions. Otherwise every character looks like VRoid.

## Generated mesh (Tripo, Meshy, Rodin and similar)

Treat it as a **sculpt to build over**, not as the final mesh.

1. Input: one clean view per side, neutral A-pose, plain background, no props. Generate hair, outfit and body separately if possible.
2. Commercial use usually needs a paid plan. The owner runs the generator and records the licence.
3. Align and scale it to the character's skeleton. Reject it if the silhouette is wrong: do not repair a bad generation, make another.
4. Hair and hard parts: separate, delete inner faces, remesh to quads, reduce to budget.
5. Face: rebuild a clean grid over it (see the topology notes in head-face.md), project the points on its surface, relax, mirror. Keep eyes and mouth from the kit.
6. Its texture is a colour guide only. Baked-in light ruins toon shading.
