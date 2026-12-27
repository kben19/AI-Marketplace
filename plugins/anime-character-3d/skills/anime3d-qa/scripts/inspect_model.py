#!/usr/bin/env python3
"""Technical gates for a character file. Measures; never judges looks.

  python3 inspect_model.py MODEL [--target hero-pc] [--stage model|rig|export] [--json out.json]

MODEL: .blend .glb .vrm .fbx .obj.  Stage decides which checks can FAIL:
  model  = geometry only            rig = + skeleton, weights, expressions
  export = + budgets for --target (assets/targets.json)
Exit 0 = no FAIL. WARN needs a decision or a note, not always a fix.
"""
import argparse, json, os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, bmesh
import a3d_io as io

ap = argparse.ArgumentParser(); ap.add_argument("model"); ap.add_argument("--target", default="master"); ap.add_argument("--json")
ap.add_argument("--stage", choices=["model", "rig", "export"], default="export")
a = ap.parse_args(io.argv())
T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "targets.json")))
if a.target not in T or a.target.startswith("_"): sys.exit("ERROR: unknown target. Known: " + ", ".join(k for k in T if k[0] != "_"))
lim = T[a.target]; meshes, arm = io.load(a.model)
order = {"model": 0, "rig": 1, "export": 2}; stage = order[a.stage]; checks = []
def check(name, ok, detail, need="model", hard=True):
    if order[need] > stage: return
    checks.append({"check": name, "result": "PASS" if ok else ("FAIL" if hard else "WARN"), "detail": detail})

hidden = [(m, m.show_viewport) for o in meshes for m in o.modifiers if io.is_outline(m) or m.type == "ARMATURE"]
for m, _ in hidden: m.show_viewport = False     # count the character, not its outline shell; measure the rest pose
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
tris = 0; lo = np.full(3, 1e9); hi = -lo; bad_uv = []; degenerate = {}; nonman = {}; mats = set(); tris_by = {}; loose = {}
for o in meshes:
    ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); n = len(me.loop_triangles); tris += n; tris_by[o.name] = n
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    w = co @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
    if len(w): lo = np.minimum(lo, w.min(0)); hi = np.maximum(hi, w.max(0))
    used = {p.material_index for p in me.polygons}
    for i in used:
        m = o.material_slots[i].material if i < len(o.material_slots) else None
        mats.add(m.name if m else "(none)")
    textured = any(m.material and m.material.node_tree and any(x.type == "TEX_IMAGE" and x.image for x in m.material.node_tree.nodes) for m in o.material_slots)
    if textured and not me.uv_layers: bad_uv.append(o.name)
    bm = bmesh.new(); bm.from_mesh(me)
    d = sum(1 for f in bm.faces if f.calc_area() < 1e-12); nm = sum(1 for e in bm.edges if len(e.link_faces) > 2); lv = sum(1 for v in bm.verts if not v.link_faces)
    if d: degenerate[o.name] = d
    if nm: nonman[o.name] = nm
    if lv: loose[o.name] = lv
    bm.free(); ev.to_mesh_clear()
for m, v in hidden: m.show_viewport = v
size = hi - lo
check("height 0.8-2.3 m", 0.8 <= size[2] <= 2.3, f"{size[2]:.3f} m tall (hair included)")
check("stands on the ground, centred", abs(lo[2]) < .03 and abs((lo[0] + hi[0]) / 2) < .08, f"lowest point z={lo[2]:.3f}, sideways centre x={(lo[0]+hi[0])/2:.3f}", hard=False)
check("no zero-area faces", not degenerate, degenerate or "none", hard=False)
check("no edge shared by 3+ faces", not nonman, nonman or "none", hard=False)
check("no loose vertices", not loose, loose or "none", hard=False)
check("textured meshes have UVs", not bad_uv, bad_uv or "ok")
check("every face has a material", "(none)" not in mats, f"{len(mats)} materials", hard=False)
scaled = [o.name for o in meshes if any(abs(s - 1) > 1e-3 for s in o.matrix_world.to_scale())]
check("transforms applied", not scaled, scaled or "ok", hard=False)

hm = {}; unweighted = {}; over4 = {}; bones = 0
if arm:
    bones = len(arm.data.bones); hm = io.humanoid_map(arm); deform = {b.name for b in arm.data.bones}
    for o in meshes:
        gi = {g.index for g in o.vertex_groups if g.name in deform}; un = ov = 0
        rigid = o.parent_type == "BONE"
        for v in o.data.vertices:
            k = sum(1 for g in v.groups if g.group in gi and g.weight > 1e-4)
            un += (k == 0 and not rigid); ov += k > 4
        if un: unweighted[o.name] = un
        if ov: over4[o.name] = ov
check("has a skeleton", bool(arm), f"{bones} bones", "rig")
miss = [b for b in io.REQUIRED_BONES if b not in hm]
check("required humanoid bones", not miss, ("missing: " + ", ".join(miss)) if miss else "all 15", "rig")
fing = [b for b in io.RECOMMENDED_BONES if b not in hm]
check("recommended bones (fingers, eyes, toes)", not fing, f"{len(fing)} missing" + (": " + ", ".join(fing[:6]) + ("..." if len(fing) > 6 else "") if fing else ""), "rig", False)
check("every vertex is weighted", not unweighted, unweighted or "ok", "rig")
check("max 4 bones per vertex", not over4, over4 or "ok", "rig", False)
keys = sorted({k.name for o in meshes if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
norm = {k.lower().replace("_", "").replace("fcl", "") for k in keys}
need = {"blink": ("blink", "eyeclose", "alleyeclose"), "aa": ("aa", "vrc.vaa", "mtha", "a"), "happy": ("happy", "smile", "joy", "alljoy", "mthfun")}
lack = [n for n, al in need.items() if not any(x == y or (len(y) > 2 and y in x) for x in norm for y in al)]
check("basic expressions (blink, open mouth, smile)", not lack, ("missing: " + ", ".join(lack)) if lack else f"{len(keys)} shape keys", "rig", False)

tex = 0; big = []
for im in bpy.data.images:
    if im.users and im.size[0] and im.type == "IMAGE": tex += im.size[0] * im.size[1] * 4 * 4 / 3
    if max(im.size) > 4096: big.append(im.name)
vals = {"triangles": tris, "materials": len(mats), "skinned_meshes": len(meshes), "bones": bones, "texture_mb": round(tex / 2**20, 1)}
for k, v in vals.items():
    if lim.get(k) is not None: check(f"{a.target}: {k} <= {lim[k]}", v <= lim[k], f"{v}" + (" (uncompressed estimate)" if k == "texture_mb" else ""), "export", k != "texture_mb")
rep = {"file": os.path.basename(a.model), "target": a.target, "stage": a.stage, "measured": dict(vals, height_m=round(float(size[2]), 3), shape_keys=keys, triangles_by_mesh=dict(sorted(tris_by.items(), key=lambda x: -x[1])[:8])), "checks": checks}
c = Counter(x["result"] for x in checks); rep["summary"] = {k: c.get(k, 0) for k in ("PASS", "WARN", "FAIL")}
if a.json: json.dump(rep, open(a.json, "w"), indent=1)
print(f"== {rep['file']}  target={a.target} stage={a.stage}")
print("  " + ", ".join(f"{k}={v}" for k, v in rep["measured"].items() if k not in ("shape_keys", "triangles_by_mesh")))
for x in sorted(checks, key=lambda x: ("FAIL", "WARN", "PASS").index(x["result"])): print(f"  {x['result']:4} {x['check']}: {x['detail']}")
print("SUMMARY", json.dumps(rep["summary"])); sys.exit(1 if c.get("FAIL") else 0)
