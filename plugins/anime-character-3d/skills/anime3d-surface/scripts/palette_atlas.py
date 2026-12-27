#!/usr/bin/env python3
"""Merge flat-colour toon materials into one palette-textured material, to meet a material budget.

  python3 palette_atlas.py IN.blend OUT.blend [--keep Face,Glass]

Every untextured material becomes one swatch in palette_lit.png / palette_shade.png (saved beside OUT).
Textured materials, outline shells and --keep materials stay as they are. Looks are unchanged except
that a third ramp colour (hard highlight) is dropped and all merged materials share one shadow threshold: keep the face separate if it uses its own.
"""
import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "anime3d-qa", "scripts"))
import bpy, numpy as np
import a3d_io as io
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--keep", default=""); a = ap.parse_args(io.argv())
if os.path.abspath(a.src) == os.path.abspath(a.out): sys.exit("ERROR: write to a new file, keep the source")
def hexc(c): return "".join("%02x" % round(255 * min(1, max(0, x * 12.92 if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055))) for x in c[:3])
def flat(m):
    """Make sure a flat material carries export_color/export_shade; read them from its colour ramp or base colour if it was not made with the kit."""
    if not m.node_tree or any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes): return False
    if "export_color" in m: return True
    r = next((n for n in m.node_tree.nodes if n.type == "VALTORGB"), None); b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if r: e = sorted(r.color_ramp.elements, key=lambda x: x.position); sh, li = e[0].color, e[1].color
    elif b and not b.inputs["Base Color"].is_linked: li = b.inputs["Base Color"].default_value; sh = [x * .7 for x in li[:3]]
    else: return False
    m["export_color"], m["export_shade"] = hexc(li), hexc(sh); return True
meshes, _ = io.load(a.src); keep = set(filter(None, a.keep.split(","))); ms = []
for o in meshes:
    used = {p.material_index for p in o.data.polygons}
    for i, s in enumerate(o.material_slots):
        m = s.material
        if m and i in used and m not in ms and m.name not in keep and flat(m): ms.append(m)
if len(ms) < 2: sys.exit("NOTHING TO DO: fewer than two untextured materials with a readable colour")
G = int(np.ceil(np.sqrt(len(ms)))); S = 16; px = G * S; rgb = lambda h: [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [1]; imgs = []
for kind in ("lit", "shade"):
    A = np.ones((px, px, 4), "f4")
    for k, m in enumerate(ms): A[k // G * S:(k // G + 1) * S, k % G * S:(k % G + 1) * S] = rgb(m["export_color" if kind == "lit" else "export_shade"])
    im = bpy.data.images.new("palette_" + kind, px, px); im.pixels = A.ravel().tolist(); im.filepath_raw = os.path.join(os.path.dirname(os.path.abspath(a.out)), f"palette_{kind}.png"); im.file_format = "PNG"; im.save(); im.pack(); imgs.append(im)
P = bpy.data.materials.new("Palette"); P.use_nodes = True; nt = P.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
out, em, mix, t1, t2 = N("ShaderNodeOutputMaterial"), N("ShaderNodeEmission"), N("ShaderNodeMix"), N("ShaderNodeTexImage"), N("ShaderNodeTexImage"); mix.data_type = "RGBA"; t1.image, t2.image = imgs
for t in (t1, t2): t.interpolation = "Closest"
g, d, mr = N("ShaderNodeNewGeometry"), N("ShaderNodeVectorMath"), N("ShaderNodeMapRange"); d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = (-.436, -.727, .533); mr.inputs[1].default_value = -.04; mr.inputs[2].default_value = .04
L(g.outputs["Normal"], d.inputs[0]); L(d.outputs["Value"], mr.inputs[0]); L(mr.outputs[0], mix.inputs["Factor"]); L(t2.outputs[0], mix.inputs[6]); L(t1.outputs[0], mix.inputs[7]); L(mix.outputs[2], em.inputs[0]); L(em.outputs[0], out.inputs[0])
P["export_texture"] = imgs[0].name; P["export_shade_texture"] = imgs[1].name; P["export_outline"] = .0011; ix = {m.name: k for k, m in enumerate(ms)}
for o in meshes:
    me = o.data; sl = [s.material.name if s.material else "" for s in o.material_slots]; hit = {i for i, n in enumerate(sl) if n in ix}; polys = [p for p in me.polygons if p.material_index in hit]
    if not polys: continue
    uv = (me.uv_layers.active or me.uv_layers.new(name="UVMap")).data
    for p in polys:
        k = ix[sl[p.material_index]]
        for li in p.loop_indices: uv[li].uv = ((k % G + .5) / G, (k // G + .5) / G)
    for i in hit: o.material_slots[i].material = P
    first = min(hit)
    for p in polys: p.material_index = first
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.out)); print(f"MERGED {len(ms)} materials into Palette: {', '.join(ix)}")
