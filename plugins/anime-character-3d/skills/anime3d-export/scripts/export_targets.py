#!/usr/bin/env python3
"""Export a character from its master .blend. The master is never modified.

  python3 export_targets.py MASTER.blend --out DIR --formats glb,fbx,vrm --name my_char [--author NAME] [--meshes 1|2|3]

Before export: outline shells are removed (engines draw their own), other modifiers are applied,
toon materials become plain ones the formats can carry. Per material, set these custom properties
in the master to control the result: export_color "rrggbb", export_shade "rrggbb", export_outline
(metres, VRM only), export_texture / export_shade_texture (image names), export_alpha "BLEND"
(sheer cloth) with export_alpha_value 0..1, or without a value to use the picture's own alpha. Without them the script uses the first image texture or the lit ramp colour.
--meshes joins parts by their "group" property: 3 = Face, Hair, Body; 2 = Face, Body; 1 = all.
Leave it out to keep every part separate (modular mods). With --meshes, plain colours without a picture
are packed into one small palette picture, so sandals, mouth lines and metal cost one material.
VRM physics: the skeleton's custom property "springs" (JSON) becomes spring bones and colliders:
  {"colliders": [{"bone": "hips", "from": [x, y, z], "to": [x, y, z], "radius": m}], points in the master's space
   "chains": [{"bones": ["skirt0_1", ...], "stiffness": 1, "gravity": .2, "drag": .4, "radius": .02}]}
VRM: humanoid bones are mapped automatically; shape keys named like VRM presets become expressions.
"""
import argparse, json, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "anime3d-qa", "scripts"))
import bpy, addon_utils
import a3d_io as io
ap = argparse.ArgumentParser(); ap.add_argument("master"); ap.add_argument("--out", required=True); ap.add_argument("--formats", default="glb,fbx,vrm"); ap.add_argument("--name", required=True)
ap.add_argument("--author", default="unknown"); ap.add_argument("--meshes", type=int, choices=[1, 2, 3]); a = ap.parse_args(io.argv()); fm = a.formats.split(",")
if set(fm) - {"glb", "fbx", "vrm"}: sys.exit("ERROR: formats are glb, fbx, vrm")
if "vrm" in fm and not addon_utils.enable("io_scene_vrm", default_set=True): sys.exit("ERROR: VRM add-on missing. Run anime3d-pipeline/scripts/setup_env.py")
meshes, arm = io.load(a.master)
if "vrm" in fm:
    addon_utils.enable("io_scene_vrm", default_set=True)
    if not arm: sys.exit("ERROR: VRM needs a skeleton")
os.makedirs(a.out, exist_ok=True)
def lin(h): c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1.0,)

ctx = bpy.context
for o in list(ctx.scene.objects):
    if o.type in ("MESH", "CAMERA", "LIGHT") and o not in meshes: bpy.data.objects.remove(o)
for o in meshes:
    ctx.view_layer.objects.active = o; outl = [m for m in o.modifiers if io.is_outline(m)]; off = {m.material_offset for m in outl}
    for m in outl: o.modifiers.remove(m)
    for m in list(o.modifiers):
        if m.type == "ARMATURE": continue
        if o.data.shape_keys: sys.exit(f"ERROR: {o.name} has shape keys and a live {m.type} modifier. Apply the modifier in the master before making shape keys.")
        bpy.ops.object.modifier_apply(modifier=m.name)
    used = {p.material_index for p in o.data.polygons}                       # drop slots no face uses (outline slots)
    for i in reversed(range(len(o.data.materials))):
        if i not in used and len(o.data.materials) > 1: o.data.materials.pop(index=i)
notes = []; done = {}
for o in meshes:
    for sl in o.material_slots:
        m = sl.material
        if not m or m.name in done: continue
        nt = m.node_tree; img = bpy.data.images.get(m.get("export_texture", "")) or next((n.image for n in nt.nodes if n.type == "TEX_IMAGE" and n.image), None); ramp = next((n for n in nt.nodes if n.type == "VALTORGB"), None); pb = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        el = sorted(ramp.color_ramp.elements, key=lambda e: e.position) if ramp else None
        col = lin(m["export_color"]) if "export_color" in m else tuple(el[1].color) if el and len(el) > 1 else tuple(pb.inputs["Base Color"].default_value) if pb else (1, 1, 1, 1)
        shade = lin(m["export_shade"]) if "export_shade" in m else tuple(el[0].color) if el else tuple(x * .75 for x in col[:3]) + (1,)
        if not (pb or ramp or img or "export_color" in m): notes.append(f"{m.name}: no colour found, exported white")
        nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(b.outputs[0], out.inputs[0])
        b.inputs["Base Color"].default_value = (1, 1, 1, 1) if img else col; b.inputs["Roughness"].default_value = .9
        if img: t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.links.new(t.outputs[0], b.inputs["Base Color"])
        if m.get("export_alpha"):
            if "export_alpha_value" in m: b.inputs["Alpha"].default_value = float(m["export_alpha_value"])
            elif img: nt.links.new(t.outputs[1], b.inputs["Alpha"])
        done[m.name] = (m, img, col, shade, float(m.get("export_outline", .0012)))
def palette():
    """All flat materials -> one picture with a swatch each. Two materials at most: with and without an outline."""
    import numpy as np
    flat = [n for n, (m, img, *_ ) in done.items() if img is None and not m.get("export_alpha")]
    if len(flat) < 2: return
    c = 8; N = len(flat); pics = []
    for w, tag in ((2, ""), (3, "_shade")):
        px = np.ones((c, c * N, 4), np.float32)
        for i, n in enumerate(flat): v = np.array(done[n][w][:3]); px[:, i * c:(i + 1) * c, :3] = np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
        im = bpy.data.images.new("palette" + tag, c * N, c); im.pixels.foreach_set(px.ravel()); im.pack(); pics.append(im)
    new = {}
    for ln in (True, False):
        l = [n for n in flat if (done[n][4] > 0) == ln]
        if not l: continue
        m = bpy.data.materials.new("Palette" if ln else "PaletteNoLine"); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .9; t = nt.nodes.new("ShaderNodeTexImage"); t.image = pics[0]; t.interpolation = "Closest"; nt.links.new(t.outputs[0], b.inputs["Base Color"]); m["export_shade_texture"] = pics[1].name
        for n in l: new[n] = m
        done[m.name] = (m, pics[0], (1, 1, 1, 1), (1, 1, 1, 1), max(done[n][4] for n in l))
    for o in meshes:
        me = o.data; ns = [m.name if m else "" for m in me.materials]
        if not set(ns) & set(new): continue
        uv = (me.uv_layers or [me.uv_layers.new(name="UVMap")])[0]
        for p in me.polygons:
            n = ns[p.material_index]
            if n in new:
                for li in p.loop_indices: uv.data[li].uv = ((flat.index(n) + .5) / N, .5)
        for i, n in enumerate(ns):
            if n in new: me.materials[i] = new[n]
    for n in flat: done.pop(n)
    notes.append(f"{N} flat colours packed into one palette picture")
if a.meshes:
    palette(); g = {}
    for o in meshes:
        # a joined mesh whose first part had no UVs exports a texture with texCoord -1, which is an invalid file
        if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
        n = str(o.get("group", "Body")); g.setdefault("Character" if a.meshes == 1 else "Body" if a.meshes == 2 and n != "Face" else n, []).append(o)
    meshes = []
    for n, os_ in g.items():
        os_.sort(key=lambda o: o.data.shape_keys is None); bpy.ops.object.select_all(action="DESELECT")
        for o in os_: o.select_set(True)
        ctx.view_layer.objects.active = os_[0]
        if len(os_) > 1: bpy.ops.object.join()
        os_[0].name = n; os_[0].data.name = n; meshes.append(os_[0]); me = os_[0].data; names = [m.name if m else "" for m in me.materials]; first = {}
        for i, x in enumerate(names): first.setdefault(x, i)
        idx = [first[names[p.material_index]] for p in me.polygons]; me.polygons.foreach_set("material_index", idx)
        for i in reversed(range(len(names))):
            if i not in set(idx): me.materials.pop(index=i)
if arm: arm.data.pose_position = "POSE"; [setattr(p, "matrix_basis", p.matrix_basis.Identity(4)) for p in arm.pose.bones]
bpy.ops.object.select_all(action="SELECT"); base = os.path.join(os.path.abspath(a.out), a.name); made = []
if "glb" in fm: bpy.ops.export_scene.gltf(filepath=base + ".glb", export_format="GLB"); made.append(base + ".glb")
if "fbx" in fm: bpy.ops.export_scene.fbx(filepath=base + ".fbx", add_leaf_bones=False, path_mode="COPY", embed_textures=True); made.append(base + ".fbx")
if "vrm" in fm:
    ext = arm.data.vrm_addon_extension; ext.spec_version = "1.0"; v = ext.vrm1; v.meta.vrm_name = a.name; v.meta.authors.clear(); v.meta.authors.add().value = a.author
    import re
    hb = v.humanoid.human_bones
    for k, n in io.humanoid_map(arm).items():
        attr = re.sub("([A-Z])", lambda m: "_" + m.group(1).lower(), k)
        if hasattr(hb, attr): getattr(hb, attr).node.bone_name = n
    AL = {"smile": "happy", "joy": "happy", "sorrow": "sad", "fun": "relaxed", "blink_l": "blink_left", "blink_r": "blink_right", "a": "aa", "i": "ih", "u": "ou", "e": "ee", "o": "oh"}; bound = []
    for o in meshes:
        for k in (o.data.shape_keys.key_blocks[1:] if o.data.shape_keys else []):
            n = AL.get(k.name.lower(), k.name.lower()); ex = getattr(v.expressions.preset, n, None)
            if ex is None: ex = v.expressions.custom.add(); ex.custom_name = k.name
            b = ex.morph_target_binds.add(); b.node.mesh_object_name = o.name; b.index = k.name; b.weight = 1; bound.append(n)
    for m, img, col, sh, ow in done.values():
        t = m.vrm_addon_extension.mtoon1; t.enabled = True; x = t.extensions.vrmc_materials_mtoon
        t.pbr_metallic_roughness.base_color_factor = (1, 1, 1, 1) if img else col
        if m.get("export_alpha"): t.alpha_mode = "BLEND"; x.transparent_with_z_write = True; t.double_sided = True; f_ = list(t.pbr_metallic_roughness.base_color_factor); f_[3] = float(m.get("export_alpha_value", 1)); t.pbr_metallic_roughness.base_color_factor = f_
        if img: t.pbr_metallic_roughness.base_color_texture.index.source = img; x.shade_multiply_texture.index.source = bpy.data.images.get(m.get("export_shade_texture", "")) or img
        x.shade_color_factor = (1, 1, 1) if img else sh[:3]; x.shading_toony_factor = .95; x.outline_width_mode = "worldCoordinates" if ow > 0 else "none"; x.outline_width_factor = ow; x.outline_color_factor = lin("2a1c2c")[:3]
    if "springs" in arm:
        from mathutils import Vector
        q = json.loads(arm["springs"]); sb = ext.spring_bone1; inv = arm.matrix_world.inverted()
        for i, c in enumerate(q.get("colliders", [])):
            b = arm.data.bones[c["bone"]]; m_ = b.matrix_local.inverted(); s_ = sb.colliders.add(); s_.node.bone_name = c["bone"]; s_.shape_type = "Capsule" if "to" in c else "Sphere"; sh_ = s_.shape.capsule if "to" in c else s_.shape.sphere; sh_.offset = m_ @ (inv @ Vector(c["from"])); sh_.radius = c["radius"]
            if "to" in c: sh_.tail = m_ @ (inv @ Vector(c["to"]))
        g_ = None
        if q.get("colliders"): g_ = sb.collider_groups.add(); g_.vrm_name = "Body"; [setattr(g_.colliders.add(), "collider_name", c.name) for c in sb.colliders]
        for c in q.get("chains", []):
            s_ = sb.springs.add(); s_.vrm_name = c["bones"][0]
            for n in c["bones"]: j = s_.joints.add(); j.node.bone_name = n; j.stiffness, j.gravity_power, j.drag_force, j.hit_radius = c.get("stiffness", 1.0), c.get("gravity", 0.0), c.get("drag", .4), c.get("radius", .02)
            if g_ and c.get("collide", 1): s_.collider_groups.add().collider_group_name = g_.name
        notes.append(f"VRM physics: {len(q.get('chains', []))} chains, {len(q.get('colliders', []))} colliders")
    r = bpy.ops.export_scene.vrm(filepath=base + ".vrm", armature_object_name=arm.name, ignore_warning=True)
    if r != {"FINISHED"} or not os.path.exists(base + ".vrm"): sys.exit("ERROR: VRM export failed; the add-on's message is above")
    made.append(base + ".vrm"); notes.append(f"VRM expressions: {sorted(set(bound))}"); notes.append("VRM is written in T-pose whatever the master's rest pose")
JS = "const v=require('gltf-validator'),f=require('fs');v.validateBytes(new Uint8Array(f.readFileSync(process.argv[1]))).then(r=>console.log(JSON.stringify([r.issues.numErrors,r.issues.numWarnings,[...new Set(r.issues.messages.filter(m=>m.severity<2).map(m=>m.code))]])))"
bad = False
for p in made:
    line = f"EXPORTED {p} {os.path.getsize(p)//1024} KB"
    if not p.endswith(".fbx"):
        try:
            r = subprocess.run(["node", "-e", JS, p], capture_output=True, text=True, cwd=os.path.expanduser("~")); e, w, codes = json.loads(r.stdout); bad |= e > 0; line += f"  format errors={e} warnings={w} {codes or ''}"
        except Exception: line += "  (format check skipped: gltf-validator missing)"
    print(line)
for n in notes: print("NOTE", n)
sys.exit(1 if bad else 0)
