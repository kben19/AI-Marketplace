#!/usr/bin/env python3
"""Folds and painted cloth, in centimetres on the flat pattern piece. No Blender needed.

  python3 cloth_paint.py demo OUT.png          sample tiles: hanging folds, pull folds, pleats, leaf motif

Fold fields (X across, Y down, both cm; they return a height in cm). The mesh samples the same field, so painting and shape always agree:
  hang(X, Y, W, n, depth, ...)      folds that fall from a held edge, uneven in width, deeper to the hem
  pull(X, Y, path, width, depth)    one tension fold along a path: steep on one side, soft on the other, tapering at both ends
  pleats(X, Y, edges, depth)        knife pleats with sharp edges
  gather(X, Y, y0, reach, W, n, depth)   short puckers that leave a gathered line
Tile = one painted pattern piece: .folds() .ao() .line() .band() .grade() .branch(); .pictures(tint) returns lit and shadow colour.
"""
import math, sys
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, zoom
A = np.array

rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) if isinstance(h, str) else np.asarray(h, float)
def step(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def over(im, col, a): a = np.asarray(a)[..., None]; return im * (1 - a) + rgb(col) * a
def mul(im, col, a): a = np.asarray(a)[..., None]; return im * (1 - a + a * rgb(col))
def screen(im, col, a): a = np.asarray(a)[..., None]; return 1 - (1 - im) * (1 - a * rgb(col))

# ---------------------------------------------------------------- folds
def curve(path, n):
    P = np.asarray(path, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.linspace(0, t[-1], n)
    return np.stack([PchipInterpolator(t, P[:, i])(q) if len(P) > 2 else np.interp(q, t, P[:, i]) for i in range(P.shape[1])], 1)
def near(X, Y, C):
    """Signed distance to a polyline C and the position 0..1 along it. Left of the direction of travel is negative."""
    best = np.full(X.shape, 1e9); side = np.ones(X.shape); at = np.zeros(X.shape); m = len(C) - 1
    for i in range(m):
        a, d = C[i], C[i + 1] - C[i]; L = d @ d + 1e-12; t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / L, 0, 1); dx, dy = X - a[0] - t * d[0], Y - a[1] - t * d[1]; q = dx * dx + dy * dy; w = q < best
        best = np.where(w, q, best); side = np.where(w, np.sign(d[0] * dy - d[1] * dx), side); at = np.where(w, (i + t) / m, at)
    return np.sqrt(best) * side, at
def pull(X, Y, path, width, depth, steep=.42, taper=(.35, .45), n=18):
    """Tension fold. width: cm, number or [start .. end]. steep: width of the sharp flank as a share of the soft one (negative swaps the sides)."""
    C = curve(path, n); w = np.atleast_1d(np.asarray(width, float)); m = 3 * w.max(); H = np.zeros(X.shape); b = (X > C[:, 0].min() - m) & (X < C[:, 0].max() + m) & (Y > C[:, 1].min() - m) & (Y < C[:, 1].max() + m)
    if not b.any(): return H
    d, t = near(X[b], Y[b], C); w = np.interp(t, np.linspace(0, 1, len(w)), w) if len(w) > 1 else w[0]; d = d * (1 if steep > 0 else -1); wi = np.where(d > 0, w, w * abs(steep)); H[b] = depth * np.exp(-(d / wi) ** 2) * step(t, 0, max(taper[0], 1e-3)) * (1 - step(t, 1 - max(taper[1], 1e-3), 1)); return H
def hang(X, Y, W, n, depth, start=0.0, full=25.0, seed=1, uneven=.38, sharp=.75, closed=False, sway=0.0, keep=.12):
    """Hanging folds: n ridges over the width W. start, full: where folds begin and reach their depth. sharp below 1 = narrow valleys, above 1 = narrow ridges."""
    R = np.random.default_rng(seed); w = 1 + uneven * R.uniform(-1, 1, n); b = np.r_[0, np.cumsum(w)] / w.sum() * W; x = X + sway * np.sin(Y * .07 + seed); x = x % W if closed else np.clip(x, 0, W - 1e-6)
    i = np.clip(np.searchsorted(b, x, "right") - 1, 0, n - 1); t = (x - b[i]) / (b[i + 1] - b[i]); amp = (.55 + .45 * R.uniform(0, 1, n)) * (w / w.mean()); s0 = start + (full - start) * .5 * R.uniform(-.2, 1, n)
    g = keep + (1 - keep) * step(Y, s0[i], s0[i] + (full - start)); return depth * amp[i] * g * (np.sin(math.pi * np.clip(t, 0, 1)) ** sharp - .55)
def pleats(X, Y, edges, depth, start=0.0, full=1.0, flip=False):
    """Knife pleats: every panel rises to its folded edge and drops there. flip: list of bools per panel or one bool."""
    e = np.asarray(edges, float); i = np.clip(np.searchsorted(e, X, "right") - 1, 0, len(e) - 2); t = np.clip((X - e[i]) / (e[i + 1] - e[i]), 0, 1); f = np.broadcast_to(np.asarray(flip), len(e) - 1)[i]
    return depth * np.where(f, 1 - t, t) * step(Y, start, full)
def gather(X, Y, y0, reach, W, n, depth, seed=3, closed=False):
    R = np.random.default_rng(seed); H = np.zeros(X.shape); d = (Y - y0) / reach
    for s in range(2): H += hang(X, np.full(X.shape, 99.), W, max(3, int(n / (1 + .8 * s))), depth * (.65 - .25 * s), 0, 1, seed + 7 * s, .5, .9, closed) * np.exp(-np.clip(d, 0, None) ** 2 * (1.2 + 2 * s)) * (d > -.4)
    return H

# ---------------------------------------------------------------- painting
LIGHT = np.array([-.62, -.50])          # towards the light on the flat piece: from the upper left
class Tile:
    def __init__(s, w, h, ppc, base, height=None, fine=8):
        """w, h: cm. ppc: pixels per cm. base: hex or [(share from the top, hex), ...]. height(X, Y): the fold field."""
        s.w, s.h, s.ppc = w, h, ppc; s.nx, s.ny = max(4, round(w * ppc)), max(4, round(h * ppc)); x, y = (np.arange(s.nx) + .5) / s.nx * w, (np.arange(s.ny) + .5) / s.ny * h; s.X, s.Y = np.meshgrid(x, y); st = [(0, base), (1, base)] if isinstance(base, str) else base
        v = [q[0] for q in st]; C = np.array([rgb(q[1]) for q in st]); s.im = np.stack([PchipInterpolator(v, C[:, i])(np.clip(s.Y / h, v[0], v[-1])) for i in range(3)], -1); s.D = np.zeros(s.X.shape); s.shadow = np.zeros(s.X.shape)
        if height is not None:   # folds are smooth: sample them coarser and enlarge
            q = min(1, fine / ppc); mx, my = max(4, round(s.nx * q)), max(4, round(s.ny * q)); gx, gy = np.meshgrid((np.arange(mx) + .5) / mx * w, (np.arange(my) + .5) / my * h); D = height(gx, gy); s.D = s.grow(D) if (mx, my) != (s.nx, s.ny) else D
    def grow(s, G):
        """Enlarge a coarse map to the size of the tile."""
        Z = zoom(np.asarray(G, float), (s.ny / G.shape[0], s.nx / G.shape[1]), order=1, mode="nearest", grid_mode=True); return Z[:s.ny, :s.nx]
    def blur(s, a, cm): return gaussian_filter(a, cm * s.ppc, mode="nearest")
    def folds(s, dark="8f94c6", light="ffffff", ink="5b5f96", k=1.0, crisp=.55, line=.5, glow=.35):
        """Paint the fold field: shadow side with one soft and one hard edge, dark valleys, light ridges, fine lines in the deepest creases."""
        D = s.blur(s.D, .10); gy, gx = np.gradient(D, s.h / s.ny, s.w / s.nx); l = gx * LIGHT[0] + gy * LIGHT[1]                      # > 0: turned away from the light
        sh = (1 - crisp) * step(l, .02, .48) + crisp * step(l, .15, .22); cav = s.blur(s.D, 1.1) - D; r = max(1e-6, np.percentile(np.abs(cav), 97)); vy = step(cav / r, .10, 1.1)
        s.shadow = np.maximum(s.shadow, np.clip(sh + .5 * vy, 0, 1)); s.im = mul(s.im, dark, np.clip(k * (.72 * sh + .40 * vy), 0, 1)); s.im = screen(s.im, light, np.clip(k * glow * step(-cav / r, .25, 1.4) * (1 - sh), 0, 1))
        if line: lap = s.blur(s.D, .28) - s.blur(s.D, .09); q = max(1e-6, np.percentile(np.abs(lap), 99.3)); s.im = mul(s.im, ink, np.clip(line * step(lap / q, .55, 1.25), 0, 1))
        return s
    def ao(s, G, col="7f82b8", k=.75, lo=.18, hi=.92):
        """G: openness 0..1 per mesh point (rows down, columns across), from the finished scene."""
        a = s.blur(s.grow(G), .5); d = 1 - step(a, lo, hi); s.shadow = np.maximum(s.shadow, d); s.im = mul(s.im, col, k * d); return s
    def grade(s, col, a, y0, y1, x0=None, x1=None): m = a * step(s.Y, y0, y1) if y1 > y0 else a * (1 - step(s.Y, y1, y0)); s.im = mul(s.im, col, m if x0 is None else m * step(s.X, x0, x1)); return s
    def line(s, path, w, col, a=1.0, soft=None, taper=(.0, .0), n=24, mode="over"):
        """Drawn line; w in cm, number or list along the path."""
        C = curve(path, n); wv = np.atleast_1d(np.asarray(w, float)); m = wv.max() + .3; b = (s.X > C[:, 0].min() - m) & (s.X < C[:, 0].max() + m) & (s.Y > C[:, 1].min() - m) & (s.Y < C[:, 1].max() + m)
        if b.any():
            d, t = near(s.X[b], s.Y[b], C); ww = np.interp(t, np.linspace(0, 1, len(wv)), wv) / 2; ww = ww * (step(t, 0, taper[0]) if taper[0] else 1) * (1 - step(t, 1 - taper[1], 1) if taper[1] else 1); e = soft or 1 / s.ppc; q = np.clip((ww - np.abs(d)) / e + .5, 0, 1) * (ww > 0) * a; s.im[b] = (over if mode == "over" else mul)(s.im[b], col, q)
        return s
    def band(s, side, w, col, a=1.0, edge="1d2250", edge_a=.35):
        """Trim along one edge: top, bottom, left or right."""
        d = dict(top=s.Y, bottom=s.h - s.Y, left=s.X, right=s.w - s.X)[side]; s.im = over(s.im, col, a * np.clip((w - d) * s.ppc + .5, 0, 1)); s.im = mul(s.im, edge, edge_a * np.exp(-((d - w) / .07) ** 2)); return s
    def hem(s, sides="lrtb", at=.9, col="6d72a8", a=.30, light="ffffff"):
        """Stitched hem: a fine line, with a thin light edge outside it. Makes cloth read as cloth."""
        E = dict(t=s.Y, b=s.h - s.Y, l=s.X, r=s.w - s.X)
        for c in sides: s.im = mul(s.im, col, a * np.exp(-((E[c] - at) / .045) ** 2)); s.im = screen(s.im, light, .5 * a * np.exp(-((E[c] - at * .45) / (.25 * at)) ** 2))
        return s
    def leaf(s, p, ang, L, col="9ea1cb", dark="6d70a4", a=.85, wide=.17, seed=0, line=.7):
        """One painted leaf: two halves of different value, a midrib, dry-brush streaks and a drawn edge (line)."""
        b = (np.abs(s.X - p[0]) < L * 1.05) & (np.abs(s.Y - p[1]) < L * 1.05)
        if not b.any(): return s
        c, q = math.cos(ang), math.sin(ang); x, y = s.X[b] - p[0], s.Y[b] - p[1]; u, v = (x * c + y * q) / L, (-x * q + y * c) / L; v = v - .10 * np.sin(math.pi * np.clip(u, 0, 1)); hw = wide * np.sin(math.pi * np.clip(u, 0, 1) ** .78) ** .95 * ((u > 0) & (u < 1)); m = np.clip((hw - np.abs(v)) * L * s.ppc + .5, 0, 1) * (hw > 0)
        br = .82 + .18 * np.sin(v * 95 + 9 * np.sin(u * 5 + seed) + seed); al = a * m * br * (.55 + .45 * step(u, -.1, .55)); s.im[b] = over(over(s.im[b], dark, al * (v > 0)), col, al * (v <= 0)); s.im[b] = over(s.im[b], "c9cbe4", line * a * np.clip(1.2 - np.abs(np.abs(v) - hw) * L * s.ppc / max(1, .035 * s.ppc), 0, 1) * (hw > 0) * (.6 + .4 * np.sin(u * 7 + seed))); s.im[b] = over(s.im[b], "d6d8ef", .55 * a * m * np.exp(-(v * L / .05) ** 2) * (u < .92)); return s
    def branch(s, path, leaves=9, size=5.0, col="9ea1cb", dark="6d70a4", stem="8a8dbb", a=.85, seed=1, lead=True, spread=.75, w=.16, twigs=0):
        """A stem with leaves on both sides, smaller toward the tip. twigs: side stems with their own small leaves; they keep a spray from looking like a fern."""
        R = np.random.default_rng(seed); C = curve(path, 60); s.line(path, [w, w * .35], stem, a * .9, n=40); T = np.gradient(C, axis=0)
        for i in range(leaves):
            t = .14 + .80 * (i + .5 * R.uniform(-.4, .4)) / max(1, leaves - 1) * .95; j = int(np.clip(t, 0, 1) * 59); g = math.atan2(T[j, 1], T[j, 0]); sd = 1 if i % 2 else -1; s.leaf(C[j], g + sd * spread * R.uniform(.75, 1.2), size * (1.08 - .5 * t) * R.uniform(.82, 1.12), col, dark, a * R.uniform(.8, 1), seed=i + seed * 7)
        for i in range(twigs):
            j = int((.22 + .60 * (i + R.uniform(-.2, .2)) / max(1, twigs)) * 59); g = math.atan2(T[j, 1], T[j, 0]) + (1 if i % 2 else -1) * R.uniform(.55, .95); l = size * R.uniform(1.3, 1.9); bend = R.uniform(-.35, .35); p = C[j]; q = [p, p + A((math.cos(g), math.sin(g))) * l * .5, p + A((math.cos(g + bend), math.sin(g + bend))) * l]; s.branch(q, 3, size * .58, col, dark, stem, a * .9, seed * 11 + i, True, spread, w * .6)
        if lead: s.leaf(C[-2], math.atan2(T[-1, 1], T[-1, 0]), size * .62, col, dark, a, seed=seed)
        return s
    def noise(s, a=.012, seed=5): s.im = s.im * (1 + a * gaussian_filter(np.random.default_rng(seed).standard_normal(s.X.shape), (.10 * s.ppc, .02 * s.ppc))[..., None] * s.ppc * .2); return s
    def pictures(s, tint="b9bbe0", ease=.35):
        """(lit, shadow). The shadow picture is tinted, with painted folds softened so that dark on dark does not turn to mud."""
        L = np.clip(s.im, 0, 1); S = L * rgb(tint); S = S * (1 + ease * .5 * s.shadow[..., None] * (1 - rgb(tint))); return L, np.clip(S, 0, 1)

if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"] or len(sys.argv) < 3: sys.exit(__doc__)
    a = Tile(40, 40, 14, "f7f6fc", lambda X, Y: hang(X, Y, 40, 7, 1.5, 0, 26, 4)).folds().hem("b"); b = Tile(40, 40, 14, "f7f6fc", lambda X, Y: pull(X, Y, [(2, 4), (16, 14), (34, 20)], [1.4, 2.6], 1.1) + pull(X, Y, [(1, 9), (12, 22), (24, 33)], [1.2, 2.8], 1.2) + pull(X, Y, [(6, 2), (22, 7), (38, 9)], 1.4, .7)).folds().hem("b")
    E = np.linspace(0, 40, 9); c = Tile(40, 40, 14, [(0, "2f3270"), (.5, "30335f"), (1, "26283f")], lambda X, Y: pleats(X, Y, E, .8, 0, 6)).folds("1b1d45", "7a80c8", "14163a", glow=.2); d = Tile(40, 40, 14, "2c2e60", lambda X, Y: hang(X, Y, 40, 5, .8, 0, 20, 2)).folds("191b42", "6a70b8", "14163a", glow=.25).branch([(20, 39), (17, 28), (22, 16), (18, 5)], 12, 8).branch([(24, 39), (31, 30), (33, 18)], 8, 6, seed=3).hem("lrb", col="14163a")
    Image.fromarray((np.concatenate([np.concatenate([t.pictures()[i] for t in (a, b, c, d)], 1) for i in (0, 1)], 0) * 255).astype(np.uint8)).save(sys.argv[2]); print("DEMO", sys.argv[2])
