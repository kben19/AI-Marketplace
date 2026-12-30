"""Smooth-volume modelling helpers on top of anime3d_kit: distance fields, clean cuts, cloth thickness. Metres, Z up, facing -Y."""
import hashlib, math, os, tempfile, numpy as np, bpy, bmesh
from mathutils import Vector
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes
import anime3d_kit as k

CACHE_V = 1
def smin(a, b, r): h = np.clip(.5 + .5 * (b - a) / r, 0, 1); return b + (a - b) * h - r * h * (1 - h)
def cone(P, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip((P - a) @ d / (d @ d), 0, 1); return np.linalg.norm(P - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)
def limb(P, pts, r, sub=5, far=.07):
    """Tube through points with radii, sampled densely along a smooth curve (joining a few cones instead leaves a bump at every joint). Far away: a constant."""
    Q = k.dense([tuple(p) + (q,) for p, q in zip(pts, r)], (len(pts) - 1) * sub + 1); C, R_ = Q[:, :3], Q[:, 3]; m = R_.max() + far; w = np.all((P > C.min(0) - m) & (P < C.max(0) + m), axis=1); o = np.full(len(P), far)
    if w.any(): p = P[w]; o[w] = np.minimum(far, np.min([cone(p, C[i], C[i + 1], R_[i], R_[i + 1]) for i in range(len(C) - 1)], axis=0))
    return o
def sym(f):
    """Make a field that was written for x >= 0 valid on both sides."""
    return lambda P: f(np.column_stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]]))
class Profile:
    """Stacked super-ellipses. rows: z, half width, front depth, back depth, centre y"""
    def __init__(s, rows, n=2.3): r = np.array(rows, float); r = r[np.argsort(r[:, 0])]; s.z0, s.z1, s.n = r[0, 0], r[-1, 0], n; s.f = [PchipInterpolator(r[:, 0], r[:, i]) for i in (1, 2, 3, 4)]
    def __call__(s, P):
        z = np.clip(P[:, 2], s.z0, s.z1); w, f, b, c = (g(z) for g in s.f); y = P[:, 1] - c; d = np.where(y < 0, f, b)
        q = ((np.abs(P[:, 0]) / w) ** s.n + (np.abs(y) / d) ** s.n) ** (1 / s.n); e = (q - 1) * np.minimum(w, d); return np.maximum(e, np.maximum(P[:, 2] - s.z1, s.z0 - P[:, 2]))
    def y(s, x, z, back=False): w, f, b, c = (float(g(np.clip(z, s.z0, s.z1))) for g in s.f); q = max(0, 1 - (abs(x) / w) ** s.n) ** (1 / s.n); return c + b * q if back else c - f * q

def axis(*seg):
    """axis((0,.3,.004),(.3,.4,.0014)): sample positions with different steps."""
    return np.unique(np.round(np.concatenate([np.linspace(a, b, max(2, int(round((b - a) / s)) + 1)) for a, b, s in seg]), 7))
def surface(fn, X, Y, Z, tris, mirror=True):
    """Zero surface of fn as a triangle mesh. mirror: X starts at 0 and the left half is copied."""
    # cache: key = the field sampled at fixed probe points, so any change of shape rebuilds
    rg = np.random.default_rng(1); pr = np.stack([rg.uniform(A_[0], A_[-1], 6000) for A_ in (X, Y, Z)], 1); key = hashlib.sha1(np.round(fn(pr), 7).tobytes() + X.tobytes() + Y.tobytes() + Z.tobytes() + repr((tris, mirror, CACHE_V)).encode()).hexdigest()[:20]
    cf = os.path.join(tempfile.gettempdir(), "sculpt_" + key + ".npz")
    if os.path.exists(cf): q = np.load(cf); return q["V"], q["F"]
    G = np.empty((len(X), len(Y), len(Z)), np.float32); yy, zz = np.meshgrid(Y, Z, indexing="ij")
    for i in range(0, len(X), 16):
        q = X[i:i + 16]; P = np.stack([np.repeat(q, yy.size), np.tile(yy.ravel(), len(q)), np.tile(zz.ravel(), len(q))], 1); G[i:i + 16] = fn(P).reshape(len(q), len(Y), len(Z))
    V, F, _, _ = marching_cubes(G, 0.0); V = np.stack([np.interp(V[:, i], np.arange(len(A)), A) for i, A in enumerate((X, Y, Z))], 1)
    if mirror:
        s = V[:, 0] < 1e-6; M = V * (-1, 1, 1); idx = np.where(s, np.arange(len(V)), 0); idx[~s] = len(V) + np.arange((~s).sum()); V = np.concatenate([V, M[~s]]); F = np.concatenate([F, idx[F][:, ::-1]])
    me = bpy.data.meshes.new("t"); me.from_pydata(V.tolist(), [], F.tolist()); o = bpy.data.objects.new("t", me); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, tris / len(F)); m.use_symmetry = mirror; m.symmetry_axis = "X"
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); V = np.array([v.co for v in e.vertices]); F = np.array([t.vertices for t in e.loop_triangles]); bpy.data.objects.remove(o)
    V, F = relax(fn, V, F, mirror)
    n = normals(fn, V); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; flip = np.einsum("ij,ij->i", np.cross(b - a, c - a), n[F].mean(1)) < 0; F[flip] = F[flip][:, ::-1]; np.savez(cf, V=V, F=F); return V, F
def relax(fn, V, F, mirror, rounds=5):
    """Even out sliver triangles: flip edges, slide points along the surface, project back. Slivers make outlines jagged."""
    for _ in range(rounds):
        me = bpy.data.meshes.new("r"); me.from_pydata(V.tolist(), [], F.tolist()); b = bmesh.new(); b.from_mesh(me); bmesh.ops.beautify_fill(b, faces=b.faces, edges=b.edges, method="ANGLE"); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(me); b.free()
        V = np.array([v.co for v in me.vertices]); E = np.array([e.vertices for e in me.edges]); F = np.array([p.vertices for p in me.polygons]); bpy.data.meshes.remove(me)
        S = np.zeros_like(V); c = np.zeros(len(V)); np.add.at(S, E[:, 0], V[E[:, 1]]); np.add.at(S, E[:, 1], V[E[:, 0]]); np.add.at(c, E[:, 0], 1); np.add.at(c, E[:, 1], 1); n = normals(fn, V); d = S / c[:, None] - V; d -= n * np.einsum("ij,ij->i", d, n)[:, None]
        if mirror: d[np.abs(V[:, 0]) < 1e-5, 0] = 0
        V = V + .55 * d; n = normals(fn, V); V = V - n * np.clip(fn(V), -.003, .003)[:, None]
    return V, F
def normals(fn, V, h=.0012):
    g = np.stack([fn(V + e) - fn(V - e) for e in np.eye(3) * h], 1); return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-12)
def split(V, F, val, tag=None):
    """Cut triangles along val=0. Returns V, F, inside (val>0 per face), tag (carried per face)."""
    V = list(map(tuple, V)); d = np.where(np.abs(val) < 2e-5, 2e-5, val).tolist(); cut = {}; out = []; ins = []; tg = []; tag = tag if tag is not None else [0] * len(F)
    def mid(i, j):
        q = (min(i, j), max(i, j))
        if q not in cut: t = d[i] / (d[i] - d[j]); cut[q] = len(V); V.append(tuple(np.array(V[i]) * (1 - t) + np.array(V[j]) * t))
        return cut[q]
    for f, g in zip(F.tolist(), tag):
        s = [d[i] > 0 for i in f]
        if all(s) or not any(s): out.append(f); ins.append(s[0]); tg.append(g); continue
        r = next(i for i in range(3) if s[i] != s[(i + 1) % 3] and s[i] != s[(i + 2) % 3]); a, b, c = f[r], f[(r + 1) % 3], f[(r + 2) % 3]; p, q = mid(a, b), mid(a, c)
        out += [[a, p, q], [p, b, c], [p, c, q]]; ins += [s[r], not s[r], not s[r]]; tg += [g] * 3
    return np.array(V), np.array(out), np.array(ins), np.array(tg)
def keep(V, F, m, *more):
    F = F[m]; u, i = np.unique(F, return_inverse=True); return (V[u], i.reshape(F.shape)) + tuple(np.asarray(x)[m] for x in more)
def shell(V, F, N, th, tag=None, inner=None):
    """Give an open surface thickness inward: outer, inner, rim. Works on quads or triangles. inner: bool per vertex, builds the inside only there (saves triangles where nobody can look)."""
    n = len(V); F = [list(f) for f in F]; tag = list(tag if tag is not None else [0] * len(F)); E = {}
    for f, g in zip(F, tag):
        for a, b in zip(f, f[1:] + f[:1]): E[(a, b)] = g
    rim = [(a, b, g) for (a, b), g in E.items() if (b, a) not in E]; return np.concatenate([V, V - N * th]), F + [[i + n for i in f[::-1]] for f in F if inner is None or all(inner[i] for i in f)] + [[b, a, a + n, b + n] for a, b, _ in rim], np.concatenate([N, -N]), tag + [g for f, g in zip(F, tag) if inner is None or all(inner[i] for i in f)] + [g for *_, g in rim]
def add(name, V, F, mats, tag=None, N=None, group="Body", **kw):
    V = np.asarray(V, float); used = np.zeros(len(V), bool); [used.__setitem__(i, True) for f in F for i in f]
    if not used.all(): m = np.cumsum(used) - 1; V = V[used]; N = N[used] if N is not None else None; F = [[int(m[i]) for i in f] for f in F]
    o = k.mesh(name, V, F, mats, [int(x) for x in tag] if tag is not None else None, uv=[(.5, .5)] * len(V), fix_normals=N is None, group=group, **kw)
    if N is not None: o.data.normals_split_custom_set_from_vertices([tuple(map(float, x)) for x in N])
    return o
def gridn(P):
    """Vertex normals of a (rows, cols, 3) grid."""
    a, b = np.gradient(P, axis=0), np.gradient(P, axis=1); n = np.cross(b, a); return n / (np.linalg.norm(n, axis=2, keepdims=True) + 1e-12)
def revolve(name, o, ax, prof, mats, seg=24, tag=None, up=(0, 0, 1), flat=1.0, **kw):
    """Turned solid: prof = [(along axis, radius)], tag per profile segment."""
    ax = np.array(ax, float); ax /= np.linalg.norm(ax); u = np.cross(ax, up if abs(ax @ np.array(up, float)) < .9 else (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(ax, u)
    V = [np.array(o) + ax * s + (u * math.cos(t) + v * flat * math.sin(t)) * r for s, r in prof for t in np.arange(seg) * 2 * math.pi / seg]; F = k.grid(seg, len(prof)); T = [tag[i // seg] if tag else 0 for i in range(len(F))]
    m = len(prof); F += [tuple(range(seg)), tuple(range((m - 1) * seg, m * seg))]; return add(name, V, F, mats, T + [T[0], T[-1]], **kw)
def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = objs[0].data.name = name; me = objs[0].data; nm = [m.name for m in me.materials]; first = {}; [first.setdefault(x, i) for i, x in enumerate(nm)]
    me.polygons.foreach_set("material_index", [first[nm[p.material_index]] for p in me.polygons]); used = {p.material_index for p in me.polygons}
    for i in reversed(range(len(nm))):
        if i not in used: me.materials.pop(index=i)
    return objs[0]
