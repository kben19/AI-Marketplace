#!/usr/bin/env python3
"""Turn a reference model into numbers a build can aim at. Reads shape statistics only; writes no geometry and no textures.

  python3 study_reference.py MODEL --out study.json [--front -x|+x|-y|+y] [--head NAME] [--hair NAME] [--sheet DIR]

MODEL: .glb .vrm .fbx .obj .blend    --front: axis the model looks along in Blender (default -y; Tripo often -x; VRM 0.x, so older VRoid files, +y)
--head / --hair: part of an object or material name, when the automatic guess is wrong
--sheet: also render clay, wire and colour pictures (about 30 s)

Reports: size and budget per part, silhouette widths in head heights, limb sections, hair locks (count, widths, taper,
thickness, relief), cloth relief (fold count and depth round the body), texture sizes.
"""
import argparse, json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "anime3d-qa", "scripts"))
import bpy, numpy as np
import a3d_io as io
ap = argparse.ArgumentParser(); ap.add_argument("model"); ap.add_argument("--out", required=True); ap.add_argument("--front", default="-y"); ap.add_argument("--head"); ap.add_argument("--hair"); ap.add_argument("--sheet")
a = ap.parse_args([x if not x.startswith(("-x", "-y")) else " " + x for x in io.argv()]); a.front = a.front.strip()
meshes, arm = io.load(a.model)
TURN = {"-y": 0, "+y": 180, "-x": 90, "+x": -90}[a.front]; c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN)); RZ = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

def parts():
    """One entry per object and material: (name, V, F) in metres, turned to face -Y."""
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in meshes:
        e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V); V = V.reshape(-1, 3); M = np.array(o.matrix_world); V = (V @ M[:3, :3].T + M[:3, 3]) @ RZ.T
        F = np.empty(len(m.loop_triangles) * 3, int); m.loop_triangles.foreach_get("vertices", F); F = F.reshape(-1, 3); mi = np.empty(len(m.loop_triangles), int); m.loop_triangles.foreach_get("material_index", mi); names = [x.name if x else "-" for x in m.materials] or ["-"]; e.to_mesh_clear()
        for i in np.unique(mi): f = F[mi == i]; u, k = np.unique(f, return_inverse=True); out.append((f"{o.name}/{names[min(i, len(names) - 1)]}", V[u], k.reshape(-1, 3)))
    return out
def weld(V, F, tol=1e-5):
    q, i = np.unique(np.round(V / tol).astype(np.int64), axis=0, return_inverse=True); i = i.ravel(); W = np.zeros((len(q), 3)); W[i] = V; F = i[F]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); return W, F[ok]
def islands(n, F):
    p = np.arange(n)
    for _ in range(200):   # label propagation, halving paths
        q = p.copy(); m = p[F].min(1); np.minimum.at(q, F.ravel(), np.repeat(m, 3)); q = q[q]
        if (q == p).all(): break
        p = q
    return p
def section(V, F, z):
    """Points where triangles cross height z."""
    T = V[F]; h = T[:, :, 2] - z; P = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        m = (h[:, i] > 0) != (h[:, j] > 0); t = (h[m, i] / (h[m, i] - h[m, j]))[:, None]; P.append(T[m, i] * (1 - t) + T[m, j] * t)
    return np.concatenate(P) if P else np.zeros((0, 3))
def outer(P, centre, n=180):
    """Largest radius per direction round centre; nan where nothing is."""
    d = P[:, :2] - centre; r = np.hypot(d[:, 0], d[:, 1]); k = (np.degrees(np.arctan2(d[:, 0], -d[:, 1])) % 360 * n / 360).astype(int) % n; o = np.full(n, np.nan)
    for i in range(n):
        q = r[k == i]
        if len(q): o[i] = q.max()
    return o
def fill(o): i = np.arange(len(o)); g = ~np.isnan(o); return np.interp(i, i[g], o[g], period=len(o))
R3 = lambda x: round(float(x), 3)

P = parts(); allV = np.concatenate([p[1] for p in P]); lo, hi = allV.min(0), allV.max(0); H = hi[2] - lo[2]; OUT = {"file": os.path.basename(a.model), "height": R3(H), "triangles": int(sum(len(p[2]) for p in P)), "materials": len({p[0].split("/")[-1] for p in P})}
OUT["textures"] = sorted({f"{i.size[0]}x{i.size[1]}" for i in bpy.data.images if i.size[0]}); OUT["parts"] = []
for n, V, F in P:
    W, G = weld(V, F); e = np.linalg.norm(W[G[:, 0]] - W[G[:, 1]], axis=1); E = np.sort(np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]), 1); _, ct = np.unique(E, axis=0, return_counts=True)
    OUT["parts"].append(dict(name=n, tris=len(F), islands=int(len(np.unique(islands(len(W), G)))), edge_median_pct_height=R3(100 * np.median(e) / H), open_edges_pct=R3(100 * (ct == 1).mean()), z=[R3((V[:, 2].min() - lo[2]) / H), R3((V[:, 2].max() - lo[2]) / H)]))
pick = lambda key, words: [p for p in P if (key.lower() in p[0].lower() if key else any(w in p[0].lower() for w in words))]
hair = pick(a.hair, ("hair",)); head = pick(a.head, ("head", "face", "body")); not_hair = [p for p in P if p not in hair]
hm = io.humanoid_map(arm) if arm else {}
# head height: chin (from the head part) to crown (skin, not hair)
if head:
    HV = np.concatenate([p[1] for p in head]); top = HV[:, 2].max(); cx = 0.5 * (HV[HV[:, 2] > top - .1 * H][:, 0].min() + HV[HV[:, 2] > top - .1 * H][:, 0].max())
    # chin: going down the middle of the front, the line from the lips jumps back to the throat. A separate face mesh simply ends there.
    skin = [p for p in head if "face" in p[0].lower() and "skin" in p[0].lower()] or head; HF = [(p[1], p[2]) for p in skin]; zs = np.linspace(top - .28 * H, top - .05 * H, 160); fy = []
    for z in zs: q = np.concatenate([section(v, f, z) for v, f in HF]); q = q[np.abs(q[:, 0] - cx) < .012 * H]; fy.append(q[:, 1].min() if len(q) else np.nan)
    fy = np.array(fy); ok = ~np.isnan(fy); face_y = np.nanmin(fy[zs > top - .14 * H]); chin = top - .14 * H
    for i in range(len(zs) - 1, -1, -1):
        if not ok[i] or fy[i] > face_y + .022 * H: chin = zs[min(i + 1, len(zs) - 1)]; break
    hh = top - chin; HF = [(p[1], p[2]) for p in head]
    OUT["head"] = dict(height_pct=R3(100 * hh / H), heads_tall=R3(H / hh)); rows = []
    for t in (.05, .10, .18, .28, .40, .52, .64, .76, .87, .95):
        q = np.concatenate([section(v, f, chin + t * hh) for v, f in HF]); q = q[(np.abs(q[:, 0] - cx) < .6 * hh)]
        if len(q): mid = q[np.abs(q[:, 0] - cx) < .02 * hh]; rows.append(dict(t=t, width=R3((q[:, 0].max() - q[:, 0].min()) / hh), front=R3((mid[:, 1].min() - np.median(HV[HV[:, 2] > chin][:, 1])) / hh) if len(mid) else None, depth=R3((q[:, 1].max() - q[:, 1].min()) / hh)))
    OUT["head"]["rows"] = rows; OUT["head"]["note"] = "t: 0 chin, 1 crown; widths in head heights"
else: hh = H / 7; top = hi[2]; chin = top - hh
# silhouette of the whole figure
OUT["silhouette"] = []
for u in np.arange(.02, 1.0, .04):
    z = lo[2] + u * H; q = np.concatenate([section(v, f, z) for _, v, f in P])
    if len(q): core = q[np.abs(q[:, 0] - np.median(allV[:, 0])) < .75 * hh]; OUT["silhouette"].append(dict(z=R3(u), front=R3((q[:, 0].max() - q[:, 0].min()) / hh), core=R3((core[:, 0].max() - core[:, 0].min()) / hh) if len(core) else 0, side=R3((core[:, 1].max() - core[:, 1].min()) / hh) if len(core) else 0))
# hair: separate locks if the mesh has them, relief round the head always
if hair:
    V = np.concatenate([p[1] for p in hair]); F = np.concatenate([p[2] + o for p, o in zip(hair, np.cumsum([0] + [len(p[1]) for p in hair[:-1]]))]); W, G = weld(V, F); lab = islands(len(W), G); L = []
    for l in np.unique(lab[G[:, 0]]):
        v = W[lab == l]
        if len(v) < 8: continue
        c0 = v - v.mean(0); w_, ax = np.linalg.eigh(c0.T @ c0); t = c0 @ ax[:, 2]; t = t if v[t.argmin(), 2] > v[t.argmax(), 2] else -t; t = (t - t.min()) / max(np.ptp(t), 1e-9); wd = []
        for b in range(8):
            m = (t >= b / 8) & (t <= (b + 1) / 8); q = c0[m]
            if len(q) < 3: wd.append((0, 0)); continue
            q = q - q.mean(0); _, s_, _ = np.linalg.svd(q - (q @ ax[:, 2:3]) * ax[:, 2], full_matrices=False); pr = q @ np.linalg.svd(q - (q @ ax[:, 2:3]) * ax[:, 2], full_matrices=False)[2].T; wd.append((np.ptp(pr[:, 0]), np.ptp(pr[:, 1])))
        wd = np.array(wd); L.append((np.ptp(c0 @ ax[:, 2]), wd[:, 0].max(), wd[:, 0].argmax() / 7, wd[-1, 0] / max(wd[:, 0].max(), 1e-9), np.median(wd[:, 1] / np.maximum(wd[:, 0], 1e-9)), len(v)))
    L = np.array(L) if L else np.zeros((0, 6)); h = dict(locks=len(L), tris=int(len(G)))
    if len(L) > 5: q = lambda x: [R3(y) for y in np.percentile(x, (10, 50, 90))]; h.update(length_heads=q(L[:, 0] / hh), width_heads=q(L[:, 1] / hh), widest_at=q(L[:, 2]), tip_width_share=q(L[:, 3]), thickness_share=q(L[:, 4]), verts_per_lock=q(L[:, 5]))
    ctr = np.array([0.5 * (W[:, 0].min() + W[:, 0].max()), np.median(W[:, 1])]); rel = []
    for t in (.9, .75, .6, .45, .3, .15, 0, -.2):
        z = chin + t * hh; pp = section(W, G, z)
        if len(pp) > 20: o = fill(outer(pp, ctr)); sm = np.convolve(np.r_[o[-12:], o, o[:12]], np.ones(25) / 25, "valid"); r = o - sm; rel.append(dict(t=t, half_width=R3((pp[:, 0].max() - pp[:, 0].min()) / 2 / hh), relief_pct=R3(100 * r.std() / o.mean()), notches=int(((r[1:] > 0) != (r[:-1] > 0)).sum() // 2)))
    h["relief_by_height"] = rel; h["over_crown"] = R3((V[:, 2].max() - top) / hh); OUT["hair"] = h
# cloth: how deep and how many folds go round, per part that is wide enough
OUT["cloth_relief"] = []
for n, V, F in not_hair:
    if np.ptp(V[:, 2]) < .12 * H or len(F) < 500: continue
    for u in np.linspace(.1, .9, 5):
        z = V[:, 2].min() + u * np.ptp(V[:, 2]); q = section(V, F, z); q = q[np.abs(q[:, 0] - np.median(allV[:, 0])) < .8 * hh]
        if len(q) < 40: continue
        o = fill(outer(q, q[:, :2].mean(0))); sp = np.abs(np.fft.rfft(o - o.mean())) / len(o) * 2; k = 5 + int(np.argmax(sp[5:40])); OUT["cloth_relief"].append(dict(part=n, z=R3((z - lo[2]) / H), folds=k, depth_pct_radius=R3(100 * sp[k] / o.mean()), all_folds_pct=R3(100 * np.sqrt((sp[5:40] ** 2).sum() / 2) / o.mean())))
if hm: OUT["joints_heads_above_ground"] = {b: [R3(x / hh) for x in RZ @ (np.array(arm.matrix_world @ arm.data.bones[hm[b]].head_local)) - np.array([0, 0, lo[2] / 1])] for b in ("hips", "chest", "neck", "head", "leftUpperArm", "leftLowerArm", "leftHand", "leftUpperLeg", "leftLowerLeg", "leftFoot") if b in hm}
json.dump(OUT, open(a.out, "w"), indent=1); print("WROTE", a.out)

if a.sheet:
    os.makedirs(a.sheet, exist_ok=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 12; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 2; sc.view_settings.view_transform = "Standard"; from mathutils import Vector; from PIL import Image
    w = bpy.data.worlds.new("S"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .77, .82, 1); su = bpy.data.objects.new("Su", bpy.data.lights.new("Su", "SUN")); su.data.energy = 2.4; su.rotation_euler = (math.radians(50), 0, math.radians(-35 - TURN)); sc.collection.objects.link(su)
    cam = bpy.data.objects.new("Cm", bpy.data.cameras.new("Cm")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; sc.render.resolution_x = sc.render.resolution_y = 560
    def clay(wire):
        m = bpy.data.materials.new("c"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 1; b.inputs["Base Color"].default_value = (.62, .62, .66, 1)
        if wire: n = nt.nodes.new("ShaderNodeWireframe"); n.use_pixel_size = True; n.inputs[0].default_value = .7; r = nt.nodes.new("ShaderNodeMix"); r.data_type = "RGBA"; nt.links.new(n.outputs[0], r.inputs["Factor"]); r.inputs[6].default_value = (.7, .72, .78, 1); r.inputs[7].default_value = (.03, .03, .2, 1); nt.links.new(r.outputs[2], b.inputs["Base Color"])
        return m
    MID = np.array([np.median(allV[:, 0]), np.median(allV[:, 1]), 0]); views = [("body", 0, None), ("body", 90, None), ("body", 0, "c"), ("body", 90, "c"), ("face", 0, None), ("face", 40, None), ("face", 40, "c"), ("face", 90, "w")]; S = Image.new("RGB", (560 * 4, 1120)); mats = {None: None, "c": clay(0), "w": clay(1)}
    for i, (kind, az, m) in enumerate(views):
        bpy.context.view_layer.material_override = mats[m]; t = MID + (0, 0, lo[2] + H / 2) if kind == "body" else MID + (0, 0, chin + .45 * hh); d = np.array([math.sin(math.radians(az)), -math.cos(math.radians(az)), .03]); t_, d = Vector(RZ.T @ t), Vector(RZ.T @ d)
        cam.location = t_ + d * 6; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.data.ortho_scale = H * 1.05 if kind == "body" else hh * 1.75; p = os.path.join(a.sheet, f"_{os.getpid()}.png"); sc.render.filepath = p; bpy.ops.render.render(write_still=True); S.paste(Image.open(p).convert("RGB"), (i % 4 * 560, i // 4 * 560))
    os.remove(p); S.save(os.path.join(a.sheet, os.path.splitext(os.path.basename(a.model))[0].replace(" ", "_") + "_study.png"))
