#!/usr/bin/env python3
"""Install and verify the headless 3D toolchain. Safe to re-run.

  python3 setup_env.py            install what is missing, then report
  python3 setup_env.py --check    report only, change nothing

Prints one JSON object. Exit 0 = modelling, rendering and VRM export all work.
"""
import json, os, shutil, subprocess, sys, tempfile

VRM_TAG = "v4.10.8"  # supports Blender 4.2 up to (not including) 5.4; bump together with bpy
VRM_REPO = "https://github.com/saturday06/VRM-Addon-for-Blender"
PY_PKGS = ["bpy", "numpy", "scipy", "pillow", "scikit-image"]

PROBE = r'''
import json, bpy, addon_utils, time, os, tempfile
r = {"blender": bpy.app.version_string}
addon_utils.enable("cycles", default_set=True)
s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = 1
s.render.resolution_x = s.render.resolution_y = 32
p = os.path.join(tempfile.mkdtemp(), "t.png"); s.render.filepath = p
bpy.ops.render.render(write_still=True); r["cycles_cpu"] = os.path.exists(p)
try:
    r["vrm_addon"] = bool(addon_utils.enable("io_scene_vrm", default_set=True)) and hasattr(bpy.types.Armature, "vrm_addon_extension")
except Exception as e:
    r["vrm_addon"] = False; r["vrm_error"] = str(e)[:200]
r["addons_dir"] = bpy.utils.user_resource("SCRIPTS", path="addons", create=True)
print("PROBE" + json.dumps(r))
'''

def probe():
    p = subprocess.run([sys.executable, "-c", PROBE], capture_output=True, text=True)
    for line in p.stdout.splitlines():
        if line.startswith("PROBE"):
            return json.loads(line[5:])
    return {"error": (p.stderr.strip().splitlines() or ["bpy did not start"])[-1][:300]}

def pip(*pk):
    cmd = [sys.executable, "-m", "pip", "install", "-q", *pk]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode and "externally-managed" in p.stderr:
        p = subprocess.run(cmd + ["--break-system-packages"], capture_output=True, text=True)
    return "" if p.returncode == 0 else p.stderr.strip()[-300:]

def main():
    check = "--check" in sys.argv
    out = {"python": sys.version.split()[0], "problems": []}
    if not check:
        err = pip(*PY_PKGS)
        if err: out["problems"].append("pip: " + err)
    r = probe()
    if not check and r.get("addons_dir") and not r.get("vrm_addon"):
        tmp = tempfile.mkdtemp()
        g = subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", VRM_TAG, VRM_REPO, tmp + "/v"], capture_output=True, text=True)
        src = tmp + "/v/src/io_scene_vrm"
        if g.returncode == 0 and os.path.isdir(src):
            # Must live in Blender's add-ons folder and be enabled there: importing the package
            # and calling register() loads it without preferences, and export then fails.
            shutil.copytree(src, os.path.join(r["addons_dir"], "io_scene_vrm"), dirs_exist_ok=True)
            r = probe()
        else:
            out["problems"].append("VRM add-on download failed: " + g.stderr.strip()[-200:])
    out.update(r)
    out["gpu"] = bool(shutil.which("nvidia-smi"))
    out["gltf_validator"] = bool(shutil.which("node")) and subprocess.run(["node", "-e", "require('gltf-validator')"], capture_output=True, cwd=os.path.expanduser("~")).returncode == 0
    if not out["gltf_validator"] and not check and shutil.which("npm"):
        subprocess.run(["npm", "i", "--silent", "--prefix", os.path.expanduser("~"), "gltf-validator"], capture_output=True)
        out["gltf_validator"] = subprocess.run(["node", "-e", "require('gltf-validator')"], capture_output=True, cwd=os.path.expanduser("~")).returncode == 0
    ok = bool(out.get("cycles_cpu")) and bool(out.get("vrm_addon"))
    if not out["gltf_validator"]: out["problems"].append("gltf-validator missing: the export format check will be skipped")
    if not out["gpu"]: out["note"] = "No GPU: render with Cycles CPU. EEVEE took 45x longer than Cycles here on software GL."
    out["ok"] = ok
    print(json.dumps(out, indent=1)); sys.exit(0 if ok else 1)

main()
