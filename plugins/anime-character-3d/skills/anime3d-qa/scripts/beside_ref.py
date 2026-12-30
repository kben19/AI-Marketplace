#!/usr/bin/env python3
"""The model beside its design sheet, same scale, same ground line, view by view. The fastest way to find what is really wrong.

  python3 beside_ref.py FILE.blend character.json OUT.png

Uses every entry of "references" that has a view (front, back, side), a "crop" [x0, y0, x1, y1] and a "scale":
  "scale": {"m_per_px": 0.00171, "ground_y": 1017, "center_x": 277}      pixels of the whole picture, not of the crop
Measure m_per_px from the figure: height in metres / (ground line - top of the hair). "faces": "left" or "right" for a side view.
"""
import json, os, subprocess, sys, tempfile
from PIL import Image
if len(sys.argv) != 4: sys.exit(__doc__)
b, cj, out = sys.argv[1:4]; root = os.path.dirname(os.path.abspath(cj)); Q = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quick_shots.py"); R = [r for r in json.load(open(cj))["references"] if r.get("crop") and r.get("scale") and r.get("view") in ("front", "back", "side")]
if not R: sys.exit("ERROR: no reference has view, crop and scale. See the header of this script.")
d = tempfile.mkdtemp(); P = []
for i, r in enumerate(R):
    x0, y0, x1, y1 = r["crop"]; s = r["scale"]; h = y1 - y0; w = h * s["m_per_px"]; cz = (s["ground_y"] - (y0 + y1) / 2) * s["m_per_px"]; az = {"front": 0, "back": 180, "side": 90 if r.get("faces") == "left" else -90}[r["view"]]
    P.append(subprocess.Popen([sys.executable, Q, b, d, f"v{i}:{az}:0:0,0,{cz}:{w}", "--res", str(h)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True))
for p in P:
    e = p.communicate()[1]
    if p.returncode: sys.exit("ERROR: " + e[-400:])
H = max(r["crop"][3] - r["crop"][1] for r in R); W = [r["crop"][2] - r["crop"][0] for r in R]; S = Image.new("RGB", (2 * sum(W), H), "white"); x = 0
for i, (r, w) in enumerate(zip(R, W)):
    im = Image.open(os.path.join(root, r["file"])).convert("RGB"); S.paste(im.crop(r["crop"]), (x, 0)); m = Image.open(os.path.join(d, f"v{i}.png")).convert("RGB"); h = m.size[1]; off = r["scale"]["center_x"] - r["crop"][0]; S.paste(m.crop((h // 2 - off, 0, h // 2 - off + w, h)), (x + w, 0)); x += 2 * w
S.save(out); print("WROTE", out, "(drawing left, model right, for each view)")
