#!/usr/bin/env python3
"""Compare a render's silhouette with a reference drawing seen from the same side.

  python3 compare_ref.py RENDER.png REFERENCE.png --out overlay.png [--crop x0,y0,x1,y1]

Both figures are scaled to the same height, then compared. Prints overlap (IoU), overlap of
the body core without the arms (iou_core), and the width error per height band. Reference needs a plain or transparent background and one figure:
use --crop (pixels) to cut one view out of a design sheet.
Overlay: grey = both, red = only the model, blue = only the reference.
Use it to locate proportion errors. A high score does not mean that it looks good, and a pose
difference lowers it without meaning anything: VRM files are always in T-pose, so read iou_core.
"""
import argparse, json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
ap = argparse.ArgumentParser(); ap.add_argument("render"); ap.add_argument("ref"); ap.add_argument("--out", required=True); ap.add_argument("--crop"); a = ap.parse_args()
def mask(p, crop=None):
    i = Image.open(p).convert("RGBA"); i = i.crop([int(v) for v in crop.split(",")]) if crop else i; q = np.asarray(i).astype(int)
    if (q[..., 3] < 128).mean() > .05: m = q[..., 3] >= 128
    else:   # flat background: everything not connected to the border through border-like colour
        e = np.concatenate([q[0, :, :3], q[-1, :, :3], q[:, 0, :3], q[:, -1, :3]]); bg = np.median(e, 0)
        if (np.abs(e - bg).max(1) > 30).mean() > .25: sys.exit(f"ERROR: {p} has no plain background. Crop to one figure or remove the background first.")
        near = np.abs(q[..., :3] - bg).max(2) <= 22; lab, _ = nd.label(near); b = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}; m = ~np.isin(lab, list(b))
    lab, n = nd.label(nd.binary_opening(m, iterations=1))
    if not n: sys.exit(f"ERROR: no figure found in {p}")
    m = lab == 1 + np.argmax(nd.sum(m, lab, range(1, n + 1))); y, x = np.where(m); return m[y.min():y.max() + 1, x.min():x.max() + 1]
H = 800
def fit(m):
    r = np.asarray(Image.fromarray((m * 255).astype("uint8")).resize((max(1, round(m.shape[1] * H / m.shape[0])), H))) > 127
    x = np.where(r[int(.02 * H):int(.12 * H)])[1]; return r, int(x.mean()) if len(x) else r.shape[1] // 2      # align on the head: arms and props move the box centre
A, ca = fit(mask(a.render)); B, cb = fit(mask(a.ref, a.crop)); W = 2 * max(ca, cb, A.shape[1] - ca, B.shape[1] - cb) + 20
def place(m, c): o = np.zeros((H, W), bool); s = W // 2 - c; o[:, s:s + m.shape[1]] = m; return o
A, B = place(A, ca), place(B, cb); iou = (A & B).sum() / (A | B).sum()
k = slice(W // 2 - int(.12 * H), W // 2 + int(.12 * H)); core = (A[:, k] & B[:, k]).sum() / (A[:, k] | B[:, k]).sum()      # head, torso, legs: ignores most of the arms
names = ["head top", "face", "neck/shoulder", "chest", "waist", "hips", "thigh", "knee", "calf", "foot"]; bands = []
for k, n in enumerate(names):
    s = slice(k * H // 10, (k + 1) * H // 10); wa, wb = A[s].sum(1).mean(), B[s].sum(1).mean(); bands.append({"band": n, "height": f"{k*10}-{k*10+10}% from top", "model_vs_ref_width_pct": round(100 * (wa / wb - 1)) if wb else None})
o = np.full((H, W, 3), 245, "uint8"); o[A & B] = (150, 150, 155); o[A & ~B] = (225, 80, 70); o[B & ~A] = (70, 110, 225); i = Image.fromarray(o); ImageDraw.Draw(i).text((8, 6), f"IoU {iou:.2f}  red=model only  blue=reference only", fill=(0, 0, 0)); i.save(a.out)
print(json.dumps({"iou": round(float(iou), 3), "iou_core": round(float(core), 3), "bands": bands, "overlay": a.out}, indent=1))
