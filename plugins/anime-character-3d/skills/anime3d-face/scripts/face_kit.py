"""Build the eyes and the painted face in Blender from an eye_paint preset. Import it in a character build, after anime3d_kit.

  F = face_kit.Face(k, sk, preset, ec=(.0405, 1.4645))        sk = skull with .face(x, z); ec = eye centre in metres
  V, Fc, lid = F.open_eyes(V, Fc)                             cut real openings into a closed head mesh (before k.mesh)
  F.finish_head(obj)                                          face UVs + shape keys on the head
  F.paint(folder)                                             pictures and materials: Face (lit + shade), Iris, EyeParts (white, lashes, brow); plain LidWall, EyeLight
  objs = F.eyes(eye_weight, head_weight)                      list of (object, part) with part "Eyes" or "Iris"

Everything that belongs to the lids moves through one function (Face.lid), so skin, lashes and lines stay together in every expression.
Layers from front to back: lashes, brow, skin, highlight, iris, white. Lengths in cm around the eye centre, dx > 0 = outward.
"""
import math, os, sys
import bpy, numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from PIL import Image
from scipy.interpolate import RegularGridInterpolator
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eye_paint as ep
A = np.array; cm = .01
# drop: upper lid lowered (cm at the middle), tilt: + lowers the outer side, low: lower lid raised, shut: "u" closed line hanging, "n" smiling arc
EXPR = dict(blink=dict(shut="u"), happy=dict(shut="n"), angry=dict(drop=.55, tilt=-.75, low=.15), sad=dict(drop=.45, tilt=.70, low=.10), relaxed=dict(drop=.95, tilt=.25, low=.28), surprised=dict(drop=-.22, tilt=0, low=-.12))
BROW = dict(happy=(.25, 0, .10), angry=(-.55, .55, -.10), sad=(.20, -.60, .0), relaxed=(.05, -.10, 0), surprised=(.60, 0, .15))       # up, tilt, extra arch
WHITE, IRIS, LIGHT = .36, .22, .13        # depth behind the skin, cm
def inside(P, poly):
    x, y = P[:, 0], P[:, 1]; r = np.zeros(len(P), bool); X, Y = poly[:, 0], poly[:, 1]; j = len(poly) - 1
    for i in range(len(poly)):
        c = (Y[i] > y) != (Y[j] > y); r ^= c & (x < (X[j] - X[i]) * (y - Y[i]) / (Y[j] - Y[i] + 1e-15) + X[i]); j = i
    return r

class Face:
    def __init__(s, k, sk, preset, ec, view=(17.2, 1.4540), expr=EXPR, skin=None):
        s.k, s.sk, s.p, s.ec, s.view, s.X = k, sk, preset, ec, view, expr; s.e = ep.Eye(preset); s.skin = {**ep.SKIN, **(skin or {})}; s.g = dict(rx=1.50, ry=1.82, x=-.06, y=.45); s.g.update(preset.get("gaze", {})); s.names = [n for n in expr if n != "blink"] + ["blink", "blinkLeft", "blinkRight"]
    y = lambda s, dx, dz: s.sk.face(s.ec[0] + dx * cm, s.ec[1] + dz * cm)
    def world(s, sd, dx, dz, back=0.0): return (sd * (s.ec[0] + dx * cm), s.y(dx, dz) + back * cm, s.ec[1] + dz * cm)
    # ---- lids ----
    def lid(s, name):
        """(upper(u), lower(u)) of an expression."""
        e = s.e; q = s.X.get(name); b = lambda u: 1 - np.abs(2 * np.clip(u, 0, 1) - 1) ** 2.4
        if not q: return e.upper, e.lower
        if q.get("shut"):
            f = (lambda u: e.base(u) - .55 * e.q["low"] * b(u)) if q["shut"] == "u" else (lambda u: e.base(u) + .75 * b(u) - .12); return f, f
        lo = lambda u: e.lower(u) + q["low"] * b(u); return (lambda u: np.maximum(e.upper(u) - (q["drop"] + q["tilt"] * (np.asarray(u) - .5)) * b(u), lo(u) + .02)), lo
    def move_skin(s, P, name):
        """New (dx, dz) of skin points; full movement at the lid edge, fading with distance."""
        up, lo = s.lid(name); e = s.e; u = np.clip(e.u(P[:, 0]), 0, 1); side = np.exp(-(np.clip(np.abs(P[:, 0]) - e.w / 2, 0, None) / .45) ** 2); a, b = P[:, 1] - e.upper(u), e.lower(u) - P[:, 1]; top = a > -b * 1.0
        d = np.where(a > b, (up(u) - e.upper(u)) * np.exp(-(np.clip(a, 0, None) / (.15 if s.X.get(name, {}).get("shut") else .80)) ** 2), (lo(u) - e.lower(u)) * np.exp(-(np.clip(b, 0, None) / .95) ** 2)); Q = P.copy(); Q[:, 1] += d * side; return Q
    def frame(s, f, u):
        h = .012; x = s.e.x(u); t = np.stack([s.e.x(u + h) - s.e.x(u - h), f(np.clip(u + h, 0, 1)) - f(np.clip(u - h, 0, 1))], -1); t = t / np.linalg.norm(t, axis=-1, keepdims=True); return np.stack([x, f(u)], -1), t, np.stack([-t[..., 1], t[..., 0]], -1)
    def move_lash(s, P, u, name, free=0.0):
        """Points fixed to the upper lid at parameter u turn with the lid; free 0..1 = how much a point keeps its own direction (lash tips)."""
        u = np.clip(u, .015, .985); p0, t0, n0 = s.frame(s.e.upper, u); up = s.lid(name)[0]; p1, t1, n1 = s.frame(up, u); d = P - p0; a, b = (d * t0).sum(-1), (d * n0).sum(-1); sh = s.X.get(name, {}).get("shut"); fr = np.broadcast_to(np.asarray(free, float), len(P))[:, None]; return p1 + (t1 * a[:, None] + n1 * (b * (.80 if sh else 1))[:, None]) * (1 - fr) + d * fr * ((1, .5) if sh else (1, 1))
    # ---- head ----
    def open_eyes(s, V, F, ring=(0, .10, .24, .46, .78)):
        """Replace the faces around each eye by rings that follow the eye outline, plus an inner wall. Returns V, F, info."""
        V = [A(v, float) for v in V]; O = s.e.outline(37); d = np.roll(O, -1, 0) - np.roll(O, 1, 0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.stack([-d[:, 1], d[:, 0]], 1); n *= np.sign((n * (O - O.mean(0))).sum(1))[:, None]; c = O.mean(0); half = (O.max(0) - O.min(0)) / 2 + ring[-1] + .80; walls = []
        for sd in (1, -1):
            loc = lambda v: A(((sd * v[0] - s.ec[0]) / cm, (v[2] - s.ec[1]) / cm)); cut = [all(V[i][1] < s.y(*(P_ := loc(V[i]))) + .004 and V[i][1] < -.006 for i in f) and np.sum(np.abs((np.mean([loc(V[i]) for i in f], 0) - c) / half) ** 4) < 1 for f in F]; ed = {}
            for f, h in zip(F, cut):
                if h:
                    for i, j in zip(f, f[1:] + f[:1]): ed.pop((j, i)) if (j, i) in ed else ed.__setitem__((i, j), 1)
            nxt = dict(ed); st = next(iter(nxt)); loop = [st[0]]; m = {i: j for i, j in ed}
            while m[loop[-1]] != loop[0]: loop.append(m[loop[-1]])
            F = [f for f, h in zip(F, cut) if not h]; P = [loc(V[i]) for i in loop]; ids = list(loop); con = [(i, (i + 1) % len(loop)) for i in range(len(loop))]; bd = A(P); sg = np.concatenate([bd + (np.roll(bd, -1, 0) - bd) * v for v in np.linspace(0, 1, 9)[:-1]]); fit = np.ones(len(O))   # squeeze the rings where the cut edge is close
            for i, (q, nn) in enumerate(zip(O, n)):
                while fit[i] > .15 and not (inside((q + nn * ring[-1] * fit[i])[None], bd)[0] and np.hypot(*(sg - q - nn * ring[-1] * fit[i]).T).min() > .10): fit[i] *= .9
            fit = np.min([np.roll(fit, v) for v in (-2, -1, 0, 1, 2)], 0)
            for r in ring:
                b0 = len(P); m_ = len(O)
                for q, nn, h in zip(O, n, fit): P.append(q + nn * r * h); w = s.world(sd, *P[-1]); ids.append(len(V)); V.append(A(w))
                con += [(b0 + i, b0 + (i + 1) % m_) for i in range(m_)]
            vv, ee, ff, ov, *_ = delaunay_2d_cdt([Vector(p) for p in P], con, [], 0, 1e-6); assert len(vv) == len(P), f"eye rings and cut edge cross at {[tuple(round(c, 2) for c in v) for v in vv[len(P):]][:6]} cm, cut edge spans {bd.min(0).round(2)} to {bd.max(0).round(2)}: use smaller rings"; back = [o[0] for o in ov]; T = A([[back[i] for i in f] for f in ff]); C = A(P)[T].mean(1); ok = inside(C, bd) & ~inside(C, O)
            for t in T[ok]: a, b, c_ = (P[i] for i in t); cr = (b[0] - a[0]) * (c_[1] - a[1]) - (b[1] - a[1]) * (c_[0] - a[0]); t = [ids[i] for i in t]; F.append(tuple(t if cr * sd > 0 else t[::-1]))
            r0 = list(range(len(V), len(V) + len(O))); V += [V[i].copy() for i in ids[len(loop):len(loop) + len(O)]]; w0 = len(V)
            for q, nn in zip(O, n): V.append(A(s.world(sd, *(q + nn * .06), WHITE + .10)))
            for i in range(len(O)): j = (i + 1) % len(O); f = (r0[i], r0[j], w0 + j, w0 + i); f = f if sd > 0 else f[::-1]; walls.append(f); F.append(f)
        w_ = set(walls); W = {i for i, f in enumerate(F) if f in w_}; used = sorted({i for f in F for i in f}); mp = {v: i for i, v in enumerate(used)}; return [V[i] for i in used], [tuple(mp[i] for i in f) for f in F], W   # points of the removed faces go too
    def uv(s, x, z): return .5 + x / cm / s.view[0], .5 + (z - s.view[1]) / cm / s.view[0]
    def keys(s, o, name, sd, new):
        """Store new positions (indices -> xyz) in the keys this expression feeds."""
        ns = [name] + ([] if name != "blink" else ["blinkLeft"] if sd > 0 else ["blinkRight"])
        for n in ns:
            if not o.data.shape_keys: o.shape_key_add(name="Basis")
            kb = o.data.shape_keys.key_blocks.get(n) or o.shape_key_add(name=n, from_mix=False); kb.value = 0
            for i, v in new.items(): kb.data[i].co = v
    def finish_head(s, o):
        me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); co = A([tuple(v.co) for v in me.vertices])
        for p in me.polygons:
                bk = max(co[i][1] for i in p.vertices) > .010
                for l in p.loop_indices: x, y, z = co[me.loops[l].vertex_index]; uv.data[l].uv = (.004, .9) if bk else np.clip(s.uv(x, z), .002, .998)
        vg = o.vertex_groups.new(name="OutlineMask"); eo = s.e.outline(37)   # use it as the Solidify vertex group: no dark line around the opening
        for i, c in enumerate(co): d = np.hypot(*(eo - ((abs(c[0]) - s.ec[0]) / cm, (c[2] - s.ec[1]) / cm)).T).min() if c[1] < 0 else 9; vg.add([i], float(ep.step(d, .3, 1.5)), "REPLACE")
        for sd in (1, -1):
            P = np.stack([(sd * co[:, 0] - s.ec[0]) / cm, (co[:, 2] - s.ec[1]) / cm], 1); hit = np.where((np.abs(P[:, 0]) < s.e.w / 2 + 1.2) & (P[:, 1] > -4.5) & (P[:, 1] < 6) & (co[:, 1] < .0))[0]
            for n in s.names:
                if n in ("blinkLeft", "blinkRight"): continue
                Q = s.move_skin(P[hit], n); new = {int(i): (co[i][0], co[i][1] + s.y(*q) - s.y(*p), s.ec[1] + q[1] * cm) for i, p, q in zip(hit, P[hit], Q) if abs(q[1] - p[1]) > 1e-4}; s.keys(o, n, sd, new)
    # ---- pictures ----
    def paint(s, folder, size=2048, extra=None, thr=.20):
        """extra(canvas) paints more on the face in metres-free cm: x = 0 at the middle of the face, z = 0 at the eye line."""
        os.makedirs(folder, exist_ok=True); w = s.view[0]; z0 = (s.view[1] - s.ec[1]) / cm; C = ep.Canvas(-w / 2, w / 2, z0 - w / 2, z0 + w / 2, size / w, s.skin["base"]); ex = s.ec[0] / cm
        for sx in (1, -1):
            C.im = ep.mul(C.im, s.skin["rose"], .40 * np.exp(-(((C.X - sx * (ex + .55)) / 1.35) ** 2 + ((C.Z + 2.95) / .78) ** 2)))
            for i in range(6): x = ex + .1 + .30 * i; q = np.linspace(0, 1, 9)[:, None]; C.im = ep.mul(C.im, s.skin["deep"], .20 * C.stroke((A((x, -2.55)) + q * (-.28, -.62)) * (sx, 1), .022 * np.sin(math.pi * np.clip(q[:, 0], .02, .98)), .014))
            ep.paint_skin(C, s.e, (sx * ex, sx), s.skin)
            for P, wd in s.e.lower_marks(): C.im = ep.over(C.im, ep.LASH["warm"], .85 * C.stroke((P - (0, .035)) * (sx, 1) + (sx * ex, 0), wd, .004))
        if extra: extra(C, ep)
        gx, gz = np.linspace(-w / 2, w / 2, 90), np.linspace(z0 - w / 2, z0 + w / 2, 90); Y = A([[s.sk.face(x * cm, s.ec[1] + z * cm) for x in gx] for z in gz]); side = RegularGridInterpolator((gz, gx), Y, bounds_error=False, fill_value=None)(np.stack([C.Z, C.X], -1)); side = ep.step(side, -.046, -.016); C.im = C.im * (1 - side[..., None]) + ep.rgb(s.skin["base"]) * side[..., None]; lit = np.clip(C.im, 0, 1); shade = np.clip(lit * ep.rgb(s.skin.get("shade", "f7cbc0")), 0, 1); sv = lambda n, a: (Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(folder, n + ".png")), bpy.data.images.load(os.path.join(folder, n + ".png"), check_existing=True))[1]
        s.tex = {}
        def mat(n, a, b=None, t=.2):
            i = sv(n.lower(), a); i.pack(); m = s.k.toon(n, "ffffff", "ffffff", img=i, outline=0); m["export_texture"] = i.name; s.tex[n] = i
            if b is not None:   # two-tone: lit and shade picture, split by the light
                j = sv(n.lower() + "_shade", b); j.pack(); m["export_shade_texture"] = j.name; m["export_outline"] = .0009; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; t2, g, d, mr, mx = N("ShaderNodeTexImage"), N("ShaderNodeNewGeometry"), N("ShaderNodeVectorMath"), N("ShaderNodeMapRange"), N("ShaderNodeMix"); mx.data_type = "RGBA"; t2.image = j; d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = tuple(s.k.LIGHT); mr.inputs[1].default_value, mr.inputs[2].default_value = 2 * t - 1 - .05, 2 * t - 1 + .05
                t1 = next(x for x in nt.nodes if x.type == "TEX_IMAGE" and x != t2); em = next(x for x in nt.nodes if x.type == "EMISSION"); L(g.outputs["Normal"], d.inputs[0]); L(d.outputs["Value"], mr.inputs[0]); L(mr.outputs[0], mx.inputs["Factor"]); L(t2.outputs[0], mx.inputs[6]); L(t1.outputs[0], mx.inputs[7]); L(mx.outputs[2], em.inputs[0])
            return m
        mat("Face", lit, shade, thr); mat("Iris", ep.iris(s.p, 1024))
        W = ep.Canvas(-3, 3, -2.4, 3.6, 512 / 6, "fffdfb"); big = ep.Eye(s.p); u = np.clip(big.u(W.X), 0, 1); W.im = ep.mul(W.im, "d3bccb", .90 * (1 - ep.step(big.upper(u) - W.Z, .12, .66))); W.im = ep.mul(W.im, "f1cfc8", .60 * ep.step(np.abs(W.X) / (big.w / 2), .60, 1.0)); r = np.hypot((W.X - s.g["x"]) / s.g["rx"], (W.Z - s.g["y"]) / s.g["ry"]); W.im = ep.mul(W.im, "b99aa6", .45 * np.exp(-(np.clip(r - 1, 0, None) / .07) ** 2)); parts = np.ones((512, 1024, 3)); parts[:, :512] = W.im[:512, :512]
        lc = {**ep.LASH, **s.p.get("lash_colour", {})}; U, T = np.meshgrid((np.arange(512) + .5) / 512, 1 - (np.arange(256) + .5) / 256); c = ep.ramp(U, [(0, lc["warm"]), (.22, lc["dark"]), (.78, lc["dark"]), (1, lc["warm"])]); c = c + (ep.rgb(lc["sheen"]) - c) * (.60 * np.exp(-(((U - .46) / .20) ** 2 + ((T - .52) / .16) ** 2)))[..., None]; c = c + (ep.rgb(lc["warm"]) - c) * (.5 * (1 - ep.step(T, 0, .2)))[..., None]; parts[:256, 512:] = c
        U = np.linspace(0, 1, 512)[None].repeat(256, 0); parts[256:, 512:] = ep.ramp(U, [(0, s.skin["base"]), (.05, s.p.get("brow_edge", "b59a97")), (.26, s.p.get("brow_colour", "6b4a45")), (1, s.p.get("brow_colour", "6b4a45"))]); mat("EyeParts", parts); w_ = s.skin.get("wall", "edbfae"); s.k.toon("EyeLight", "ffffff", "ffffff", outline=0); s.k.toon("LidWall", w_, w_, outline=0)
    # ---- eye parts ----
    PLACE = dict(EyeWhite=(0, 0, .5, 1), Lash=(.5, .5, .5, .5), Brow=(.5, 0, .5, .5))   # corner and size inside the EyeParts picture
    def strip(s, name, sd, rows, mat, uv, back):
        """rows: list of point rows [m, n, 2], back: [m, n] cm in front of (-) the skin."""
        x0, y0, xw, yh = s.PLACE[mat]; fit = lambda v, a, w: a + w * min(max(float(v), .006), .994); m, n = len(rows), len(rows[0]); V = [s.world(sd, *rows[i][j], back[i][j]) for i in range(m) for j in range(n)]; F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]; return s.k.mesh(name, V, [f if sd > 0 else f[::-1] for f in F], ["EyeParts"], uv=[(fit(uv[i][j][0], x0, xw), fit(uv[i][j][1], y0, yh)) for i in range(m) for j in range(n)], fix_normals=False, group="Face")
    def eyes(s, eye_weight, head_weight):
        e, k, out = s.e, s.k, []
        for sd in (1, -1):
            ew = eye_weight(sd); U = np.linspace(-.03, 1.03, 13); g = np.linspace(0, 1, 5); rows = [np.stack([e.x(U), e.lower(np.clip(U, 0, 1)) - .30 + (e.upper(np.clip(U, 0, 1)) - e.lower(np.clip(U, 0, 1)) + .60) * v], 1) for v in g]; w = s.strip("White", sd, rows, "EyeWhite", [[(.5 + p[0] / 6, (p[1] + 2.4) / 6) for p in r] for r in rows], np.full((5, 13), WHITE)); k.weight(w, head_weight); out.append((w, "Eyes"))
            # iris: a shallow bowl, so the eye keeps looking at you from the side
            NA, NR = 32, 4; ra, th = np.linspace(0, 1, NR + 1), np.linspace(0, 2 * math.pi, NA + 1)[:-1]; G = s.g; V, uv = [s.world(sd, G["x"], G["y"], IRIS + .04)], [(.5, .5)]
            for r in ra[1:]:
                for t in th: a, b = r * math.sin(t), r * math.cos(t); V.append(s.world(sd, G["x"] + a * G["rx"], G["y"] + b * G["ry"], IRIS + .04 - .10 * r * r)); uv.append((.5 + sd * a / 2.12, .5 + b / 2.12))
            F = [(0, 1 + i, 1 + (i + 1) % NA) for i in range(NA)] + [(1 + r * NA + i, 1 + (r + 1) * NA + i, 1 + (r + 1) * NA + (i + 1) % NA, 1 + r * NA + (i + 1) % NA) for r in range(NR - 1) for i in range(NA)]; o = k.mesh("Iris", V, [f[::-1] if sd > 0 else f for f in F], ["Iris"], uv=uv, fix_normals=False, group="Face"); k.weight(o, ew); out.append((o, "Iris"))
            for h in ep.highlights(s.p):   # same side of both eyes, as if one window lit them
                q = h * (sd * G["rx"], G["ry"]) + (G["x"], G["y"]); V = [s.world(sd, *q.mean(0), LIGHT)] + [s.world(sd, *p, LIGHT) for p in q]; n = len(q); F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]; o = k.mesh("Light", V, F, ["EyeLight"], uv=[(.5, .5)] * len(V), fix_normals=False, group="Face"); k.weight(o, ew); out.append((o, "Iris"))
            # upper lashes: they stand off the skin, more toward the outer side
            lo, hi = e.band(); n = len(lo); ku = np.concatenate([e.end * np.linspace(0, 1, 90) ** 1.15, np.full(n - 90, e.end)]); j = np.unique(np.r_[np.arange(0, 90, 3), np.arange(89, n, 2), n - 1]); lo, hi, ku = lo[j], hi[j], ku[j]; cu = np.linspace(0, 1, len(j)); st = .04 + .20 * ep.step(cu, .05, .75); parts = []
            rows = [lo + (hi - lo) * v for v in (0, .5, 1)]; o = s.strip("Lash", sd, rows, "Lash", [[(np.clip(c, .01, .99), v) for c in cu] for v in (.02, .5, .98)], [-.03 - .3 * st, -.04 - st, -.02 - .75 * st]); fw = np.clip((j - 89) / (n - 90), 0, 1) ** .7; parts.append((o, [(r, ku, fw) for r in rows]))
            for (u, *_), q in zip(s.p.get("lash", {}).get("spikes", []), e.spikes()):
                m = len(q) // 2; a, b = q[:m], q[m:][::-1]; f = np.linspace(0, 1, m); b0 = .07 + .20 * ep.step(u, .05, .75); rows = [a[::2], b[::2]]; f = f[::2]; o = s.strip("Point", sd, rows, "Lash", [[(np.clip(.15 + .60 * u, 0, 1), .85)] * len(f)] * 2, [-(b0 + .12 * f)] * 2); parts.append((o, [(r, np.full(len(r), u * e.end), .75 * f) for r in rows]))
            for o, rw in parts:
                k.weight(o, head_weight); P, uu, fr = (np.concatenate(q) for q in zip(*rw)); co = A([tuple(v.co) for v in o.data.vertices]); off = co[:, 1] - A([s.y(*p) for p in P])
                for nme in s.X: Q = s.move_lash(P, uu, nme, fr); s.keys(o, nme, sd, {i: (sd * (s.ec[0] + q[0] * cm), s.y(*q) + off[i], s.ec[1] + q[1] * cm) for i, q in enumerate(Q)})
                out.append((o, "Eyes"))
            P, wd = e.outer_line(); r = ep.ribbon(P, wd); m = len(P); rows = [r[:m][::2], r[m:][::-1][::2]]; o = s.strip("Outer", sd, rows, "Lash", [[(.99, .02)] * len(rows[0])] * 2, [np.full(len(rows[0]), -.03)] * 2); k.weight(o, head_weight); Pn = np.concatenate(rows)
            for nme in s.X:
                Q = s.move_skin(np.concatenate([P[::2], P[::2]]), nme); c = np.concatenate([P[::2], P[::2]]); f = .25 if s.X[nme].get("shut") else 1; Q[:, 1] = s.lid(nme)[0](np.clip(e.u(Q[:, 0]), 0, 1)) if s.X[nme].get("shut") else Q[:, 1]; Q = Q + (Pn - c) * f; s.keys(o, nme, sd, {i: s.world(sd, *q, -.03) for i, q in enumerate(Q)})
            out.append((o, "Eyes")); a, b = e.brow(25); kk = np.linspace(0, 1, 25); rows = [a, b]; o = s.strip("Brow", sd, rows, "Brow", [[(np.clip(c, .004, .996), .5) for c in kk]] * 2, [np.full(25, -.06)] * 2); k.weight(o, head_weight)
            for nme, (dz, tl, ar) in BROW.items(): Q = np.concatenate(rows).copy(); c = np.concatenate([kk, kk]); Q[:, 1] += dz + tl * (c - .4) + ar * (1 - (2 * c - 1) ** 2); s.keys(o, nme, sd, {i: s.world(sd, *q, -.06) for i, q in enumerate(Q)})
            out.append((o, "Eyes"))
        return out
