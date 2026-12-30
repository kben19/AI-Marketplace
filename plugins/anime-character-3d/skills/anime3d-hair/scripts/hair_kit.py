"""Build anime hair in Blender from a table of locks. Import from a head build script, next to anime3d_kit.

  S = Surface(sk)                         smooth dome over the skull, hanging part below the widest line
  tex = paint(k, folder, colour)          strand texture (hair_paint.py) and the two-tone material "Hair"
  o = lock(k, S, spec, fit=None)          one lock from a spec (keys below)
  build(k, S, locks, fit=None)            list of objects, one per spec
  bun(centre, radii, axis, ...)           lock specs for a coiled bun
  shadow(k, S, locks, face, mat)          drawn shadow of the bangs on the forehead, as geometry

Hair coordinates: az = degrees round the head (0 front, +90 the character's left), z = height in metres, off = metres above the surface.
Lock spec (lists are values from root to tip, spread evenly along the lock):
  cell   long, thin, under, bang, bangthin, lock, lockthin   part of the texture; a number picks the variant
  az     centre line, e.g. [20, 26, 22]      the S-curve
  hw     half width in degrees               number or list
  z      [root, tip]                         root "top" = crown
  off    height above the surface            number or list
  tip    share of the length where it starts to narrow (.55 long blade, .85 almost blunt)
  lean   -1..1  which edge the point sits on: 0 = arrow head, +-.7 = knife blade. Blades look drawn, arrow heads look cut out.
  sharp, whip   outline of the point: width = (1 - s^sharp)^whip. sharp 2 = full, then quick; whip above 1.2 = drawn out into a fine end
  end    width left at the very end, 0 = a point
  wave   [degrees, cycles, phase 0..1]       curls the lower part; puff = how far it swings in and out
  path   [[x, y, z], ...] in metres          tied hair (tails, braids) instead of az/z; hw and wave are then metres, v0 = cm already used before the tie
  sweep  [[az, z, off], ...] root to tip: a free sweep over the head surface (parted fringes, curtain bangs); hw in metres, off in metres above the surface
  fan    [guide, guide, ...] each a sweep with the same number of points: count locks are spread between the guides (combed sides, bangs from a parting).
         layer = extra height of every second lock, jit = unevenness of length and place (0..1.5), comb_lean = 1 puts every point on the same side (swept bangs), hw_fan = width factors from the first guide to the last
  mat    material name, for a second colour (paint(..., name="HairTip"))
  v_by_z [z0, z1, cm0, cm1]  place in the texture follows the height instead of the length: one colour gradient through a whole bun or braid
  comb, tie, lift   [az, z] of the hairline and [x, y, z] of the tie: hair combed back over the head; hw in metres
  hem    [[|az|, z], ...] lower edge of an under layer by angle; saw = [cm, 1] makes that edge uneven; hug = 1 follows the skull instead of hanging
  th, bulge   thickness and roundness in metres; nc, nr   columns and rows; in = pull the inner edge toward the face
"""
import math, os, sys
import bpy, numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hair_paint as hp
A = np.array; R = math.radians

class Surface:
    def __init__(s, sk, hang=.62, lift=.012, flare=.30, flare_len=.60, nape=.0, sway=.016, square=.92):
        """hang: height share of the widest line. lift: crown height above the skull. flare: how much long hair widens to the end."""
        s.sk, s.zh = sk, sk.chin + hang * sk.h; s.top = sk.chin + sk.h + lift; s.H = s.top - s.zh; s.sq = square; s.flare, s.fl, s.nape, s.sway = flare, flare_len, nape, sway; s.c = A((0, .0065 + .013, 0))
        q = np.linspace(0, math.pi / 2, 200); r = np.stack([.0865 * np.sin(q) ** square, s.H * np.cos(q)], 1); s.S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))] * 100; s.q = q; s.L = s.S[-1]   # cm of the dome from crown to the widest line
    def s_of_z(s, z): return s.L + (s.zh - z) * 100 if z < s.zh else float(np.interp(math.acos(min(1, (z - s.zh) / s.H)), s.q, s.S))
    def at(s, az, c, off=0.0, flare=None, hug=False):
        """c: cm from the crown along the hair."""
        t = (s.zh - s.sk.chin) / s.sk.h; e = s.sk.at(az, t, 0.0); o = A((0, s.c[1], 0)); rad = A((e[0], e[1], 0)) - o; rl = np.linalg.norm(rad); d = rad / rl
        if c <= s.L: q = float(np.interp(c, s.S, s.q)); r = rl * math.sin(q) ** s.sq; n = d * math.sin(q) + A((0, 0, math.cos(q))); return o + d * r + A((0, 0, s.zh + s.H * math.cos(q))) + n * off
        z = s.zh - (c - s.L) / 100
        if hug: p = s.sk.at(az, max(0, (z - s.sk.chin) / s.sk.h), off); p[2] = z; return p
        p = o + d * (rl + off); u = min(1, (s.zh - z) / s.fl); bk = max(0, -math.cos(R(az))); p[0] *= 1 + (s.flare if flare is None else flare) * u ** .8 * (.10 + .90 * float(hp.step(abs((az + 180) % 360 - 180), 72, 104))); p[1] += (s.sway * u - s.nape * math.exp(-((s.zh - z - .13) / .06) ** 2)) * bk; p[2] = z; return p
    def project(s, d, off=0.0):
        """Point of the combed-back surface in direction d from the middle of the head: the dome above, the skull itself below."""
        c = A((0, s.c[1], s.zh)); th = math.degrees(math.atan2(d[0], -d[1])); az = float(np.interp(th % 360, *s._az())); hor = math.hypot(d[0], d[1]); rl = np.linalg.norm((s.at(az, s.L) - c)[:2])
        if d[2] >= 0: q = np.interp(math.atan2(hor / rl, d[2] / s.H), np.arctan2(np.sin(s.q) ** s.sq, np.cos(s.q)), s.q); return s.at(az, float(np.interp(q, s.q, s.S)), off)
        if not hasattr(s, "_low"):   # below the widest line the skull narrows: look the point up by its real direction
            from scipy.interpolate import LinearNDInterpolator
            K, W = [], []
            for x in range(-30, 391, 6):
                for z in np.linspace(s.zh, s.sk.chin + .08 * s.sk.h, 18): p = s.at(x, s.s_of_z(z), 0, 0, z < s.zh) - c; h_ = math.degrees(math.atan2(p[0], -p[1])) % 360; h_ += 360 * round((x - h_) / 360); K.append((h_, 60 * -p[2] / math.hypot(p[0], p[1]))); W.append((x, z))
            s._low = LinearNDInterpolator(A(K), A(W))
        az, z = np.ravel(s._low(th % 360, 60 * -d[2] / max(hor, 1e-6))); return s.at(float(az), s.s_of_z(float(z)), off, 0, True)
    def _az(s):
        if not hasattr(s, "_t"): a = np.linspace(0, 360, 361); p = A([s.at(x, s.L) for x in a]); h = np.degrees(np.unwrap(np.arctan2(p[:, 0], -(p[:, 1] - s.c[1])))); s._t = (h - h[0], a)
        return s._t
    def comb(s, az, z, tie, off, n=9):
        """Path from the hairline at (az, z) over the head to the tie."""
        c = A((0, s.c[1], s.zh)); a = s.at(az, s.s_of_z(z), 0, 0, z < s.zh) - c; b = A(tie) - c; u, v = a / np.linalg.norm(a), b / np.linalg.norm(b); w = math.acos(np.clip(u @ v, -1, 1)); g = np.linspace(0, .93, n); P = [s.project((math.sin((1 - x) * w) * u + math.sin(x * w) * v) / math.sin(w), off * min(1, .35 + 2.2 * x)) for x in g]; return [list(map(float, p)) for p in P] + [list(map(float, tie))]
    def hull(s, P):
        """Smooth direction away from the head, the base of clean hair light."""
        v = P - A((0, .012, s.zh)); v[..., 2] = np.maximum(v[..., 2], 0) * .9; return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def paint(k, folder, colour, size=2048, thr=.47, soft=.05, name="Hair"):
    """Writes hair.png and hair_shade.png (half size: shadow needs less) and returns the two-tone material."""
    from PIL import Image
    os.makedirs(folder, exist_ok=True); lit, dk = hp.atlas(colour, size); f = [os.path.join(folder, name.lower() + n + ".png") for n in ("", "_shade")]; hp.save(lit, f[0]); hp.save(dk[::2, ::2] * .25 + dk[1::2, ::2] * .25 + dk[::2, 1::2] * .25 + dk[1::2, 1::2] * .25, f[1]); i, j = (bpy.data.images.load(x, check_existing=True) for x in f); i.pack(); j.pack()
    m = k.toon(name, "ffffff", "ffffff", img=i, outline=0); m["export_texture"], m["export_shade_texture"], m["export_outline"] = i.name, j.name, .0008; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new
    t2, g, d, mr, mx = N("ShaderNodeTexImage"), N("ShaderNodeNewGeometry"), N("ShaderNodeVectorMath"), N("ShaderNodeMapRange"), N("ShaderNodeMix"); mx.data_type = "RGBA"; t2.image = j; d.operation = "DOT_PRODUCT"; k.light_in(nt, d.inputs[1]); mr.inputs[1].default_value, mr.inputs[2].default_value = 2 * thr - 1 - soft, 2 * thr - 1 + soft
    t1 = next(x for x in nt.nodes if x.type == "TEX_IMAGE" and x != t2); em = next(x for x in nt.nodes if x.type == "EMISSION"); L(g.outputs["Normal"], d.inputs[0]); L(d.outputs["Value"], mr.inputs[0]); L(mr.outputs[0], mx.inputs["Factor"]); L(t2.outputs[0], mx.inputs[6]); L(t1.outputs[0], mx.inputs[7]); L(mx.outputs[2], em.inputs[0]); return m

def bun(centre, radii, axis, coils=8, start=0.0, arc=210, hw=.020, lift=.002, seed=2, turn=1, mat=None, frm=135, to=5, wraps=(), jit=.5, **over):
    """Lock specs for a coiled bun: a pinwheel of overlapping crescents that start behind the rim (frm degrees from `axis`, the way the bun faces) and spiral to the middle (to degrees).
    wraps: [[start, arc, frm, to, hw, lift, material], ...] single big strands laid over the pinwheel. They break the symmetry; a bun without them looks like a rosette.
    Put a plain ellipsoid of about 88 percent of the radii inside, in the darkest hair colour."""
    c, r, a = A(centre, float), A(radii, float), A(axis, float); a /= np.linalg.norm(a); u = np.cross(a, (0, 0, 1.)); u /= np.linalg.norm(u); v = np.cross(u, a); g = np.random.default_rng(seed); out = []; mat = mat or ["Hair"]
    def crescent(p0, ar, t0, t1, w, l, m, n=11):
        x = np.linspace(0, 1, n); p = np.radians(p0 + turn * ar * x); th = np.radians(t0 + (t1 - t0) * x ** .92); d = a * np.cos(th)[:, None] + (u * np.cos(p)[:, None] + v * np.sin(p)[:, None]) * np.sin(th)[:, None]; P = c + d * (r + l); W = w * (.52 + .48 * np.sin(np.clip(th, 0, math.pi / 2)) ** .8) * np.where(x < .15, .7 + 2 * x, 1)
        return {**dict(cell="lock", path=P.tolist(), axis=c.tolist(), smooth=1, hw=W.tolist(), z=[0, 0], tip=.80, sharp=1.8, whip=1.0, lean=.3 * turn, th=.006, bulge=float(.0045 + w * w / (2.4 * r.mean())), nc=6, nr=18, v0=3.0, n="Bun", mat=m), **over}
    for i in range(coils): out.append(crescent(start + 360 * i / coils + jit * g.uniform(-12, 12), arc * (1 + jit * g.uniform(-.14, .14)), frm, to + jit * g.uniform(0, 14), hw * (1 + jit * g.uniform(-.15, .2)), lift + .0022 * (i % 2), mat[i % len(mat)]))
    for q in wraps: out.append(crescent(q[0], q[1], q[2], q[3], q[4], lift + q[5], q[6] if len(q) > 6 else mat[0]))
    return out

def curve(v, g):
    v = np.atleast_1d(A(v, float)); return np.full_like(g, v[0]) if len(v) == 1 else (np.interp(g, np.linspace(0, 1, len(v)), v) if len(v) == 2 else PchipInterpolator(np.linspace(0, 1, len(v)), v)(g))

def rows(S, q):
    """Positions along the lock: enough on the dome, few on the straight part, many in the point."""
    c0 = q.get("root", .25) if q["z"][0] == "top" else S.s_of_z(q["z"][0]); c1 = S.s_of_z(q["z"][1]); n = q.get("nr", 18); t = np.linspace(0, 1, 400); c = c0 + (c1 - c0) * t; tip = q.get("tip", .6); den = np.where(c < S.L + 2, 1 / 1.0, 1 / q.get("step", 3.2)) + np.where(t > tip, q.get("tr", 7.0) / max(1e-6, (1 - tip) * (c1 - c0)), 0) + np.where((c > S.L + 8) & (c < S.L + 26) & (c1 > S.L + 40), .16, 0); k_ = np.r_[0, np.cumsum(den)[:-1]]; k_ /= k_[-1]; return np.interp(np.linspace(0, 1, n), k_, c), c0, c1

def along(S, q):
    """Tied hair: a free path in space instead of the head surface. Returns rows, frame and a point function."""
    K = A(q["path"], float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; f = [(CubicSpline if q.get("smooth") else PchipInterpolator)(t, K[:, i]) for i in range(3)]; n = q.get("nr", 18); tip = q.get("tip", .6); g = np.unique(np.r_[np.linspace(0, tip, max(3, int(n * .6)), endpoint=False), np.linspace(tip, 1, n - max(3, int(n * .6)))]); C = np.stack([x(g * t[-1]) for x in f], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    O = C - A(q.get("axis", (0, .012, S.zh))); O = O - T * (O * T).sum(1, keepdims=True); O /= np.linalg.norm(O, axis=1, keepdims=True); Sd = np.cross(O, T); r = curve(q.get("roll", 0), g); cr, sr = np.cos(np.radians(r))[:, None], np.sin(np.radians(r))[:, None]; N = O * cr + Sd * sr; Sd = np.cross(N, T); return 100 * g * t[-1] + q.get("v0", 10.0), g, C, Sd, N

def lock(k, S, q, fit=None, mat="Hair", mix=.55):
    mat = q.get("mat", mat)
    if "sweep" in q: q = {"v0": 1.0, "smooth": 1, "axis": (0, float(S.c[1]), S.zh - .02), **q, "path": [S.at(a, S.s_of_z(z), o_, .0) for a, z, o_ in q["sweep"]]}
    if "comb" in q: q = {**q, "path": S.comb(*q["comb"], q["tie"], q.get("lift", .012)), "axis": (0, float(S.c[1]), S.zh - .03)}
    free = "path" in q
    if free: c, g, C_, Sd_, N_ = along(S, q); c0, c1 = c[0], c[-1]; q = {"az": 0, **q}
    else: c, c0, c1 = rows(S, q)
    g = (c - c0) / (c1 - c0); nc = q.get("nc", 5); u = np.linspace(-1, 1, nc); tip, end, lean = q.get("tip", .6), q.get("end", 0.0), q.get("lean", 0.0); az, hw, off = curve(q["az"], g), curve(q["hw"], g), curve(q.get("off", .014), g); th, bu = q.get("th", .005), q.get("bulge", .004)
    s = np.clip((g - tip) / (1 - tip), 0, 1); fw = np.maximum(end, (1 - s ** q.get("sharp", 1.55)) ** q.get("whip", 1.2)); ctr = az + lean * hw * (1 - fw); hw = hw * fw; n = len(c); hem = PchipInterpolator(*zip(*q["hem"])) if "hem" in q else None; saw = q.get("saw", (0, 1)); wv = q.get("wave", (0, 0, 0)); w_ = wv[0] * np.sin(2 * math.pi * (wv[1] * g + wv[2])) * hp.step(g, .25, .65); ctr = ctr + w_; off = off + np.abs(wv[0]) * q.get("puff", .00035) * np.cos(2 * math.pi * (wv[1] * g + wv[2])) * hp.step(g, .25, .65); pin = q.get("in", 0.0); P = np.zeros((n, nc, 3)); th_ = th * np.maximum(.25, fw ** .7) * np.minimum(1, .35 + g * 4); bu_ = bu * fw * np.minimum(1, .15 + g * 5)
    def ends(i, j, a):   # under layers: the lower edge follows a hairline and is never a straight cut
        if hem is None and not saw[0]: return c[i]
        e = (S.s_of_z(float(hem(abs((a + 180) % 360 - 180)))) if hem is not None else c1) - saw[0] * (j % 2) * (1 + .6 * math.sin(j * 2.4)); return c0 + (c[i] - c0) * (e - c0) / (c1 - c0)
    for i in range(n):
        for j, x in enumerate(u):
            h_ = off[i] + bu_[i] * (1 - x * x) - .10 * th_[i] * abs(x) ** 3; p = C_[i] + Sd_[i] * (ctr[i] + hw[i] * x) + N_[i] * h_ if free else S.at(ctr[i] + hw[i] * x, ends(i, j, ctr[i] + hw[i] * x), h_, q.get("flare"), q.get("hug", 0))
            if pin: m = 1 if ctr[i] > 0 else -1; p[0] *= 1 - pin * (1 - x * m * fw[i]) / 2 * hp.step(S.zh + .025 - p[2], 0, .115)
            P[i, j] = p
    if fit is not None: P = fit(P, np.array([[off[i] + bu_[i] * (1 - x * x) for x in u] for i in range(n)]))
    nr = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); nr /= np.maximum(np.linalg.norm(nr, axis=-1, keepdims=True), 1e-12); h = np.repeat(N_[:, None], nc, 1) if free else S.hull(P); nr = nr * np.sign((nr * h).sum(-1, keepdims=True) + 1e-9); mid = nc // 2; B = P[:, mid] - nr[:, mid] * (th_ + bu_)[:, None]   # one inner ridge closes the lock
    closed = end < .02; V, F, uv, N = [], [], [], []; cx, cy, cw, ch = hp.CELLS[q["cell"]]; u0, uw = .015, .97; fl = q.get("flip", 0); LN = hp.LEN[hp.kind(q["cell"])]
    U = lambda x: cx + cw * (u0 + uw * ((x + 1) / 2 if not fl else (1 - x) / 2)); Vv = lambda c_: 1 - (cy + ch * min(.995, max(.005, c_ / LN))); fn = nr * mix + h * (1 - mix); fn /= np.linalg.norm(fn, axis=-1, keepdims=True); und = q["cell"].startswith("under"); fn = np.broadcast_to(A((.45, .60, -.66)), fn.shape) if und else fn; L_ = n - 1 if closed else n; w = nc + 1
    if und:   # a real sheet with an inside: it is seen from the front, under the chin
        nl = 2 if q.get("back", 1) else 1; I_ = P - h * max(th, .0015); a = n * nc
        for X in (P, I_)[:nl]: V += [*X.reshape(-1, 3)]; uv += [(U(x), Vv(c_)) for c_ in c for x in u]; N += [*fn.reshape(-1, 3)]
        G_ = [(i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j) for i in range(n - 1) for j in range(nc - 1)]; F = list(G_)
        if nl == 2:
            F += [tuple(a + x for x in f[::-1]) for f in G_]; e = (n - 1) * nc; F += [(e + j, e + j + 1, a + e + j + 1, a + e + j) for j in range(nc - 1)]
            F += [(i * nc, (i + 1) * nc, a + (i + 1) * nc, a + i * nc) for i in range(n - 1)] + [((i + 1) * nc + nc - 1, i * nc + nc - 1, a + i * nc + nc - 1, a + (i + 1) * nc + nc - 1) for i in range(n - 1)]
    else:
        for i in range(L_): V += [*P[i], B[i]]; uv += [(U(x), Vv(c[i])) for x in u] + [(U(0), Vv(c[i]))]; N += [*fn[i], fn[i, mid] if und else -nr[i, mid] * .5 + h[i, mid] * .5]
        if closed: V.append(P[-1, mid]); uv.append((U(lean * .0), Vv(c[-1]))); N.append(fn[-2, mid]); T = len(V) - 1
        back = q.get("back", 1)   # 0 = no inner side (long locks over an under layer), 1 = whole, 0..1 = only from that share on
        for i in range(L_ - 1):
            a = i * w; F += [(a + j, a + j + 1, a + w + j + 1, a + w + j) for j in range(nc - 1)]
            if back == 1 or (back and g[i] >= back): F += [(a + nc - 1, a + nc, a + w + nc, a + w + nc - 1), (a + nc, a, a + w, a + w + nc)]
        if closed: a = (L_ - 1) * w; F += [(a + j, a + j + 1, T) for j in range(nc - 1)] + [(a + nc - 1, a + nc, T), (a + nc, a, T)]
        else: a = (L_ - 1) * w; F += [(a + nc, a + j + 1, a + j) for j in range(nc - 1)]
    if "v_by_z" in q: za, zb, ca, cb = q["v_by_z"]; uv = [(a, Vv(float(np.interp(-p[2], [-za, -zb], [ca, cb])))) for (a, _), p in zip(uv, V)]
    v0, v1, v2 = (A(V[F[0][x]]) for x in (0, 1, 2)); flip = np.cross(v1 - v0, v2 - v0) @ nr[0, 1] < 0; F = [f[::-1] for f in F] if flip else F; V_all = V; used = sorted({x for f in F for x in f}); mp = {x: i for i, x in enumerate(used)}; V, uv, N = [V[x] for x in used], [uv[x] for x in used], [N[x] for x in used]; F = [tuple(mp[x] for x in f) for f in F]
    o = k.mesh(q.get("n", "Lock"), V, F, [mat], uv=uv, group="Hair", fix_normals=False); o.data.normals_split_custom_set_from_vertices([tuple(x / max(1e-9, np.linalg.norm(x))) for x in map(A, N)]); vg = o.vertex_groups.new(name="OutlineMask"); wt = [.35] * len(V_all) if und else np.repeat(np.maximum(.10, fw ** 1.3), w).tolist() + [.10]; [vg.add([i], wt[x], "REPLACE") for i, x in enumerate(used)]; o["front"] = [float(x) for x in P.ravel()]; o["shape"] = [n, nc]; return o

def build(k, S, locks, fit=None, **kw): return [lock(k, S, q, fit if q.get("fit", 1) else None, **kw) for q in locks]

def shadow(k, objs, face, mat, z0=1.525, zmin=None, drop=.0055, side=.0012, lift=.0006):
    """Soft anime look needs the bangs to touch the face: flat shapes just above the skin, a little lower than each lock."""
    V, F = [], []
    for o in objs:
        n, nc = o["shape"]; P = A(o["front"]).reshape(n, nc, 3); i0 = max(0, int(np.searchsorted(-P[:, nc // 2, 2], -z0)) - 1); P = P[i0:][:, [0, nc // 2, -1]]; b = len(V)
        if len(P) < 2: continue
        for i, r in enumerate(P):
            for p in r: x = p[0] + side; z = p[2] - drop; z = max(z, zmin(x)) if zmin else z; V.append((x, face(x, z) - lift, z))
        F += [(b + i * 3 + j, b + i * 3 + j + 1, b + i * 3 + j + 4, b + i * 3 + j + 3) for i in range(len(P) - 1) for j in range(2)]
    V = A(V); f = F[0]; F = [x[::-1] for x in F] if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[1] > 0 else F
    F = [x for x in F if np.linalg.norm(np.cross(V[x[2]] - V[x[0]], V[x[3]] - V[x[1]])) > 2e-9]; used = sorted({i for x in F for i in x}); mp = {x: i for i, x in enumerate(used)}
    o = k.mesh("BangShadow", V[used], [tuple(mp[i] for i in x) for x in F], [mat], uv=[(.5, .5)] * len(used), group="Hair", fix_normals=False); vg = o.vertex_groups.new(name="OutlineMask"); vg.add(list(range(len(used))), 0.0, "REPLACE"); return o

def fitter(tree, gap=.007, below=1.40, half=.105, start=1.24, soft=.010):
    """Long hair falls behind shoulders and collar as one smooth sheet. tree: BVHTree of the clothes. One height field for all locks, so layers stay in order.
    below: where hair starts to leave the neck; start: from here down it hangs straight from the most forward point above it; half: side limit in metres."""
    from scipy.ndimage import gaussian_filter, maximum_filter
    from scipy.interpolate import RegularGridInterpolator
    from mathutils import Vector
    xs, zs = np.linspace(-half, half, 43), np.linspace(.80, 1.62, 165); Y = np.full((165, 43), -.2)
    for i, z in enumerate(zs):
        if z > below: continue
        for j, x in enumerate(xs):
            h = tree.ray_cast(Vector((x, .40, z)), Vector((0, -1, 0)), .42)
            if h[0] is not None: Y[i, j] = h[0].y
    lo = zs < start; Y[lo] = np.maximum(Y[lo], np.maximum.accumulate(Y[::-1], axis=0)[::-1][lo] - .0); m = Y > -.15; base = np.where(m, Y, np.nan); lowest = np.nanmin(base); Y = np.where(m, Y, np.where(zs[:, None] > below, -.06, lowest)); Y = gaussian_filter(maximum_filter(Y, (7, 3)), (5.0, 1.6), mode="nearest"); f = RegularGridInterpolator((zs, xs), Y, bounds_error=False, fill_value=None)
    def fit(P, off):
        P = P.copy(); z = np.clip(P[..., 2], .80, 1.62); x = np.clip(P[..., 0], -half, half); t = f(np.stack([z, x], -1)) + gap + off; d = t - P[..., 1]; back = hp.step(P[..., 1], -.045, -.005) ; P[..., 1] += np.where(d > soft, d, np.where(d < -soft, 0, (d + soft) ** 2 / (4 * soft))) * back; return P
    return fit

def fan(q):
    q = dict(q); G = A(q.pop("fan"), float); n, ly, jt, wf = q.pop("count"), q.pop("layer", .004), q.pop("jit", .3), q.pop("hw_fan", [1, 1]); g = np.random.default_rng(q.pop("seed", 1)); x = (np.arange(n) + .5) / n; x[1:-1] += g.uniform(-.3, .3, max(0, n - 2)) * jt / n; x[0], x[-1] = 0, 1; f = PchipInterpolator(np.linspace(0, 1, len(G)), G, axis=0); out = []; hw = np.atleast_1d(A(q["hw"], float))
    for i, t in enumerate(x):
        P = f(t); e = 1 - .22 * jt * g.uniform(0, 1); s = np.linspace(0, 1, len(P)); P = np.stack([CubicSpline(s, P[:, c])(s * e) for c in range(3)], 1); P[1:, 2] += ly * (i % 2); w = float(np.interp(t, np.linspace(0, 1, len(wf)), wf)) * (1 + .22 * jt * g.uniform(-1, 1))
        out.append({**q, "sweep": P.tolist(), "hw": (hw * w).tolist(), "lean": q.get("lean", .5) * (1 if i % 2 or q.get("comb_lean") else -.8)})
    return out

def expand(locks):
    """Table helpers: {"mirror": 1} makes the other side too; {"ref": ...} is not used, keep specs complete."""
    out = []; locks = [x for q in locks for x in (fan(q) if "fan" in q else [q])]
    for i, q in enumerate(locks):
        q = {"n": "Lock", "flip": (i // 2) % 2, **q}; kd = hp.kind(q["cell"]); q["cell"] = q["cell"] if q["cell"] in hp.CELLS else f"{kd}{i % sum(hp.kind(c) == kd for c in hp.CELLS)}"; out.append(q)
        if q.get("mirror"):
            m = dict(q)
            if "sweep" in q: m["sweep"] = [[-a, z, o] for a, z, o in q["sweep"]]
            elif "path" in q: m["path"] = [[-x, y, z] for x, y, z in q["path"]]
            else: m["az"] = [-x for x in np.atleast_1d(q["az"])]
            if "wave" in q: m["wave"] = [-q["wave"][0], *q["wave"][1:]]
            m["lean"] = -q.get("lean", 0); m["flip"] = 1 - q["flip"]; out.append(m)
    return out
