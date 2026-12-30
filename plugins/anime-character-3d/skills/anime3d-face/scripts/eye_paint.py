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
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d

rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) if isinstance(h, str) else np.asarray(h, float)
def step(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def over(im, col, a): a = np.asarray(a)[..., None]; return im * (1 - a) + (rgb(col) if isinstance(col, (str, list, tuple)) else col) * a
def mul(im, col, a): a = np.asarray(a)[..., None]; return im * (1 - a + a * rgb(col))
def screen(im, col, a): a = np.asarray(a)[..., None]; return 1 - (1 - im) * (1 - a * rgb(col))
def ramp(v, stops): v0 = [s[0] for s in stops]; C = np.array([rgb(s[1]) for s in stops]); return np.stack([PchipInterpolator(v0, C[:, i])(np.clip(v, v0[0], v0[-1])) for i in range(3)], -1)

# ---------- outline of the eye ----------
class Eye:
    """Curves of one eye. shape:
    w width | up, low lid heights above / below the line between the corners | tilt outer corner height minus inner
    apex, top where the highest stretch starts (0 inner .. 1 outer) and how long it is | low_apex, low_top the same for the lower lid
    cut_in, cut_out, low_in, low_out: how the lid leaves each corner. 1.5 = straight run, sharp angle; 2 = soft angle; 3 = round balloon."""
    def __init__(s, p):
        s.p = p; q = dict(w=4.6, up=1.75, low=1.05, tilt=.30, apex=.36, top=.12, cut_in=2.0, cut_out=1.7, low_apex=.42, low_top=.26, low_in=1.6, low_out=2.1); q.update(p.get("shape", {})); s.q = q; s.w = q["w"]
    @staticmethod
    def _lid(u, a, top, ci, co):
        """0 at the corners, 1 on the stretch a .. a + top, finite slope at both corners."""
        u = np.clip(np.asarray(u, float), 0, 1); b = min(a + top, .95); h = lambda v, m: m * (v ** 3 - 2 * v ** 2 + v) + 3 * v ** 2 - 2 * v ** 3   # Hermite: 0 -> 1, start slope m, end slope 0
        return np.where(u < a, h(u / a, ci), np.where(u > b, h((1 - u) / (1 - b), co), 1 + .02 * np.sin(math.pi * np.clip((u - a) / max(top, 1e-6), 0, 1))))
    def base(s, u): return (np.asarray(u) - .45) * s.q["tilt"]
    def x(s, u): return (np.asarray(u) - .5) * s.w
    def u(s, x): return np.asarray(x) / s.w + .5
    def upper(s, u): q = s.q; return s.base(u) + q["up"] * s._lid(u, q["apex"], q["top"], q["cut_in"], q["cut_out"])
    def lower(s, u): q = s.q; return s.base(u) - q["low"] * s._lid(u, q["low_apex"], q["low_top"], q["low_in"], q["low_out"])
    def outline(s, n=60): k = np.linspace(0, 1, n); u = .45 * k + .55 * (1 - np.cos(k * math.pi)) / 2; return np.concatenate([np.stack([s.x(u), s.upper(u)], 1), np.stack([s.x(u), s.lower(u)], 1)[::-1][1:-1]])
    def normals(s, P, up=True): d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.stack([-d[:, 1], d[:, 0]], 1); return n if up else -n

    LASH = dict(thick=.50, inner=.10, tail=.62, tail_up=.10, lift=.05, wrap=.88, wrap_thick=.10)
    def lash(s): return {**s.LASH, **s.p.get("lash", {})}
    def band(s, n=80, m=16):
        """Upper lashes as one wedge: thin at the inner corner, heavy at the outer one, ending in a point. Returns lower edge, upper edge, lid parameter, freedom (0 on the lid .. 1 at the tip)."""
        L = s.lash(); u = np.linspace(0, 1, n); P = np.stack([s.x(u), s.upper(u)], 1); nr = s.normals(P); T = L["thick"]; t = PchipInterpolator([0, .07, .30, .58, .82, 1], [.012, L["inner"], .36 * T, .58 * T, .92 * T, T])(u); lo = P - nr * (L["lift"] * step(u, 0, .15) * (1 - step(u, .9, 1)))[:, None]; hi = P + nr * t[:, None]
        k = np.linspace(0, 1, m + 1)[1:, None]; tip = s.tip(); bz = lambda a, c, b: (1 - k) ** 2 * a + 2 * k * (1 - k) * c + k * k * b; d = hi[-1] - hi[-4]; d /= np.linalg.norm(d); g = np.linalg.norm(tip - hi[-1])
        lo = np.concatenate([lo, bz(lo[-1], lo[-1] * .5 + tip * .5 + (0, -.03), tip)]); hi = np.concatenate([hi, bz(hi[-1], hi[-1] + d * .45 * g, tip)]); return lo, hi, np.concatenate([u, np.ones(m)]), np.concatenate([np.zeros(n), k[:, 0]])
    def tip(s): L = s.lash(); return np.array([s.x(1.0) + L["tail"], s.upper(1.0) + L["tail_up"]])
    def wrap(s, n=22):
        """The wedge folds round the outer corner and thins out along the lower lid. Returns lid edge, outer edge, lower lid parameter, freedom."""
        L = s.lash(); u = np.linspace(1, L["wrap"], n); A = np.stack([s.x(u), s.lower(u)], 1); k = np.linspace(0, 1, n)[:, None]; tip = s.tip(); end = A[-1]; c = np.array([s.x(.5 + .5 * L["wrap"]) + .30 * L["tail"], s.lower(.5 + .5 * L["wrap"]) - L["wrap_thick"]]); B = (1 - k) ** 2 * tip + 2 * k * (1 - k) * c + k * k * end; return A, B, u, (1 - k[:, 0]) ** 2
    def spikes(s):
        """Lash points that grow out of the wedge: closed outlines. lash.spikes = [[u, length, width, rise, curl], ...]; rise 0 = along the lid, 1 = straight away from it; curl in radians, upward. u < .3 grows toward the nose."""
        out = []; lo, hi, *_ = s.band(); n = 80
        for u, ln, wd, rise, *c in s.p.get("lash", {}).get("spikes", []):
            i = int(np.clip(u, 0, 1) * (n - 1)); d = hi[min(i + 2, n - 1)] - hi[max(i - 2, 0)]; a0 = math.atan2(d[1], d[0]); sg = 1 if u > .3 else -1; b = hi[i] * (.70 if sg > 0 else .45) + lo[i] * (.30 if sg > 0 else .55); k = np.linspace(0, 1, 18); cu = c[0] if c else .75; a = (a0 if sg > 0 else a0 + math.pi) + sg * rise * (math.pi / 2) + sg * cu * k
            ax = np.stack([np.cos(a), np.sin(a)], 1); c_ = b + np.concatenate([[[0, 0]], np.cumsum(ax[1:] * ln / 17, 0)]); nn = np.stack([-ax[:, 1], ax[:, 0]], 1); wv = (wd * np.sin(math.pi * k ** .45) ** .9)[:, None]; out.append(np.concatenate([c_ + nn * wv, (c_ - nn * wv)[::-1]]))
        return out
    def lower_marks(s):
        """Lower lid: optional faint line and small loose lashes that sit on the skin, not on the edge. low_line = [from, to, width, strength]; low_spikes = [[u, length, lean, width], ...]"""
        L = dict(low_line=[.42, .72, .018, .45], low_spikes=[]); L.update(s.p.get("lash", {})); out = []
        if L["low_line"]: a, b, w, st = L["low_line"]; u = np.linspace(a, b, 24); out.append((np.stack([s.x(u), s.lower(u) - .05], 1), w * np.sin(math.pi * np.linspace(.03, .97, 24)) ** .8, st))
        for v, ln, lean, *w in L["low_spikes"]:
            b = np.array([s.x(v), s.lower(v) - .055]); q = np.linspace(0, 1, 10); w = w[0] if w else .035; out.append((np.stack([b[0] + ln * lean * q + .10 * ln * np.sin(q * 2), b[1] - ln * q * (1 - .25 * q)], 1), w * (1 - q) ** .8 * step(q, -.12, .10) + .0005, .85))
        return out
    def fold_gap(s, u): f = {**dict(gap=.42), **s.p.get("fold", {})}; return f["gap"] * (.62 + .38 * np.sin(math.pi * np.clip(np.asarray(u) * .95 + .08, 0, 1)))
    def fold_curve(s, u, h=1.0):
        T = s.lash()["thick"]; v = np.clip(np.asarray(u, float), 0, 1); top = s.upper(v) + PchipInterpolator([0, .30, .58, .82, 1], [.06, .36 * T, .58 * T, .9 * T, T])(v); return (gaussian_filter1d(top, 4, mode="nearest") if top.ndim and len(top) > 9 else top) + s.fold_gap(v) * h
    def folds(s):
        """Eyelid lines as (path, widths, strength): short, fine, tapering at both ends. fold.lines = [[from, to, height in gaps, lean, width, strength], ...]"""
        f = dict(gap=.42, lines=[[.22, .82, 1.0, 0, .028, .85], [.08, .48, 1.45, .02, .020, .50]]); f.update(s.p.get("fold", {})); out = []
        for a, b, h, lean, w, st in f["lines"]:
            u = np.linspace(a, b, 40); k = np.linspace(0, 1, 40); z = s.fold_curve(u, h) - lean * k; out.append((np.stack([s.x(u), z], 1), w * np.sin(math.pi * np.clip(k, .01, .99)) ** .75, st))
        return out
    def brow(s, n=40):
        """Brow outline (upper edge, lower edge). brow: height, tilt, arch, thick, length, peak, shift."""
        b = dict(height=3.2, tilt=.10, arch=.26, thick=.22, length=4.4, peak=.60, shift=.15); b.update(s.p.get("brow", {})); k = np.linspace(0, 1, n); x = -b["length"] / 2 + b["length"] * k + b["shift"]; z = b["height"] + b["tilt"] * (k - .4) + b["arch"] * s._lid(k, b["peak"], .02, 1.7, 1.6); t = b["thick"] / 2 * PchipInterpolator([0, .05, .28, .7, 1], [.30, .75, 1, .60, .03])(k); return np.stack([x, z + t], 1), np.stack([x, z - t], 1)

# ---------- canvas in cm ----------
class Canvas:
    def __init__(s, x0, x1, z0, z1, ppc=150, bg="fff0e6"): s.x0, s.z1, s.k = x0, z1, ppc; s.W, s.H = int((x1 - x0) * ppc), int((z1 - z0) * ppc); s.im = np.ones((s.H, s.W, 3)) * rgb(bg); g = np.mgrid[0:s.H, 0:s.W]; s.X = x0 + (g[1] + .5) / ppc; s.Z = z1 - (g[0] + .5) / ppc
    def mask(s, pts, blur=0, ss=3):
        """Filled outline, antialiased. blur in cm."""
        m = Image.new("L", (s.W * ss, s.H * ss)); ImageDraw.Draw(m).polygon([((x - s.x0) * s.k * ss, (s.z1 - z) * s.k * ss) for x, z in np.asarray(pts)], fill=255); m = np.asarray(m.resize((s.W, s.H), Image.BOX), float) / 255; return gaussian_filter(m, blur * s.k) if blur else m
    def stroke(s, path, width, blur=0): return s.mask(ribbon(path, width), blur)
    def quads(s, lo, hi, U, tex, rows=5):
        """Lay a picture along a strip: lower edge = bottom of the picture, U = 0..1 along it. Returns colours and mask."""
        lo, hi, U = np.asarray(lo), np.asarray(hi), np.asarray(U, float); m = s.mask(np.concatenate([lo, hi[::-1]])); iy, ix = np.nonzero(m); v = np.linspace(0, 1, rows); P = np.concatenate([lo + (hi - lo) * q + 1e-7 * i for i, q in enumerate(v)]); W = np.stack([np.tile(U, rows), np.repeat(v, len(U))], 1); q = np.stack([s.X[iy, ix], s.Z[iy, ix]], 1)
        uv = LinearNDInterpolator(P, W)(q); bad = np.isnan(uv[:, 0]); uv[bad] = W[cKDTree(P).query(q[bad])[1]] if bad.any() else 0; h, w = tex.shape[:2]; c = np.zeros(s.im.shape); y, x = np.clip((1 - uv[:, 1]) * h - .5, 0, h - 1.001), np.clip(uv[:, 0] * w - .5, 0, w - 1.001); y0, x0 = y.astype(int), x.astype(int); fy, fx = (y - y0)[:, None], (x - x0)[:, None]
        c[iy, ix] = (tex[y0, x0] * (1 - fx) + tex[y0, x0 + 1] * fx) * (1 - fy) + (tex[y0 + 1, x0] * (1 - fx) + tex[y0 + 1, x0 + 1] * fx) * fy; return c, m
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
    d = {"round": np.hypot(dx, dy / 1.12), "oval": np.hypot(dx / .78, dy / 1.35), "slit": np.hypot(dx / (.34 * np.sqrt(np.clip(1 - (dy / 1.75) ** 2, .02, 1)) + .02), 0 * dy) * (np.abs(dy) < 1.75) + 9 * (np.abs(dy) >= 1.75), "ring": np.hypot(dx, dy / 1.1), "drop": np.hypot(dx / (.86 * np.clip(1.12 - .62 * np.clip(dy, -1, 1.7), .10, 1.25)), (dy - .15) / 1.32), "star": np.hypot(dx, dy) * (1 + .34 * np.cos(4 * np.arctan2(dy, dx) + math.pi)) * 1.0}[c["pupil_shape"]]
    im = screen(im, c["low"], .55 * np.exp(-((d - 1.30) / .20) ** 2) * (.25 + .75 * step(-Y, -.3, .4))); im = over(im, c["pupil"], (1 - step(d, .88, 1.10)) * .97); im = screen(im, c["mid"], .55 * (1 - step(np.hypot(dx / .75, (dy + .52) / .42), .2, 1.0)) * (d < 1))
    if c.get("pupil_line"): im = over(im, c["pupil_line"], .85 * np.exp(-((d - 1.02) / .085) ** 2) * step(-dy, -1.9, .4)); im = screen(im, c["glow"], .35 * np.exp(-((dx / .5) ** 2 + ((dy + .62) / .30) ** 2)))     # light pupil with a drawn edge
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
SKIN = dict(base="fff1e6", warm="f8d5c6", rose="f5aaa0", deep="dca48f", line="7d5248")
def paint_skin(C, eye, side_x, k=SKIN, fold=True):
    """Shaded lid plane, soft socket, fine fold lines, pale lower rim. side_x: canvas x of the eye centre and sign, e.g. (4.2, 1). skin tuning: preset['lid'] = shade, edge (blur of the fold side, small = crisp), corner (colour at the outer corner), under (below the eye), socket (warmth around the eye), light (glint on the lid, for make-up looks)."""
    cx, sg = side_x; T = lambda P: np.asarray(P) * (sg, 1) + (cx, 0); U = (C.X - cx) * sg; w = eye.w; m = C.mask(T(eye.outline())) > .5; D = distance_transform_edt(~m) / C.k; h = C.Z - eye.base(np.clip(eye.u(U), 0, 1)); up = step(h, -.2, 1.0); E = lambda s_: np.exp(-(D / s_) ** 2); q = {**dict(shade=.10, edge=.16, corner=.10, under=.20, socket=.28, light=0.0), **eye.p.get("lid", {})}
    C.im = mul(C.im, k["warm"], q["socket"] * (.26 * E(1.25) + .20 * E(.6)) * up)                                                                            # socket: wide and soft
    u = np.linspace(0, 1, 60); win = step(u, 0, .28) * (1 - step(u, .72, 1.0)); z0 = eye.upper(u) + .08; top = np.stack([eye.x(u), z0 + (eye.fold_curve(u) - z0) * win], 1); lid = np.concatenate([np.stack([eye.x(u), eye.upper(u)], 1), top[::-1]])
    lm = C.mask(T(lid), q["edge"]); C.im = mul(C.im, k["warm"], q["shade"] * lm); C.im = mul(C.im, k["rose"], .03 * lm * E(.62)); C.im = screen(C.im, "fff0e4", q["light"] * lm * np.exp(-((U + .05 * w) / (.16 * w)) ** 2) * np.exp(-((D - .62) / .14) ** 2))   # the lid is a plane: a breath darker than the skin, never lighter or more orange, or it looks lit from inside
    C.im = over(C.im, rgb(k["base"]) * (1 - .10 * (1 - rgb(k["warm"]))), .85 * lm * (1 - step(D, .10, .24)) * step(eye.u(U), -.02, .08))   # hidden under the lashes; it becomes the lid when the eye closes, so keep it light
    ti = eye.tip(); C.im = mul(C.im, k["rose"], q["corner"] * np.exp(-(((U - ti[0] + .55) / 1.0) ** 2 + ((C.Z - ti[1] - .28) / .50) ** 2))); C.im = mul(C.im, k["warm"], .20 * q["socket"] * np.exp(-(((U + w * .52) / .80) ** 2 + ((C.Z - eye.base(0) - .75) / .95) ** 2)))   # outer eyeshadow, inner corner
    lo = 1 - up; C.im = mul(C.im, k["rose"], q["under"] * E(.34) * lo * step(U, -.30 * w, .15 * w)); C.im = mul(C.im, k["warm"], .30 * np.exp(-((D - .46) / .10) ** 2) * lo * np.exp(-((U - .02 * w) / (.30 * w)) ** 2))   # flush under the eye, hint of the lower lid
    v = np.linspace(.10, .94, 50); C.im = over(C.im, "fff7f1", .70 * C.stroke(T(np.stack([eye.x(v), eye.lower(v) - .035], 1)), .022 * np.sin(math.pi * np.linspace(.05, .95, 50)) ** .5, .006))   # wet rim instead of a dark outline
    if fold:
        for P, wd, st in eye.folds(): C.im = mul(C.im, k["warm"], .45 * st * C.stroke(T(P) + (0, .03), wd * 2.4, .05)); C.im = mul(C.im, k["deep"], .95 * st * C.stroke(T(P), wd * .62 + .004, .007)); C.im = mul(C.im, k["line"], .75 * st * C.stroke(T(P), wd * .34, .004))
def paint_lower(C, eye, cx, sg, col):
    for P, w, st in eye.lower_marks(): C.im = over(C.im, col, st * C.stroke(np.asarray(P) * (sg, 1) + (cx, 0), w, .003))
def white(C, eye, g, cx=0, sg=1, tint="cdb9c6"):
    """Colours of the eye white on a canvas: never plain white, a clear lid shadow with a drawn edge."""
    U = (C.X - cx) * sg; u = np.clip(eye.u(U), 0, 1); W = np.ones_like(C.im) * rgb("fcf8f7"); d = eye.upper(u) - C.Z; W = mul(W, tint, .62 * (1 - step(d, .36, .46)) + .30 * (1 - step(d, .30, .95))); W = mul(W, "ecc4bd", .50 * step(np.abs(U) / (eye.w / 2), .66, 1.0)); r = np.hypot((U - g["x"]) / g["rx"], (C.Z - g["y"]) / g["ry"]); return mul(W, "b99aa6", .40 * np.exp(-(np.clip(r - 1, 0, None) / .07) ** 2))
LASH = dict(dark="2a1a1f", warm="7a3f3a", sheen="7d5a5c", plane="5a3336")
def lash_picture(p, W=512, H=256):
    """Lashes along the lid (left inner, right tip; bottom = lid edge): strands, a lighter plane in the outer wedge, warm thin ends."""
    lc = {**LASH, **p.get("lash_colour", {})}; rg = np.random.default_rng(5); U, T = np.meshgrid((np.arange(W) + .5) / W, 1 - (np.arange(H) + .5) / H); c = ramp(U, [(0, lc["warm"]), (.16, lc["dark"]), (.86, lc["dark"]), (1, lc["warm"])]); mix = lambda c, k, a: c + (rgb(lc[k]) - c) * a[..., None]
    c = mix(c, "plane", .75 * step(U, .50, .72) * (1 - step(U, .90, 1.0)) * step(T, .34, .42) * (1 - step(T, .74, .84))); s = gaussian_filter1d(rg.normal(size=2400), 3.2); s /= np.abs(s).max(); x = U * 60 - T * (5 + 9 * U); st = np.interp(x + 20, np.arange(2400) / 16, s); c = mix(c, "sheen", .50 * step(st, .22, .50) * step(T, .12, .45)); c = c * (1 - .45 * step(-st, .25, .55) * step(T, .05, .3))[..., None]
    c = mix(c, "sheen", .40 * np.exp(-(((U - .36) / .13) ** 2 + ((T - .55) / .15) ** 2))); return np.clip(mix(c, "warm", .55 * (1 - step(T, 0, .13)) * (1 - step(U, .75, .9))), 0, 1)
def paint_eye(C, p, cx, sg, brow=True):
    e = Eye(p); T = lambda P: np.asarray(P) * (sg, 1) + (cx, 0); lc = {**LASH, **p.get("lash_colour", {})}; paint_skin(C, e, (cx, sg)); g = {**GAZE, **p.get("gaze", {})}; m = C.mask(T(e.outline())); C.im = C.im * (1 - m[..., None]) + white(C, e, g, cx, sg) * m[..., None]; X, Y = (C.X - cx - sg * g["x"]) / g["rx"], (C.Z - g["y"]) / g["ry"]; r = np.hypot(X, Y)
    I = iris(p, 900); n = I.shape[0]; ix = np.clip(((X + 1.06) / 2.12 * n), 0, n - 1).astype(int); iy = np.clip(((1.06 - Y) / 2.12 * n), 0, n - 1).astype(int); aa = 1 / (C.k * g["rx"]); a = (1 - step(r, 1 - aa, 1 + aa)) * m; C.im = C.im * (1 - a[..., None]) + I[iy, ix] * a[..., None]
    for h in highlights(p): q = h * (g["rx"], g["ry"]) + (cx + sg * g["x"], g["y"]); C.im = screen(C.im, p.get("iris", {}).get("glow", "ffe2a0"), .35 * C.mask(q, .10) * m); C.im = over(C.im, "ffffff", C.mask(q, .006) * m)
    tex = lash_picture(p); paint_lower(C, e, cx, sg, lc["warm"]); A, B, u, f = e.wrap(); c, w = C.quads(T(A), T(B), np.linspace(.93, .985, len(A)), tex); C.im = C.im * (1 - w[..., None]) + c * w[..., None]
    for q, sp in zip(e.spikes(), p.get("lash", {}).get("spikes", [])): k = len(q) // 2; c, w = C.quads(T(q[k:][::-1]), T(q[:k]), np.linspace(.12, .5, k) if sp[0] < .3 else np.linspace(.60, .97, k), tex); C.im = C.im * (1 - w[..., None]) + c * w[..., None]
    lo, hi, u, f = e.band(); C.im = mul(C.im, lc["warm"], .50 * C.mask(T(np.concatenate([lo[:80], hi[:80][::-1]])) - (0, .08), .05) * m); c, w = C.quads(T(lo), T(hi), np.clip(u * .90 + f * .10, 0, 1), tex); C.im = C.im * (1 - w[..., None]) + c * w[..., None]
    if brow: a, b = e.brow(); q = T(np.concatenate([a, b[::-1]])); kx = np.clip(((C.X - cx) * sg + 2.2) / 4.4, 0, 1); C.im = over(C.im, p.get("brow_colour", "6b4a45"), C.mask(q, .012) * (.35 + .65 * step(kx, .0, .22)))
GAZE = dict(rx=1.45, ry=1.62, x=-.05, y=.28)
def pair(p, ppc=110, gap=None):
    sp = p.get("spacing", 8.7) / 2; C = Canvas(-sp - 3.6, sp + 3.6, -2.7, 5.0, ppc, SKIN["base"])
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
