#!/usr/bin/env python3
"""Paint original anime eyes from a description. No Blender needed. The same curves drive the 3D build (face_kit.py).

  python3 eye_paint.py sheet PRESETS.json OUT.png [--only a,b]     one finished eye pair per preset
  python3 eye_paint.py iris  PRESETS.json NAME OUT.png [--size 2048]

A preset has: shape (outline of the opening), iris (colours, pattern, pupil), light (highlights), lash, fold, brow. See assets/eye_presets.json.
Units: cm on a head 25 cm high. dx > 0 = outward (toward the ear), z up, origin = eye centre. Colours: sRGB hex.
"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import distance_transform_edt, gaussian_filter

rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) if isinstance(h, str) else np.asarray(h, float)
def step(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def over(im, col, a): a = np.asarray(a)[..., None]; return im * (1 - a) + (rgb(col) if isinstance(col, (str, list, tuple)) else col) * a
def mul(im, col, a): a = np.asarray(a)[..., None]; return im * (1 - a + a * rgb(col))
def screen(im, col, a): a = np.asarray(a)[..., None]; return 1 - (1 - im) * (1 - a * rgb(col))
def ramp(v, stops): v0 = [s[0] for s in stops]; C = np.array([rgb(s[1]) for s in stops]); return np.stack([PchipInterpolator(v0, C[:, i])(np.clip(v, v0[0], v0[-1])) for i in range(3)], -1)

# ---------- outline of the eye ----------
class Eye:
    """Curves of one eye. shape: w width, up / low lid heights above / below the corner line, tilt outer corner height minus inner, apex position of the highest point 0 inner .. 1 outer, flat / flat_out boxiness of the inner / outer half of the upper lid (2 = arc, 4 = box), low_apex, low_flat."""
    def __init__(s, p):
        s.p = p; q = dict(w=4.6, up=2.2, low=1.05, tilt=.25, apex=.50, flat=2.1, flat_out=3.0, low_apex=.54, low_flat=2.6); q.update(p.get("shape", {})); s.q = q; s.w = q["w"]
    @staticmethod
    def _arc(u, apex, n, n_out=None):
        """0 at both ends, 1 at apex. n: 2 = arc, 4 = box; n_out for the outer side."""
        u = np.clip(u, 0, 1); a = np.where(u < apex, (apex - u) / apex, (u - apex) / (1 - apex)); return 1 - a ** np.where(u < apex, n, n if n_out is None else n_out)
    def base(s, u): return (np.asarray(u) - .45) * s.q["tilt"]
    def x(s, u): return (np.asarray(u) - .5) * s.w
    def u(s, x): return np.asarray(x) / s.w + .5
    def upper(s, u): return s.base(u) + s.q["up"] * s._arc(np.asarray(u, float), s.q["apex"], s.q["flat"], s.q["flat_out"])
    def lower(s, u): return s.base(u) - s.q["low"] * s._arc(np.asarray(u, float), s.q["low_apex"], s.q["low_flat"])
    def outline(s, n=60): u = (1 - np.cos(np.linspace(0, math.pi, n))) / 2; return np.concatenate([np.stack([s.x(u), s.upper(u)], 1), np.stack([s.x(u), s.lower(u)], 1)[::-1][1:-1]])

    def band(s, n=90):
        """Upper lash band as (lower edge, upper edge) point lists, inner to outer, wing included. It leaves the lid at `end` and runs out into the wing."""
        L = dict(thick=.36, inner=.05, peak=.74, end=.93, tail=.55, tail_up=.05, lift=.05); L.update(s.p.get("lash", {})); s.end = L["end"]; u = L["end"] * (np.linspace(0, 1, n)) ** 1.15; P = np.stack([s.x(u), s.upper(u)], 1); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); nrm = np.stack([-d[:, 1], d[:, 0]], 1)
        t = PchipInterpolator([0, .10, .32, L["peak"], L["end"]], [.015, L["inner"] + .22 * L["thick"], .74 * L["thick"], L["thick"], .92 * L["thick"]])(u); lo = P - nrm * (L["lift"] * step(u, 0, .2))[:, None]; hi = P + nrm * t[:, None]
        if L["tail"] > 0:   # wing: the upper edge flows on in its own direction, the lower edge turns back under it
            tip = np.array([hi[-1][0] + L["tail"], hi[-1][1] - .42 * L["tail"] + L["tail_up"]]); k = np.linspace(0, 1, 18)[1:, None]; bz = lambda a, c, b: (1 - k) ** 2 * a + 2 * k * (1 - k) * c + k * k * b
            c2 = hi[-1] + d[-1] * .40 * L["tail"]; c1 = lo[-1] + d[-1] * .22 + (.30 * L["tail"], -.06); lo = np.concatenate([lo, bz(lo[-1], c1, tip)]); hi = np.concatenate([hi, bz(hi[-1], c2, tip)])
        return lo, hi
    def spikes(s):
        """Lash points that grow out of the band: closed outlines. lash.spikes = [[u, length, width, rise], ...]; rise 0 = along the lid, 1 = straight away from it; they curl upward."""
        out = []; lo, hi = s.band()
        for u, ln, wd, rise in s.p.get("lash", {}).get("spikes", []):
            i = int(np.clip(u, 0, 1) * 89); d = hi[min(i + 2, 89)] - hi[max(i - 2, 0)]; a0 = math.atan2(d[1], d[0]); b = hi[i] * .62 + lo[i] * .38; k = np.linspace(0, 1, 16); sg = 1 if u > .3 else -1; a = (a0 if sg > 0 else a0 + math.pi) + sg * rise * (math.pi / 2) + sg * .75 * k
            ax = np.stack([np.cos(a), np.sin(a)], 1); c = b + np.concatenate([[[0, 0]], np.cumsum(ax[1:] * ln / 15, 0)]); nn = np.stack([-ax[:, 1], ax[:, 0]], 1); wv = (wd * np.sin(math.pi * np.clip(k, 0, 1) ** .42) ** .9)[:, None]; out.append(np.concatenate([c + nn * wv, (c - nn * wv)[::-1]]))
        return out
    def outer_line(s):
        """Soft line that closes the outer side from the band down to the lower lid."""
        lo, hi = s.band(); i = 89; st_ = lo[i - 6] * .45 + hi[i - 6] * .55; u = np.linspace(s.end, 1, 24); P = np.stack([s.x(u), s.upper(u)], 1); g = np.linspace(0, 1, 24)[:, None]; P = P + (st_ - P[0]) * (1 - g) ** 2.2; v = np.linspace(1, s.p.get("lash", {}).get("outer_to", .84), 22)[1:]; P = np.concatenate([P, np.stack([s.x(v), s.lower(v)], 1)]); P[:, 0] += .02
        k = np.linspace(0, 1, len(P)); return P, s.p.get("lash", {}).get("outer", .075) * (1 - k) ** .9
    def lower_marks(s):
        """Lower lash line and its small points, as (path, widths)."""
        L = dict(low_line=.026, low_from=.40, low_spikes=[]); L.update(s.p.get("lash", {})); u = np.linspace(L["low_from"], .90, 24); k = np.linspace(0, 1, 24); out = [(np.stack([s.x(u), s.lower(u) - .03], 1), L["low_line"] * np.sin(math.pi * np.clip(k * .82 + .06, 0, 1)) ** .8)]
        for v, ln, lean in L["low_spikes"]: b = np.array([s.x(v), s.lower(v) - .02]); q = np.linspace(0, 1, 8); out.append((np.stack([b[0] + lean * ln * q ** 1.3, b[1] - ln * q], 1), .035 * (1 - q) ** .8))
        return out
    def folds(s):
        """Eyelid fold lines as (path, widths). fold: gap above the lid, start, end, width; second = short inner accent."""
        f = dict(gap=.72, start=.07, end=.90, width=.040, second=True); f.update(s.p.get("fold", {})); u = np.linspace(f["start"], f["end"], 40); k = np.linspace(0, 1, 40); g = f["gap"] * (.55 + .45 * np.sin(math.pi * np.clip(k * .9 + .05, 0, 1))) + .30 * k ** 6; out = [(np.stack([s.x(u) + .06 * k, s.upper(u) * 1.0 + g], 1), f["width"] * np.sin(math.pi * np.clip(k, .02, .98)) ** .7)] if f["width"] else []
        if f["second"]: v = np.linspace(.02, .26, 16); q = np.linspace(0, 1, 16); out.append((np.stack([s.x(v), s.upper(.24) + f["gap"] * 1.1 + .26 * q ** .8 + .1], 1), .045 * np.sin(math.pi * np.clip(q, .02, .98))))
        return out
    def brow(s, n=40):
        """Brow outline (upper edge, lower edge). brow: height, tilt, arch, thick, length, peak."""
        b = dict(height=3.9, tilt=.0, arch=.38, thick=.30, length=4.3, peak=.62, shift=.15); b.update(s.p.get("brow", {})); k = np.linspace(0, 1, n); x = -b["length"] / 2 + b["length"] * k + b["shift"]; z = b["height"] + b["tilt"] * (k - .4) + b["arch"] * s._arc(k, b["peak"], 2.0); t = b["thick"] / 2 * PchipInterpolator([0, .06, .30, .7, 1], [.45, .85, 1, .62, .03])(k); return np.stack([x, z + t], 1), np.stack([x, z - t], 1)

# ---------- canvas in cm ----------
class Canvas:
    def __init__(s, x0, x1, z0, z1, ppc=150, bg="fff0e6"): s.x0, s.z1, s.k = x0, z1, ppc; s.W, s.H = int((x1 - x0) * ppc), int((z1 - z0) * ppc); s.im = np.ones((s.H, s.W, 3)) * rgb(bg); g = np.mgrid[0:s.H, 0:s.W]; s.X = x0 + (g[1] + .5) / ppc; s.Z = z1 - (g[0] + .5) / ppc
    def mask(s, pts, blur=0, ss=3):
        """Filled outline, antialiased. blur in cm."""
        m = Image.new("L", (s.W * ss, s.H * ss)); ImageDraw.Draw(m).polygon([((x - s.x0) * s.k * ss, (s.z1 - z) * s.k * ss) for x, z in np.asarray(pts)], fill=255); m = np.asarray(m.resize((s.W, s.H), Image.BOX), float) / 255; return gaussian_filter(m, blur * s.k) if blur else m
    def stroke(s, path, width, blur=0): return s.mask(ribbon(path, width), blur)
def ribbon(path, width):
    P = np.asarray(path, float); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; n = np.stack([-d[:, 1], d[:, 0]], 1) * (np.broadcast_to(np.asarray(width, float), len(P))[:, None]); return np.concatenate([P + n, (P - n)[::-1]])

# ---------- iris ----------
def iris(p, size=1024):
    """RGB picture of the iris, disc of radius 1 in a square of +-1.06. Everything but the crisp highlights, which stay separate."""
    c = dict(top="2a1510", dark="4a2413", mid="9a5a24", low="e0a04a", glow="ffe2a0", rim="2c1410", pupil="1c0d0c", sky="5a6a9a", pattern="fibre", pupil_shape="round", pupil_size=.30, pupil_y=.02, shadow=.42, seed=3, detail=1.0); c.update(p.get("iris", {})); rg = np.random.default_rng(c["seed"]); C = Canvas(-1.06, 1.06, -1.06, 1.06, size / 2.12, c["mid"]); X, Y = C.X, C.Z; r = np.hypot(X, Y); th = np.arctan2(X, -Y); dt = c["detail"]
    low = step(-Y, -.25, .75)                                                          # 0 top .. 1 bottom
    im = ramp(-Y + .10 * np.cos(2 * th) * r, [(-1, c["top"]), (-.42, c["dark"]), (.12, c["mid"]), (.62, c["low"]), (1, c["low"])]); im = mul(im, c["mid"], .30 * step(r, .55, .95) * low)
    def rays(n, r0, r1, wd, jit, bias=0.0):                                                       # hand-drawn tapering strokes
        m = np.zeros_like(r); I = Image.new("L", (C.W * 2, C.H * 2)); d = ImageDraw.Draw(I); q = lambda P: [((x + 1.06) * C.k * 2, (1.06 - y) * C.k * 2) for x, y in P]
        for i in range(n):
            a = 2 * math.pi * (i + rg.uniform(-jit, jit)) / n; a0, a1 = r0 + rg.uniform(0, .10), r1 + rg.uniform(-.16, .06); b = a + rg.uniform(-.05, .05); k = np.linspace(0, 1, 7); rr = a0 + (a1 - a0) * k; aa = a + (b - a) * k; P = np.stack([np.sin(aa) * rr, -np.cos(aa) * rr], 1); d.polygon(q(ribbon(P, wd * rg.uniform(.5, 1.3) * (np.sin(math.pi * np.clip(k * .92 + .05, 0, 1)) if bias == 0 else (1 - k) if bias < 0 else k + .02))), fill=int(rg.uniform(110, 255)))
        return np.asarray(I.resize((C.W, C.H), Image.BOX), float) / 255
    pat = c["pattern"]
    if pat in ("fibre", "facet", "petal"): im = mul(im, c["dark"], .55 * dt * gaussian_filter(rays(64, .94, .60, .016, .4, -1), .6) * (1 - .35 * low)); im = screen(im, c["glow"], .42 * dt * gaussian_filter(rays(52, .40, .84, .011, .45), .8) * (.12 + .88 * low))
    if pat == "facet":                                                                           # folded-paper planes: each lower facet has its own tone
        A = np.linspace(-1.75, 1.75, 10) + rg.uniform(-.05, .05, 10); R = [.40, .66, .93]
        for i in range(9):
            for j in range(2):
                a, b = A[i], A[i + 1]; m_ = (a + b) / 2; pol = lambda a_, r_: (math.sin(a_) * r_, -math.cos(a_) * r_); z = [pol(a, R[j]), pol(m_, R[j + 1] if j == 0 else R[j + 1]), pol(b, R[j])] if (i + j) % 2 == 0 else [pol(a, R[j + 1]), pol(m_, R[j]), pol(b, R[j + 1])]
                w = float(np.clip(math.cos(m_) * .9 + .25, 0, 1)); im = screen(im, c["glow"], C.mask(z, .012) * rg.uniform(.08, .40) * w); im = screen(im, c["glow"], (C.stroke(np.array([z[0], z[1]]), .006, .003) + .6 * C.stroke(np.array([z[1], z[2]]), .004, .003)).clip(0, 1) * .16 * w)
    if pat == "petal":
        for i in range(11): a = -1.7 + 3.4 * i / 10; w = max(0, math.cos(a)) * .8 + .1; k = np.linspace(0, 1, 14); rr = .46 + .40 * k; P = np.stack([np.sin(a + .02 * k) * rr, -np.cos(a) * rr], 1); im = screen(im, c["glow"], C.stroke(P, .078 * np.sin(math.pi * k ** .8), .012) * .5 * w)
    if pat == "ring":
        for R0, wd, s_ in ((.56, .020, .6), (.70, .010, .45), (.84, .026, .5)): im = screen(im, c["glow"], np.exp(-((r - R0) / wd) ** 2) * s_ * (.15 + .85 * low))
    if pat == "star":
        for i in range(34): a, R0, s_ = rg.uniform(-2.6, 2.6), rg.uniform(.42, .88), rg.uniform(.008, .026); im = screen(im, c["glow"], np.exp(-(((X - math.sin(a) * R0) ** 2 + (Y + math.cos(a) * R0) ** 2) / s_ ** 2)) * rg.uniform(.4, 1))
        im = screen(im, c["low"], .55 * step(.25 * np.sin(3 * th + 1) + .5 * np.sin(5 * X + 3 * Y) + .4 * low, .15, .9) * step(r, .3, .6))
    if pat == "glass": im = screen(im, c["glow"], .50 * step(r, .50, .52) * (1 - step(r, .80, .84)) * step(np.cos(th * 1.0), .15, .75)); im = mul(im, c["dark"], .4 * np.exp(-((r - .48) / .03) ** 2))
    im = screen(im, c["glow"], .62 * step(-Y, .15, .95) * np.exp(-((r - .74) / .20) ** 2)); im = screen(im, c["glow"], .28 * np.exp(-((X / .42) ** 2 + ((Y + .62) / .22) ** 2)))   # light pooled at the bottom
    # pupil with a soft lighter ring below it
    ps, py = c["pupil_size"], c["pupil_y"]; dx, dy = X / ps, (Y - py) / ps
    d = {"round": np.hypot(dx, dy / 1.12), "oval": np.hypot(dx / .78, dy / 1.35), "slit": np.hypot(dx / (.34 * np.sqrt(np.clip(1 - (dy / 1.75) ** 2, .02, 1)) + .02), 0 * dy) * (np.abs(dy) < 1.75) + 9 * (np.abs(dy) >= 1.75), "ring": np.hypot(dx, dy / 1.1), "star": np.hypot(dx, dy) * (1 + .34 * np.cos(4 * np.arctan2(dy, dx) + math.pi)) * 1.0}[c["pupil_shape"]]
    im = screen(im, c["low"], .55 * np.exp(-((d - 1.30) / .20) ** 2) * (.25 + .75 * step(-Y, -.3, .4))); im = over(im, c["pupil"], (1 - step(d, .88, 1.10)) * .97); im = screen(im, c["mid"], .55 * (1 - step(np.hypot(dx / .75, (dy + .52) / .42), .2, 1.0)) * (d < 1))
    if c["pupil_shape"] == "ring": im = over(im, c["low"], (1 - step(np.abs(d - .52), .10, .20)) * .8)
    # shadow of the upper lid with an uneven hand-painted edge, then cool light reflected in the dark
    edge = c["shadow"] - .16 * X ** 2 + .035 * np.sin(7 * X + c["seed"]) + .020 * np.sin(17 * X + 2 * c["seed"]); sh = step(Y, edge - .10, edge + .16); im = mul(im, c["top"], .72 * sh); im = mul(im, c["dark"], .45 * step(Y, edge - .42, edge + .05))
    sky = np.exp(-((X / .74) ** 2 + ((Y - .66) / .24) ** 2) ** 1.6); im = screen(im, c["sky"], .62 * sky); im = screen(im, c["sky"], .22 * np.exp(-((r - .86) / .06) ** 2) * step(np.abs(np.sin(th)), .55, .95) * step(Y, -.35, .4))
    rimw = .085 + .055 * step(Y, -.6, .8) + .010 * np.sin(5 * th + 1) + .006 * np.sin(11 * th); im = over(im, c["rim"], .92 * step(r, 1 - rimw * 1.5, 1 - rimw * .35)); im = screen(im, c["low"], .22 * np.exp(-((r - (1 - rimw * 1.75)) / .025) ** 2) * low)
    im = over(im, gaussian_filter(im, (size * .004, size * .004, 0)), .25 + 0 * r); return np.clip(im, 0, 1)
def highlights(p):
    """Crisp highlights as outlines in iris units (disc radius 1), same side on both eyes. light: [[kind, x, y, rx, ry, turn], ...], kind ellipse | soft_square | spark | dot"""
    out = []
    for kd, x, y, a, b, t in p.get("light", [["ellipse", -.36, .50, .27, .22, .35], ["ellipse", .40, -.42, .11, .13, .3]]):
        k = np.linspace(0, 2 * math.pi, 48, endpoint=False)
        if kd == "spark": q = np.abs(np.cos(k)) ** 3.2 * np.sign(np.cos(k)), np.abs(np.sin(k)) ** 3.2 * np.sign(np.sin(k))
        elif kd == "soft_square": q = np.abs(np.cos(k)) ** .62 * np.sign(np.cos(k)), np.abs(np.sin(k)) ** .62 * np.sign(np.sin(k))
        else: q = np.cos(k), np.sin(k)
        X, Y = q[0] * a, q[1] * b; out.append(np.stack([x + X * math.cos(t) - Y * math.sin(t), y + X * math.sin(t) + Y * math.cos(t)], 1))
    return out

# ---------- skin around the eye, shared by the 2D sheet and the 3D face texture ----------
SKIN = dict(base="fff1e6", warm="fad2bd", rose="f5aaa0", deep="d98a78", line="8a4a40")
def paint_skin(C, eye, side_x, k=SKIN, fold=True):
    """Warm lid shadow, socket colour, fold lines and lower lid tint. side_x: canvas x of the eye centre and sign, e.g. (4.2, 1)."""
    cx, sg = side_x; T = lambda P: np.asarray(P) * (sg, 1) + (cx, 0); U = (C.X - cx) * sg; m = C.mask(eye.outline() * (sg, 1) + (cx, 0)) > .5; D = distance_transform_edt(~m) / C.k; h = C.Z - eye.base(np.clip(eye.u(U), 0, 1)); up = step(h, -.3, 1.3); E = lambda s_: np.exp(-(D / s_) ** 2)
    C.im = mul(C.im, k["warm"], (.50 * E(.55) + .20 * E(1.3)) * up); C.im = mul(C.im, k["rose"], .24 * E(.38) * step(U, .2 * eye.w, .5 * eye.w)); C.im = mul(C.im, k["rose"], .14 * E(.28) * step(-U, .36 * eye.w, .5 * eye.w))
    C.im = mul(C.im, k["rose"], .34 * E(.20) * (1 - up)); C.im = screen(C.im, "fff2e2", .55 * np.exp(-((D - .42) / .16) ** 2) * (1 - step(h, -1.2, -.2)))   # bright strip under the lower lid
    if fold:
        for i, (P, w) in enumerate(eye.folds()): C.im = mul(C.im, k["warm"], .5 * C.stroke(T(P) - (0, .05), w * 2.2, .07)); C.im = mul(C.im, k["deep"], .80 * C.stroke(T(P), w * .55 + .004, .012)); C.im = mul(C.im, k["line"], (.55 if i == 0 else .3) * C.stroke(T(P), w * .28, .005))
def paint_white(C, eye, cx, sg, tint="d9c3cf"):
    U = (C.X - cx) * sg; u = np.clip(eye.u(U), 0, 1); m = C.mask(eye.outline() * (sg, 1) + (cx, 0)); W = np.ones_like(C.im) * rgb("fffdfb"); W = mul(W, tint, .85 * (1 - step(eye.upper(u) - C.Z, .10, .62))); W = mul(W, "f3d6cf", .55 * step(np.abs(U) / (eye.w / 2), .62, 1.0)); C.im = C.im * (1 - m[..., None]) + W * m[..., None]; return m
LASH = dict(dark="2a1a1f", warm="7a3f3a", sheen="7d5a5c")
def paint_eye(C, p, cx, sg, brow=True):
    e = Eye(p); T = lambda P: np.asarray(P) * (sg, 1) + (cx, 0); lc = {**LASH, **p.get("lash_colour", {})}; paint_skin(C, e, (cx, sg)); m = paint_white(C, e, cx, sg); g = dict(rx=1.50, ry=1.82, x=-.06, y=.45); g.update(p.get("gaze", {})); X, Y = (C.X - cx - sg * g["x"]) / g["rx"], (C.Z - g["y"]) / g["ry"]; r = np.hypot(X, Y)
    I = iris(p, 900); n = I.shape[0]; ix = np.clip(((X + 1.06) / 2.12 * n), 0, n - 1).astype(int); iy = np.clip(((1.06 - Y) / 2.12 * n), 0, n - 1).astype(int); aa = 1 / (C.k * g["rx"]); a = (1 - step(r, 1 - aa, 1 + aa)) * m; C.im = mul(C.im, "b99aa6", .35 * m * np.exp(-(np.clip(r - 1, 0, None) / .06) ** 2) * (r > .98)); C.im = C.im * (1 - a[..., None]) + I[iy, ix] * a[..., None]
    for h in highlights(p): q = h * (g["rx"], g["ry"]) + (cx + sg * g["x"], g["y"]); C.im = screen(C.im, p.get("iris", {}).get("glow", "ffe2a0"), .35 * C.mask(q, .10) * m); C.im = over(C.im, "ffffff", C.mask(q, .006) * m)
    lo, hi = e.band(); band = np.concatenate([lo, hi[::-1]]); u = e.u((C.X - cx) * sg); C.im = mul(C.im, lc["warm"], .55 * C.mask(T(band) - (0, .07), .05) * m); col = ramp(np.clip(u, 0, 1.1), [(0, lc["warm"]), (.22, lc["dark"]), (.80, lc["dark"]), (1.1, lc["warm"])]); d = C.Z - e.upper(np.clip(u, 0, 1)); sheen = np.exp(-(((u - .50) / .20) ** 2 + ((d - .16) / .07) ** 2)); col = col + (rgb(lc["sheen"]) - col) * (.55 * sheen)[..., None]
    P, w = e.outer_line(); C.im = over(C.im, lc["warm"], .92 * C.stroke(T(P), w))
    C.im = over(C.im, col, C.mask(T(band)))
    for q in e.spikes(): C.im = over(C.im, col, C.mask(T(q)))
    for P, w in e.lower_marks(): C.im = over(C.im, lc["warm"], .9 * C.stroke(T(P), w))
    if brow: a, b = e.brow(); q = T(np.concatenate([a, b[::-1]])); kx = np.clip(((C.X - cx) * sg + 2.2) / 4.4, 0, 1); C.im = over(C.im, p.get("brow_colour", "6b4a45"), C.mask(q, .018) * (.35 + .65 * step(kx, .0, .28)))
def pair(p, ppc=110, gap=None):
    sp = p.get("spacing", 8.1) / 2; C = Canvas(-sp - 3.6, sp + 3.6, -2.7, 5.0, ppc, SKIN["base"])
    for sx in (1, -1): C.im = mul(C.im, SKIN["rose"], .42 * np.exp(-(((C.X - sx * (sp + .35)) / 1.5) ** 2 + ((C.Z + 2.75) / .75) ** 2)))
    for sx in (1, -1): paint_eye(C, p, sx * sp, sx)
    return Image.fromarray((np.clip(C.im, 0, 1) * 255).astype(np.uint8))
def load(f):
    J = json.load(open(f, encoding="utf-8")); out = {}
    for n, p in J.items():
        if n[0] == "_": continue
        b = json.loads(json.dumps(out[p["like"]])) if "like" in p else {}; [b.__setitem__(a, {**b[a], **v} if isinstance(v, dict) and isinstance(b.get(a), dict) else v) for a, v in p.items() if a != "like"]; out[n] = b
    return out
if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 3: sys.exit(__doc__)
    J = load(a[1])
    if a[0] == "iris": Image.fromarray((iris(J[a[2]], int(a[a.index("--size") + 1]) if "--size" in a else 1024) * 255).astype(np.uint8)).save(a[3])
    else:
        from concurrent.futures import ProcessPoolExecutor
        N = a[a.index("--only") + 1].split(",") if "--only" in a else list(J); one = len(N) == 1
        with ProcessPoolExecutor(4) as ex: I = list(ex.map(pair, [J[n] for n in N]))
        c = 1 if one else 2; w, h = max(i.width for i in I), max(i.height for i in I) + 34; S = Image.new("RGB", (w * c, h * -(-len(I) // c)), "white")
        for i, (n, q) in enumerate(zip(N, I)): S.paste(q, (i % c * w + (w - q.width) // 2, i // c * h + 34)); ImageDraw.Draw(S).text((i % c * w + 12, i // c * h + 10), f"{n}: {J[n].get('reads', '')}", fill=(40, 30, 40))
        S.save(a[2]); print("WROTE", a[2], S.size)
