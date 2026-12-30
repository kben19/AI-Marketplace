#!/usr/bin/env python3
"""Export every part of a character alone, with the same origin and skeleton, so that parts can be mixed in a game or an editor.

  python3 export_parts.py MASTER.blend PARTS.json OUTDIR [--formats glb,fbx] [--jobs 4] [--only a,b]

PARTS.json: {"folder_name": ["ObjectInMaster", ...], ...}, for example {"head": ["Head"], "outfit_top": ["Kimono", "Sleeves"]}.
An object may be in several entries (single parts and complete sets). Objects of the master that no entry names are listed as a warning.
"""
import argparse, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
EX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export_targets.py")
if len(sys.argv) >= 5 and sys.argv[1] == "--cut":       # worker: keep one part and the bones, save a copy
    import bpy
    src, out, keep = sys.argv[2], sys.argv[3], sys.argv[4].split("|"); bpy.ops.wm.open_mainfile(filepath=src); names = [o.name for o in bpy.data.objects if o.type == "MESH"]
    miss = [n for n in keep if n not in names]
    if miss: sys.exit(f"no object called {miss} in the master; it has {names}")
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.name not in keep: bpy.data.objects.remove(o)
        elif o.type == "MESH": o.hide_render = o.hide_viewport = False
    bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); sys.exit()
ap = argparse.ArgumentParser(); ap.add_argument("master"); ap.add_argument("parts"); ap.add_argument("out"); ap.add_argument("--formats", default="glb,fbx"); ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--only"); a = ap.parse_args()
P = json.load(open(a.parts)); P = {n: P[n] for n in a.only.split(",")} if a.only else P; src, dst = os.path.abspath(a.master), os.path.abspath(a.out); nf = len(a.formats.split(","))
def one(n):
    d = os.path.join(dst, n); os.makedirs(d, exist_ok=True); t = os.path.join(d, "_cut.blend"); r = subprocess.run([sys.executable, __file__, "--cut", src, t, "|".join(P[n])], capture_output=True, text=True)
    if not os.path.exists(t): return n, False, r.stderr.strip()[-300:]
    q = subprocess.run([sys.executable, EX, t, "--out", d, "--name", n, "--formats", a.formats], capture_output=True, text=True); os.remove(t); l = [x for x in q.stdout.splitlines() if x.startswith("EXPORTED")]; e = [x.split("errors=")[1].split()[0] for x in l if "errors=" in x]
    return n, len(l) == nf and all(x == "0" for x in e), f"format errors={e or 'not checked'} " + " ".join(f"{x.rsplit('.', 1)[-1]}={os.path.getsize(os.path.join(d, x)) // 1024}KB" for x in sorted(os.listdir(d))) + ("" if len(l) == nf else q.stderr[-300:])
bad = 0
with ThreadPoolExecutor(a.jobs) as ex:
    for n, ok, msg in ex.map(one, P): bad += not ok; print(f"{'ok  ' if ok else 'FAIL'} {n:18s} {msg}", flush=True)
sys.exit(1 if bad else 0)
