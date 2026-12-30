"""Clothes as pattern pieces in Blender: one surface, one fold field, one painted tile each. Import after anime3d_kit.

  W = Wardrobe(k, folder, name="Outfit")
  W.piece(name, surf, (w_cm, h_cm), nu, nv, folds=f, base=..., paint=fn)      a piece of cloth, returns the object (keys below)
  W.finish(size=4096, occluders=[...])       measures openness (AO), paints every tile, packs one atlas (lit + shadow), makes the material

  Surfaces: a function (U, V) -> xyz, U across 0..1, V from the held edge 0 to the hem 1, both arrays.
    net(rows)              smooth surface through a table of points: rows[v][u] = (x, y, z) in metres; closed=True joins left and right
    rings(rows, arc)       round the body: rows of (cx, cy, z, half width, front, back[, n]); arc = (from, to) degrees, 0 = front, + = her left
    sleeve(rows, armhole)  wide or narrow sleeve that starts on the armhole of the top
    drape(edge, tree, z1)  loose sheet that falls from an edge and lies on what is below it (veil, cape, scarf)
    strip(path, widths)    ribbon along a 3D path; side = direction of its width
  toon_tex(k, name, lit, shade, thr, ...)    two-tone material from two pictures, with optional rim light and transparency

piece keys: us, vs (own sample positions 0..1), closed, flip (None = found by itself, True / False = forced), thick (m), inner (None, or (from, to) share of the height that gets an inside),
  soft ((across, along) cm of smoothing between fold field and mesh; the default is half a cell; (0, 1) keeps pleat edges),
  lining (hex or [(share, hex)]), lining_paint(T), trim_in, base, paint(T) called after folds and AO, fold_paint (dict for Tile.folds, None = unpainted),
  ao (dict for Tile.ao), ppc (density factor), like (name of a piece whose tile is shared, e.g. the other sleeve), weight(p, u, v) -> {bone: share}, group
"""
import math, os, sys
import bpy, numpy as np
from mathutils import Vector
from PIL import Image
from scipy.interpolate import PchipInterpolator, RectBivariateSpline
from scipy.ndimage import gaussian_filter, map_coordinates
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cloth_paint as cp
A = np.array

# ---------------------------------------------------------------- surfaces
def _spline(G, closed):
    """G: dense grid (nv, nu, 3) -> smooth function of (U, V)."""
    nv, nu, _ = G.shape; v = np.linspace(0, 1, nv); u = np.linspace(0, 1, nu)
    if closed: m = nu // 4; G = np.concatenate([G[:, -m - 1:-1], G, G[:, 1:m + 1]], 1); d = u[1]; u = np.r_[u[0] - d * np.arange(m, 0, -1), u, u[-1] + d * np.arange(1, m + 1)]
    f = [RectBivariateSpline(v, u, G[..., i], kx=3, ky=3) for i in range(3)]
    def S(U, V): U, V = np.broadcast_arrays(np.asarray(U, float), np.asarray(V, float)); U = U % 1.0 if closed and U.size and U.max() > 1.0001 else U; V = np.clip(V, 0, 1); return np.stack([q.ev(V, U) for q in f], -1)
    return S
def _along(T, n, axis, at=None):
    t = np.linspace(0, 1, T.shape[axis]) if at is None else np.asarray(at, float); return PchipInterpolator(t, T, axis=axis)(np.linspace(0, 1, n))
def net(rows, closed=False, vat=None, uat=None, n=72):
    T = A(rows, float); T = np.concatenate([T, T[:, :1]], 1) if closed else T
    if closed: m = 3; u = np.linspace(0, 1, T.shape[1]); T2 = np.concatenate([T[:, -m - 1:-1], T, T[:, 1:m + 1]], 1); u2 = np.r_[u[-m - 1:-1] - 1, u, u[1:m + 1] + 1]; from scipy.interpolate import CubicSpline; G = CubicSpline(u2, T2, axis=1)(np.linspace(0, 1, n))
    else: G = _along(T, n, 1, uat)
    return _spline(_along(G, n, 0, vat), closed)
def rings(rows, arc=None, n=96, exp=2.0):
    """Lines of latitude round the body. exp (or a 7th column): 2 = ellipse, higher = boxier."""
    r = A([list(q) + [exp] * (7 - len(q)) for q in rows], float); f = PchipInterpolator(np.linspace(0, 1, len(r)), r, axis=0); a0, a1 = arc or (-180, 180)
    def S(U, V):
        U, V = np.broadcast_arrays(np.asarray(U, float), np.asarray(V, float)); q = f(np.clip(V, 0, 1)); a = np.radians(a0 + (a1 - a0) * U); s, c = np.sin(a), np.cos(a); e = 2 / q[..., 6]
        return np.stack([q[..., 0] + q[..., 3] * np.sign(s) * np.abs(s) ** e, q[..., 1] - np.where(c > 0, q[..., 4], q[..., 5]) * np.sign(c) * np.abs(c) ** e, q[..., 2]], -1)
    return S
def strip(path, widths, side, bow=0.0, out=None, n=64):
    """Ribbon: path = [(x, y, z), ...] along V, widths in metres, side = direction of U (vector or one per path point), bow = how far the middle stands out along `out`."""
    P = cp.curve(path, n); t = np.linspace(0, 1, n); w = _along(A(widths, float)[:, None], n, 0)[:, 0]; s = A(side, float); s = np.tile(s, (n, 1)) if s.ndim == 1 else _along(s, n, 0); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); s = s - d * (s * d).sum(1, keepdims=True); s /= np.linalg.norm(s, axis=1, keepdims=True); o = np.cross(s, d) if out is None else np.tile(A(out, float), (n, 1))
    fs = [PchipInterpolator(t, q, axis=0) for q in (P, s, o)]; fw = PchipInterpolator(t, w)
    def S(U, V): U, V = np.broadcast_arrays(np.asarray(U, float), np.asarray(V, float)); x = 2 * U - 1; v = np.clip(V, 0, 1); return fs[0](v) + fs[1](v) * (x * fw(v) / 2)[..., None] + fs[2](v) * (bow * (1 - x * x))[..., None]
    return S

def sleeve(rows, armhole=None, n=14, open_=.0, vat=None):
    """rows: [(point over the arm, lowest point of the sleeve, half thickness), ...] from shoulder to cuff, left arm. Closed: U 0 = lowest line, .25 = back, .5 = over the arm, .75 = front.
    armhole: U -> points of the edge of the top in the same order (lowest point, back, shoulder, front). The sleeve then starts just inside it: no step, no gap.
    open_: metres that the back of the cuff reaches further out than the front."""
    out = []; T, B = A([r[0] for r in rows], float), A([r[1] for r in rows], float); ax = np.gradient((T + B) / 2, axis=0); u = np.arange(n) / n
    for i, (t, b, th) in enumerate(rows):
        c, d = (A(t, float) + b) / 2, (A(t, float) - b) / 2; m = np.cross(d, ax[i]); m /= np.linalg.norm(m); m = m if m[1] > 0 else -m; a = ax[i] / np.linalg.norm(ax[i]); r = []       # m always points to the back: rings that disagree here twist the sleeve
        for f in 2 * math.pi * u: up, sd = -math.cos(f), math.sin(f); r.append(c + d * np.sign(up) * abs(up) ** .92 + m * th * np.sign(sd) * abs(sd) ** .85 * (1 + .30 * up) + a * open_ * (i / (len(rows) - 1)) ** 3 * max(0, sd))
        out.append(r)
    if armhole is not None: e = A(armhole(u), float); c = e.mean(0); d = ax[0] / np.linalg.norm(ax[0]); out[0] = list(c + (e - c) * .92 - d * .016); out.insert(1, list(c + (e - c) * .955 + d * .014)); vat = vat or [0, .045, *np.linspace(.20, 1, len(rows) - 1)]
    return net(out, closed=True, vat=vat)
def drape(edge, tree, z1, gap=.005, tight=.2, nz=40, flare=1.0, power=1.15):
    """edge: points of the held edge, her right to her left. tree: BVHTree of everything the cloth can touch. Falls to height z1.
    Loose cloth drops straight down from the last thing it touched; tight = share of a cloth that is pulled taut."""
    from scipy.ndimage import gaussian_filter1d
    E = A(edge, float); G = np.zeros((nz, len(E), 3)); ob = np.full(G.shape[:2], 9.0)
    for j, (x0, y0, z0) in enumerate(E):
        z = z0 + (z1 - z0) * np.linspace(0, 1, nz) ** power; x = x0 * (1 + (flare - 1) * np.linspace(0, 1, nz)); h = [tree.ray_cast(Vector((a, -.6, b)), Vector((0, 1, 0)), 1.2)[0] for a, b in zip(x, z)]; ob[:, j] = [q.y - gap if q else 9 for q in h]; y = np.minimum(ob[:, j], 9); y[0] = y0; k = [0]
        while k[-1] < nz - 1: i = k[-1]; s = (y[i + 1:] - y[i]) / np.maximum(z[i] - z[i + 1:], 1e-9); k.append(i + 1 + int(np.argmin(s)) if s.min() < 0 else nz - 1)
        G[:, j] = np.stack([x, tight * np.minimum(np.interp(-z, -z[k], np.minimum(y[k], y0)), y0) + (1 - tight) * np.minimum.accumulate(np.minimum(y, y0)), z], 1)
    s = gaussian_filter1d(gaussian_filter1d(G[..., 1], 1.4, axis=1, mode="nearest"), 1.2, axis=0, mode="nearest"); s[0] = G[0, :, 1]; G[..., 1] = np.minimum(s, ob + gap * .4); G[0, :, 1] = E[:, 1]; return _spline(G, False)

# ---------------------------------------------------------------- material
def toon_tex(k, name, lit, shade, thr=.5, soft=.035, rim=.0, alpha=None, outline=.0010):
    """lit, shade: Blender images. rim: strength of a light edge on the lit side. alpha: number or True (use the alpha of lit)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; out, em, t1, t2, g, d, mr, mx = (N("ShaderNode" + x) for x in ("OutputMaterial", "Emission", "TexImage", "TexImage", "NewGeometry", "VectorMath", "MapRange", "Mix")); mx.data_type = "RGBA"
    t1.image, t2.image = lit, shade or lit; d.operation = "DOT_PRODUCT"; k.light_in(nt, d.inputs[1]); mr.inputs[1].default_value, mr.inputs[2].default_value = 2 * thr - 1 - soft * 2, 2 * thr - 1 + soft * 2
    L(g.outputs["Normal"], d.inputs[0]); L(d.outputs["Value"], mr.inputs[0]); L(mr.outputs[0], mx.inputs["Factor"]); L(t2.outputs[0], mx.inputs[6]); L(t1.outputs[0], mx.inputs[7]); col = mx.outputs[2]
    if rim:
        lw, r2, mu, ad = N("ShaderNodeLayerWeight"), N("ShaderNodeMapRange"), N("ShaderNodeMath"), N("ShaderNodeMix"); lw.inputs[0].default_value = .5; r2.inputs[1].default_value, r2.inputs[2].default_value, r2.inputs[4].default_value = .72, .92, rim; mu.operation = "MULTIPLY"; ad.data_type = "RGBA"; ad.blend_type = "ADD"
        L(lw.outputs["Facing"], r2.inputs[0]); L(r2.outputs[0], mu.inputs[0]); L(mr.outputs[0], mu.inputs[1]); L(mu.outputs[0], ad.inputs["Factor"]); L(col, ad.inputs[6]); L(col, ad.inputs[7]); col = ad.outputs[2]
    L(col, em.inputs[0])
    if alpha:
        tr, ms = N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"); L(tr.outputs[0], ms.inputs[1]); L(em.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs[0]); m["export_alpha"] = "BLEND"
        if alpha is True: L(t1.outputs["Alpha"], ms.inputs[0])
        else: ms.inputs[0].default_value = alpha; m["export_alpha_value"] = float(alpha)
    else: L(em.outputs[0], out.inputs[0])
    m["export_texture"] = lit.name; m["export_shade_texture"] = (shade or lit).name; m["export_outline"] = float(outline); m["export_rim"] = float(rim); return m
def picture(a, path):
    """Array 0..1 (rows from the top) -> file -> packed Blender image."""
    Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8)).save(path, optimize=False); i = bpy.data.images.load(path, check_existing=False); i.pack(); return i

# ---------------------------------------------------------------- pieces
class Wardrobe:
    def __init__(s, k, folder, name="Outfit"): s.k, s.folder, s.name, s.P, s.order = k, folder, name, {}, []; os.makedirs(folder, exist_ok=True)
    def piece(s, name, surf, size, nu=16, nv=16, folds=None, base="f7f6fc", paint=None, us=None, vs=None, closed=False, flip=None, thick=.0018, inner=None, lining=None, lining_paint=None, fold_paint={}, ao={}, ppc=1.0, like=None, weight=None, group="Body", tint="b9bbe0", soft=None):
        w, h = size; us = np.linspace(0, 1, nu + 1) if us is None else A(us, float); vs = np.linspace(0, 1, nv + 1) if vs is None else A(vs, float); fd = folds or (lambda X, Y: np.zeros(X.shape)); geo = fd; flip = s.facing(surf, closed) if flip is None else flip; sg = -1 if flip else 1
        if folds:   # a fold narrower than a mesh cell would turn into a row of bumps
            q = 5; mx, my = int(w * q) + 1, int(h * q) + 1; gx, gy = np.meshgrid(np.linspace(0, w, mx), np.linspace(0, h, my)); sx, sy = soft or (.50 * w / (len(us) - 1), .50 * h / (len(vs) - 1)); G = gaussian_filter(fd(gx, gy), (sy * q, sx * q), mode=("nearest", "wrap" if closed else "nearest")); geo = lambda X, Y: map_coordinates(G, [np.ravel(Y) * q, np.ravel(X) * q], order=1, mode="nearest").reshape(np.shape(X))
        def base_n(U, V):
            e = 2e-3; wr = (lambda q: q % 1.0) if closed else (lambda q: np.clip(q, 0, 1)); n = np.cross(surf(wr(U + e), V) - surf(wr(U - e), V), surf(U, np.clip(V + e, 0, 1)) - surf(U, np.clip(V - e, 0, 1))); return -sg * n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        def full(U, V): X = (U % 1.0 if closed else np.clip(U, 0, 1)) * w; return surf(U % 1.0 if closed else np.clip(U, 0, 1), V) + base_n(U, V) * (.01 * geo(X, np.clip(V, 0, 1) * h))[..., None]
        uu = us[:-1] if closed else us; U, V = np.meshgrid(uu, vs); P = full(U, V); eu, ev = .45 / w, .45 / h; n = np.cross(full(U + eu, V) - full(U - eu, V), full(U, V + ev) - full(U, V - ev)) if closed else np.cross(full(np.minimum(U + eu, 1), V) - full(np.maximum(U - eu, 0), V), full(U, np.minimum(V + ev, 1)) - full(U, np.maximum(V - ev, 0)))
        N = -sg * n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12); bad = np.linalg.norm(n, axis=-1) < 1e-12; N[bad] = base_n(U, V)[bad]
        m, c = P.shape[:2]; cols = c if closed else c - 1; F, UV, side = [], [], []; un = lambda j: us[j]; idx = lambda i, j: i * c + (j % c)
        for i in range(m - 1):
            for j in range(cols): q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; q = q if flip else q[::-1]; F.append([idx(*x) for x in q]); UV.append([(un(x[1]), vs[x[0]]) for x in q]); side.append(0)
        VV, NN, pu, pv = P.reshape(-1, 3), N.reshape(-1, 3), U.ravel(), V.ravel(); outer = len(VV); has = None
        if inner:
            lo, hi = inner; rows = [i for i in range(m) if lo - 1e-6 <= vs[i] <= hi + 1e-6]; mp = {i: r for r, i in enumerate(rows)}; idn = lambda i, j: outer + mp[i] * c + (j % c); VV = np.concatenate([VV, (P - N * thick)[rows].reshape(-1, 3)]); NN = np.concatenate([NN, -N[rows].reshape(-1, 3)]); pu, pv = np.r_[pu, U[rows].ravel()], np.r_[pv, V[rows].ravel()]; has = set(rows)
            for i in rows[:-1]:
                for j in range(cols): q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; q = q[::-1] if flip else q; F.append([idn(*x) for x in q]); UV.append([(un(x[1]), vs[x[0]]) for x in q]); side.append(1)
            E = {}
            for f, uv, sd in zip(F, UV, side):
                if sd == 0:
                    for a, b in zip(range(4), (1, 2, 3, 0)): E[(f[a], f[b])] = (uv[a], uv[b])
            for (a, b), (ua, ub) in E.items():
                ia, ib = a // c, b // c
                if (b, a) in E or ia not in has or ib not in has: continue
                F.append([b, a, idn(ia, a % c), idn(ib, b % c)]); UV.append([ub, ua, ua, ub]); side.append(2)
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in VV], [], F); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.uv_layers.new(name="UVMap"); me.normals_split_custom_set_from_vertices([tuple(map(float, x)) for x in NN]); o["group"] = group
        s.P[name] = dict(o=o, w=w, h=h, us=us, vs=vs, c=c, m=m, outer=outer, uv=UV, side=side, fd=fd, base=base, paint=paint, lining=lining, lining_paint=lining_paint, fp=fold_paint, ao=ao, ppc=ppc, like=like, closed=closed, rows=sorted(has) if has else None, tint=tint); s.order.append(name)
        if weight: s.weights(o, weight, pu, pv)
        return o
    @staticmethod
    def facing(surf, closed, v=.25, axis=(0, -.01)):
        """True if the piece has to be turned: closed pieces face away from their own middle, open ones away from the body axis (judged at a quarter of the length)."""
        u = np.linspace(.04, .96, 25); V = np.full(25, v); e = 3e-3; P = surf(u, V); n = -np.cross(surf(u + e, V) - surf(u - e, V), surf(u, V + e) - surf(u, V - e)); c = P.mean(0) if closed else np.stack([np.full(25, axis[0]), np.full(25, axis[1]), P[:, 2]], 1); return bool((n * (P - c)).sum() < 0)
    @staticmethod
    def weights(o, fn, pu, pv):
        G = {}
        for i, v in enumerate(o.data.vertices):
            w = sorted(((b, float(x)) for b, x in fn(A(v.co), pu[i], pv[i]).items() if x > .004), key=lambda q: -q[1])[:4]; t = sum(x for _, x in w)
            for b, x in w: G.setdefault(b, []).append((i, x / t))
        for b, l in G.items():
            g = o.vertex_groups.new(name=b); [g.add([i], x, "REPLACE") for i, x in l]
    # ---- openness of every mesh point, measured by Cycles on the finished scene
    def openness(s, objs, distance=.07, samples=32):
        sc = bpy.context.scene; import addon_utils; addon_utils.enable("cycles", default_set=True); keep = sc.render.engine, sc.cycles.samples; sc.render.engine = "CYCLES"; sc.cycles.samples = samples; w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.light_settings.distance = distance; out = {}; tmp = bpy.data.materials.new("_ao"); tmp.use_nodes = True; hid = []
        for m in [m for o in sc.objects if o.type == "MESH" for m in o.modifiers if m.type == "SOLIDIFY" and m.use_flip_normals and m.show_render]: m.show_render = m.show_viewport = False; hid.append(m)
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            if not o.data.materials: o.data.materials.append(tmp)
            c = o.data.color_attributes.get("AO") or o.data.color_attributes.new("AO", "FLOAT_COLOR", "POINT"); o.data.color_attributes.active_color = c; o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
        for o in objs: c = o.data.color_attributes["AO"]; q = np.empty(len(c.data) * 4, np.float32); c.data.foreach_get("color", q); out[o.name] = q.reshape(-1, 4)[:, 0].copy(); o.data.color_attributes.remove(c); [o.data.materials.clear() for _ in (0,) if o.data.materials[0] == tmp]
        for m in hid: m.show_render = m.show_viewport = True
        sc.render.engine, sc.cycles.samples = keep; return out
    def _grid(s, q, vals, rows):
        """Mesh values -> regular map over the piece (points are not evenly spaced)."""
        from scipy.interpolate import RegularGridInterpolator
        G = vals.reshape(len(rows), q["c"]); G = np.concatenate([G, G[:, :1]], 1) if q["closed"] else G; f = RegularGridInterpolator((q["vs"][rows], q["us"]), G, bounds_error=False, fill_value=None); gv, gu = np.meshgrid(np.linspace(0, 1, 96), np.linspace(0, 1, 96), indexing="ij"); return np.clip(f(np.stack([gv, gu], -1)), 0, 1)
    def finish(s, size=4096, distance=.07, samples=32, thr=.47, soft=.03, rim=.22, outline=.0011, alpha=None, log=print):
        objs = [s.P[n]["o"] for n in s.order]; ao = s.openness(objs, distance, samples); log("openness measured"); T = []
        for n in s.order:
            q = s.P[n]
            if q["like"]: continue
            T.append((n, 0, q["w"], q["h"], q["ppc"]))
            if q["rows"]: T.append((n, 1, q["w"], q["h"], q["ppc"] * .38))
        T.sort(key=lambda t: -t[3] * t[4]); pad = max(4, size // 512)
        def pack(d):
            x = y = pad; row = 0; R = {}
            for n, sd, w, h, f in T:
                a, b = round(w * d * f), round(h * d * f)
                if x + a + pad > size: x = pad; y += row + 2 * pad; row = 0
                if a + 2 * pad > size or y + b + pad > size: return None
                R[(n, sd)] = (x, y, a, b); x += a + 2 * pad; row = max(row, b)
            return R
        lo, hi = 1.0, 200.0
        for _ in range(26): mid = (lo + hi) / 2; lo, hi = (mid, hi) if pack(mid) else (lo, mid)
        R = pack(lo); log(f"atlas {size}px, {lo:.1f} px/cm"); L = np.ones((size, size, 3), np.float32) * .5; S = L.copy()
        for n, sd, w, h, f in T:
            q = s.P[n]; d = lo * f; x, y, a, b = R[(n, sd)]; vals = ao[q["o"].name]
            if sd == 0: t = cp.Tile(w, h, d, q["base"], q["fd"]); t.folds(**q["fp"]) if q["fp"] is not None else 0; q["ao"] is not None and t.ao(s._grid(q, vals[:q["outer"]], list(range(q["m"]))), **q["ao"]); q["paint"] and q["paint"](t)
            else: t = cp.Tile(w, h, d, q["lining"] or "e9e8f4"); t.ao(s._grid(q, vals[q["outer"]:], q["rows"]), **{**dict(k=.8), **(q["ao"] or {})}); q["lining_paint"] and q["lining_paint"](t)
            l_, d_ = t.pictures(q["tint"]); fit = lambda i: i if i.shape[:2] == (b, a) else np.asarray(Image.fromarray((i * 255).astype(np.uint8)).resize((a, b), Image.LANCZOS)) / 255.
            for M, i in ((L, l_), (S, d_)): M[y - pad:y + b + pad, x - pad:x + a + pad] = np.pad(fit(i), ((pad, pad), (pad, pad), (0, 0)), mode="edge")
        log("tiles painted"); f = [os.path.join(s.folder, s.name.lower() + e + ".png") for e in ("", "_shade")]; lit = picture(L, f[0]); sh = picture(S if size <= 2048 else (S[::2, ::2] + S[1::2, ::2] + S[::2, 1::2] + S[1::2, 1::2]) / 4, f[1]); mat = toon_tex(s.k, s.name, lit, sh, thr, soft, rim, alpha, outline=outline)
        for n in s.order:
            q = s.P[n]; o = q["o"]; o.data.materials.clear(); o.data.materials.append(mat); src = q["like"] or n; uvl = o.data.uv_layers["UVMap"]; flat = []
            for uv, sd in zip(q["uv"], q["side"]):
                x, y, a, b = R[(src, 1 if sd == 1 and (src, 1) in R else 0)]
                for u, v in uv: flat += [(x + min(max(u, .002), .998) * a) / size, 1 - (y + min(max(v, .002), .998) * b) / size]
            uvl.data.foreach_set("uv", flat)
        log("outfit material ready"); return mat
