#!/usr/bin/env python3
"""Paint the strand texture of anime hair from a colour preset. No Blender needed.

  python3 hair_paint.py sheet PRESETS.json OUT.png [--only a,b]     every preset as a row of finished cells, to judge the painting
  python3 hair_paint.py atlas PRESETS.json NAME OUTDIR [--size 2048]  hair.png (lit) and hair_shade.png (shadow)

One picture holds several cells. A lock of hair takes one cell: left-right = across the lock, top-bottom = root to tip.
Because every lock of a kind starts at the crown, the shine painted at one height becomes a ring round the head.
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def step(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def over(im, col, a): return im * (1 - a[..., None]) + (rgb(col) if isinstance(col, str) else col) * a[..., None]
def mul(im, col, a): return im * (1 - a[..., None] + a[..., None] * rgb(col))
def screen(im, col, a): return 1 - (1 - im) * (1 - a[..., None] * rgb(col))
# name: (x, y, width, height) as shares of the picture; origin top left. A lock always takes the whole width of its cell, so its painted edges fall on its real edges.
CELLS = {**{f"long{i}": (.125 * i, 0, .125, 1) for i in range(4)}, **{f"thin{i}": (.50 + .045 * i, 0, .045, 1) for i in range(2)}, "under0": (.59, 0, .05, 1),
         **{f"bang{i}": (.64 + .14 * i, 0, .14, .5) for i in range(2)}, **{f"bangthin{i}": (.92 + .04 * i, 0, .04, .5) for i in range(2)}, **{f"lock{i}": (.64 + .14 * i, .5, .14, .5) for i in range(2)}, **{f"lockthin{i}": (.92 + .04 * i, .5, .04, .5) for i in range(2)}}
WIDE = {"long": 4.6, "thin": 1.4, "under": 5.0, "bang": 3.0, "bangthin": 1.1, "lock": 4.2, "lockthin": 1.3}      # cm of hair shown across a cell
LEN = {"long": 82.0, "thin": 82.0, "under": 82.0, "bang": 23.5, "bangthin": 23.5, "lock": 36.0, "lockthin": 36.0}   # cm from the crown to the bottom of a cell
BASE = dict(root="1f1e27", mid="2e2d39", tip="403f51", dark="121118", light="5c5b70", edge="7f7f99", shine="666d92", core="a6adcb", shade="8b86a2", seed=3,
            strands=1.0, contrast=1.0, ring=1.0, ring_w=1.0, ring2=.35, rim=1.0)

def cell(p, kind, W, H, length, ring, seed):
    """One lock, flat. length: cm from the crown to the bottom of the cell. ring: cm of the shine band. Returns lit, shine mask."""
    CW = WIDE[kind]; f_ = CW / 4.6; R = np.random.default_rng(seed); V, U = np.mgrid[0:H, 0:W]; u = (U + .5) / W; v = (V + .5) / H; cm = v * length; pw = CW / W
    im = np.stack([PchipInterpolator([0, .14, .55, 1], [rgb(p[c])[i] for c in ("root", "mid", "mid", "tip")])(v) for i in range(3)], -1)
    def stroke(u0, w, a, b, drift=0.0, ph=0.0):
        """Tapering hair line; returns alpha over the whole cell. u0 and w in cm across, a..b in cm along."""
        q = np.clip((cm[:, 0] - a) / (b - a), 0, 1); c = u0 + drift * np.sin(ph + cm[:, 0] * .16); ww = w * np.sin(np.pi * np.clip(q, 0, 1)) ** .55 * ((cm[:, 0] > a) & (cm[:, 0] < b)); x = np.abs(U * pw - c[:, None]); return np.clip((ww[:, None] - x) / (pw * 1.1) + .5, 0, 1) * (ww[:, None] > 0)
    # broad tonal bundles first, then fine hairs: three sizes, like the locks themselves
    prof = gaussian_filter1d(R.standard_normal(W * 3), W * .075)[W:2 * W]; prof /= np.abs(prof).max() + 1e-6; b = prof[None].repeat(H, 0); k = p["contrast"]; im = over(im, p["dark"], .34 * k * step(-b, .05, .75)); im = over(im, p["light"], .22 * k * step(b, .15, .85))
    n = p["strands"]
    for i in range(max(4, int(15 * n * f_))): a = R.uniform(-4, length * .75); im = over(im, p["dark"], .50 * k * stroke(R.uniform(0, CW), R.uniform(.018, .055), a, a + R.uniform(.25, .75) * length, R.uniform(0, .07), R.uniform(0, 6)))
    for i in range(max(4, int(18 * n * f_))): a = R.uniform(-4, length * .8); im = over(im, p["light"], .46 * k * stroke(R.uniform(0, CW), R.uniform(.012, .035), a, a + R.uniform(.2, .6) * length, R.uniform(0, .07), R.uniform(0, 6)))
    e0, e1 = u * CW, (1 - u) * CW; e = np.minimum(e0, e1); wob = lambda s_: np.clip(.55 + .9 * gaussian_filter1d(R.standard_normal(H + 400), H / length * 1.6)[200:200 + H, None] * math.sqrt(H / length * 5.7) * .5, 0, 1); turn = min(.45, CW * .16)
    if kind != "under": im = over(im, p["dark"], .50 * k * (1 - step(e, 0, turn))); im = over(im, p["edge"], .62 * p["rim"] * np.exp(-((e0 - .30 * turn) / (.10 * turn + .012)) ** 2) * wob(0)); im = over(im, p["edge"], .34 * p["rim"] * np.exp(-((e1 - .38 * turn) / (.10 * turn + .010)) ** 2) * wob(1))   # sides turn away, with a thin light line that keeps dark locks apart
    # shine: a soft band, then separate streaks that end in points, uneven above and below
    x = (u - .5) * 2; g = p["ring_w"]; bend = lambda x0: ring + .50 * f_ * ((x0 / CW - .5) * 2) ** 2 - .10; d = cm - (ring + .50 * f_ * x ** 2 - .10); sh = .30 * np.exp(-(np.where(d < 0, d / 1.0, d / 1.7) / g) ** 2) * (1 - .5 * np.abs(x) ** 3); core = np.zeros((H, W))
    for c0 in R.uniform(.08 * CW, .92 * CW, max(2, round(7 * f_))):   # streaks come in groups, long and short side by side, each ending in a point
        for _ in range(R.integers(5, 10)): x0 = c0 + R.normal(0, .17 * min(1, f_ * 1.6)); m = bend(x0) + R.normal(0, .12); s = stroke(x0, R.uniform(.016, .050), m - g * R.uniform(.5, 1.5), m + g * R.uniform(.7, 2.8), .015, x0); sh = np.maximum(sh, s * R.uniform(.40, .85))
        x0 = c0 + R.normal(0, .08); m = bend(x0); core = np.maximum(core, stroke(x0, R.uniform(.012, .026), m - g * R.uniform(.3, .8), m + g * R.uniform(.4, 1.3), .015, x0))
    if kind in ("long", "thin"):   # a second, faint one where long hair bends over the shoulder blades
        for r2, st in ((length * .46, 1.0),):
            for x0 in R.uniform(.07 * CW, .93 * CW, max(4, int(16 * f_))): l = R.uniform(1.6, 5.5); m = r2 + R.uniform(-1.6, 1.6); sh = np.maximum(sh, p["ring2"] * st * stroke(x0, R.uniform(.02, .08), m - l, m + l, .03, x0))
    if kind == "under": sh *= .12; core *= 0; im = im * .62 + rgb(p["dark"]) * .38
    r = p["ring"]; lit = over(im, p["shine"], np.clip(.92 * sh * r, 0, 1)); lit = over(lit, p["core"], np.clip(.62 * core * r, 0, 1)); dk = im * rgb(p["shade"]); dk = over(dk, rgb(p["shine"]) * rgb(p["shade"]), np.clip(.55 * sh * r, 0, 1)); return np.clip(lit, 0, 1), np.clip(dk, 0, 1)

RING = 8.6
def kind(c): return c.rstrip("0123456789")
def atlas(p, size=2048, ring=RING):
    p = {**BASE, **p}; A = np.ones((size, size, 3)); B = A.copy()
    for i, (n, (x, y, w, h)) in enumerate(CELLS.items()):
        x0, x1, y0, y1 = round(x * size), round((x + w) * size), round(y * size), round((y + h) * size); A[y0:y1, x0:x1], B[y0:y1, x0:x1] = cell(p, kind(n), x1 - x0, y1 - y0, LEN[kind(n)], ring, p["seed"] * 97 + i)
    return A, B
def load(f): return {k: v for k, v in json.load(open(f)).items() if not k.startswith("_")}
def save(a, f): Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8)).save(f)
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; o = {sys.argv[i]: sys.argv[i + 1] for i in range(1, len(sys.argv) - 1) if sys.argv[i].startswith("--")}; a = [x for x in a if x not in o.values()]
    if a[:1] == ["atlas"]:
        os.makedirs(a[3], exist_ok=True); x, y = atlas(load(a[1])[a[2]].get("colour", {}), int(o.get("--size", 2048))); save(x, os.path.join(a[3], "hair.png")); save(y, os.path.join(a[3], "hair_shade.png")); print("PAINTED", a[3])
    elif a[:1] == ["sheet"]:
        P = load(a[1]); P = {k: P[k] for k in (o["--only"].split(",") if "--only" in o else P)}; f = ImageFont.load_default(26); S = Image.new("RGB", (1660, 470 * len(P)), "white"); d = ImageDraw.Draw(S)
        for j, (k, q) in enumerate(P.items()):
            x, y = atlas(q.get("colour", {}), 1024); d.text((10, 470 * j + 8), k, fill=(30, 25, 35), font=f)
            for i, t in enumerate((x, y)): S.paste(Image.fromarray((t * 255).astype(np.uint8)).resize((820, 420), Image.LANCZOS), (i * 830 + 5, 470 * j + 42))
        S.save(a[2]); print("SHEET", a[2])
    else: sys.exit(__doc__)
