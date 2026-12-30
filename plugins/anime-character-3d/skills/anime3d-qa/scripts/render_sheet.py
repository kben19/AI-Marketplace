#!/usr/bin/env python3
"""Render fixed-camera review sheets. Same framing every time, so versions compare fairly.

  python3 render_sheet.py MODEL --out DIR [--sheets turnaround,face,clay,wire,expressions,poses]
                          [--framing FILE.json] [--size 700]

--framing: created on the first run and reused after that. Keep one per character.
Writes DIR/<sheet>.png (labelled) and DIR/front.png + DIR/side.png + DIR/back.png with
transparent backgrounds for compare_ref.py. CPU Cycles, no GPU needed.
"""
import argparse, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector, Quaternion
from PIL import Image, ImageDraw
import a3d_io as io

ALL = ["turnaround", "face", "clay", "wire", "expressions", "poses"]
ap = argparse.ArgumentParser(); ap.add_argument("model"); ap.add_argument("--out", required=True); ap.add_argument("--sheets", default=",".join(ALL))
ap.add_argument("--framing"); ap.add_argument("--size", type=int, default=700); a = ap.parse_args(io.argv())
want = a.sheets.split(","); bad = set(want) - set(ALL)
if bad: sys.exit(f"ERROR: unknown sheet {bad}. Known: {ALL}")
meshes, arm = io.load(a.model); os.makedirs(a.out, exist_ok=True); sc = bpy.context.scene
for o in sc.objects:
    if o.type == "LIGHT" or (o.type == "MESH" and o not in meshes): o.hide_render = True
sc.render.engine = "CYCLES"; c = sc.cycles; c.samples = 16; c.use_denoising = False; c.max_bounces = 2; c.transparent_max_bounces = 32
sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True; sc.render.image_settings.color_mode = "RGBA"
w = bpy.data.worlds.new("QA"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .78, .85, 1)
sun = bpy.data.objects.new("QASun", bpy.data.lights.new("QASun", "SUN")); sun.data.energy = 2.2; sun.data.angle = .05; sun.rotation_euler = (math.radians(50), 0, math.radians(-30)); sc.collection.objects.link(sun)
cam = bpy.data.objects.new("QACam", bpy.data.cameras.new("QACam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.clip_end = 100

L0 = list(sc["toon_light"]) if "toon_light" in sc else None
def bounds(objs):
    dg = bpy.context.evaluated_depsgraph_get(); P = []
    for o in objs:
        e = o.evaluated_get(dg); m = e.to_mesh(); q = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", q); q = q.reshape(-1, 3)
        P.append(q @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)); e.to_mesh_clear()
    P = np.concatenate(P); return P.min(0), P.max(0)

hm = io.humanoid_map(arm) if arm else {}
if a.framing and os.path.exists(a.framing): fr = json.load(open(a.framing))
else:
    lo, hi = bounds(meshes); H = float(hi[2] - lo[2]); hz = float(hi[2]) - .13 * H
    if "head" in hm: hz = float((arm.matrix_world @ arm.data.bones[hm["head"]].head_local)[2]) + .058 * H
    fr = {"body_centre": [float(x) for x in (lo + hi) / 2], "body_scale": float(max(H, hi[0] - lo[0], hi[1] - lo[1]) * 1.06), "face_centre": [0.0, 0.0, hz], "face_scale": .235 * H}
    if a.framing: json.dump(fr, open(a.framing, "w"), indent=1)

def shot(name, centre, scale, az, el=0, res=None):
    t = Vector(centre); A, E = math.radians(az), math.radians(el)
    if L0 is not None: c_, s_ = math.cos(A), math.sin(A); sc["toon_light"] = [c_ * L0[0] - s_ * L0[1], s_ * L0[0] + c_ * L0[1], L0[2]]   # light turns with the camera
    cam.location = t + Vector((math.sin(A) * math.cos(E), -math.cos(A) * math.cos(E), math.sin(E))) * 10
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.ortho_scale = scale
    sc.render.resolution_x = sc.render.resolution_y = res or a.size; p = os.path.join(a.out, name + ".png"); sc.render.filepath = p
    bpy.ops.render.render(write_still=True); return p

def sheet(name, shots, cols=4):
    ims = []
    for label, p in shots:
        i = Image.open(p).convert("RGBA"); b = Image.new("RGBA", i.size, (222, 226, 233, 255)); b.alpha_composite(i); ImageDraw.Draw(b).text((10, 8), label, fill=(40, 40, 55)); ims.append(b.convert("RGB"))
    cols = min(cols, len(ims)); s = ims[0].width; rows = -(-len(ims) // cols); S = Image.new("RGB", (s * cols, s * rows), (222, 226, 233))
    for k, i in enumerate(ims): S.paste(i, (k % cols * s, k // cols * s))
    out = os.path.join(a.out, name + ".png"); S.save(out); print("WROTE", out)

def tmp(shots, keep=()):
    for _, p in shots:
        if os.path.basename(p)[:-4] not in keep and os.path.exists(p): os.remove(p)

B, BS, F, FS = fr["body_centre"], fr["body_scale"], fr["face_centre"], fr["face_scale"]
VIEWS = [("front", 0), ("three-quarter", 40), ("side", 90), ("back", 180)]
def override(kind):
    m = bpy.data.materials.new("QA_" + kind); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 1; b.inputs["Base Color"].default_value = (.62, .62, .66, 1)
    if kind == "wire":
        n = nt.nodes.new("ShaderNodeWireframe"); n.use_pixel_size = True; n.inputs[0].default_value = .8; r = nt.nodes.new("ShaderNodeMix"); r.data_type = "RGBA"
        nt.links.new(n.outputs[0], r.inputs["Factor"]); r.inputs[6].default_value = (.7, .72, .78, 1); r.inputs[7].default_value = (.04, .05, .2, 1); nt.links.new(r.outputs[2], b.inputs["Base Color"])
    return m
outl = [m for o in meshes for m in o.modifiers if io.is_outline(m)]
if "turnaround" in want:
    s = [(n, shot(n, B, BS, az)) for n, az in VIEWS]; sheet("turnaround", s); tmp(s, ("front", "side", "back"))
if "face" in want:
    s = [(n, shot("f_" + n, F, FS, az, el)) for n, az, el in (("front", 0, 0), ("three-quarter", 40, 0), ("side", 90, 0), ("from above", 20, 30), ("from below", 20, -25), ("back", 180, 0))]; sheet("face", s, 3); tmp(s)
for kind in ("clay", "wire"):
    if kind in want:
        for m in outl: m.show_render = False
        bpy.context.view_layer.material_override = override(kind)
        s = [("body " + n, shot("c_" + n, B, BS, az)) for n, az in VIEWS[:3]] + [("face " + n, shot("cf_" + n, F, FS, az)) for n, az in VIEWS[:3]]; sheet(kind, s, 3); tmp(s)
        bpy.context.view_layer.material_override = None
        for m in outl: m.show_render = True
if "expressions" in want:
    names = []
    for o in meshes:
        if o.data.shape_keys:
            for k in o.data.shape_keys.key_blocks[1:]:
                if k.name not in names: names.append(k.name)
    def setk(n, v):
        for o in meshes:
            if o.data.shape_keys and n in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks[n].value = v
    if not names: print("SKIP expressions: no shape keys")
    else:
        s = [("neutral", shot("e_0", F, FS, 0, 0, 420))]
        for k, n in enumerate(names[:23]): setk(n, 1); s.append((n, shot(f"e_{k+1}", F, FS, 0, 0, 420))); setk(n, 0)
        if len(names) > 23: print(f"NOTE only the first 23 of {len(names)} shape keys were rendered")
        sheet("expressions", s, 6); tmp(s)
if "poses" in want:
    if not {"leftUpperArm", "leftUpperLeg", "leftLowerLeg", "leftLowerArm"} <= set(hm): print("SKIP poses: arm or leg bones not recognised")
    else:
        arm.data.pose_position = "POSE"
        def rest():
            for p in arm.pose.bones: p.rotation_mode = "QUATERNION"; p.rotation_quaternion = (1, 0, 0, 0)
        def rot(b, axis, deg):
            if b not in hm: return
            p = arm.pose.bones[hm[b]]; ax = (arm.matrix_world.to_3x3() @ p.bone.matrix_local.to_3x3()).inverted() @ Vector(axis)
            p.rotation_quaternion = Quaternion(ax.normalized(), math.radians(deg)) @ p.rotation_quaternion
        def arms(deg):   # angle of the upper arm above horizontal, whatever the rest pose (A or T)
            for s, sg in (("left", 1), ("right", -1)):
                b = arm.data.bones[hm[s + "UpperArm"]]; d = arm.matrix_world.to_3x3() @ (b.tail_local - b.head_local); cur = math.degrees(math.atan2(d[2], abs(d[0]))); rot(s + "UpperArm", (0, 1, 0), -sg * (deg - cur))
        def pose(n):
            rest()
            if n == "arms up": arms(75)
            if n == "arms down": arms(-80)
            if n == "elbows bent": arms(-60); [rot(s + "LowerArm", (1, 0, 0), -110) for s in ("left", "right")]
            if n == "sit": arms(-65); [(rot(s + "UpperLeg", (1, 0, 0), -90), rot(s + "LowerLeg", (1, 0, 0), 90)) for s in ("left", "right")]
            if n == "stride": arms(-65); rot("leftUpperLeg", (1, 0, 0), -45); rot("leftLowerLeg", (1, 0, 0), 40); rot("rightUpperLeg", (1, 0, 0), 30)
            if n == "twist": arms(-70); rot("spine", (0, 0, 1), 25); rot("chest", (0, 0, 1), 20); rot("head", (0, 0, 1), 45)
        s = []
        for n in ("arms up", "arms down", "elbows bent", "sit", "stride", "twist"):
            pose(n); bpy.context.view_layer.update(); lo, hi = bounds(meshes); S = float(max(hi - lo) * 1.05); s.append((n, shot("p_" + n.replace(" ", "_"), [float(x) for x in (lo + hi) / 2], S, 30)))
        rest(); sheet("poses", s, 3); tmp(s)
