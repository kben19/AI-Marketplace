# Environments

Basis: tested in Claude's cloud workspace, Dec 2026 (2 CPU, 7 GB RAM, no GPU, Python 3.13, bpy 5.3.1, VRM add-on 4.10.8).

| Task | Cloud | Owner's PC |
|---|---|---|
| Modelling, rigging, sheets, GLB/FBX/VRM export | yes | yes (`blender -b -P script.py -- args`, or `pip install bpy`) |
| VRoid Studio | no (Windows or Mac app); VRM files exported from it can be measured with anime3d-study | yes |
| AI 3D generators (Tripo, Meshy, Rodin) | only if the owner allows the site in Settings > Capabilities, or attaches the file | yes, on their site |
| Unity, VRChat upload, in-game mod test | no | yes |

## Traps

- **Renderer:** use Cycles on the CPU. EEVEE works without a GPU but took about 50 times longer for the same frame.
- **VRM add-on:** it must sit in Blender's add-ons folder and be enabled with `addon_utils`. Importing it and calling `register()` gives "No add-on preferences" on export. `setup_env.py` does it right.
- **bpy is tied to the Python version.** If pip finds no `bpy`, change the Python version, not the script.
- **Draco and MeshOptimizer errors** on GLB export are harmless: compression is off.
- **Never ask for or store API keys** in chat, skills or character folders.
- **Large files:** `.blend`, textures and exports belong in the character workspace with Git LFS, not in the skills repo.
