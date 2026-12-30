#!/usr/bin/env python3
"""Quick pictures while building, a few seconds each. For judging one spot; the official sheets come from render_sheet.py.

  python3 quick_shots.py FILE.blend OUTDIR NAME:AZ:EL:CX,CY,CZ:WIDTH[:clay][:hide=A+B] ... [--res 800] [--tile COLUMNS]

AZ 0 = front, 90 = her left side, 180 = back. CX,CY,CZ = point in the middle of the picture, WIDTH = metres shown across.
clay = grey without outlines, for shape. hide = objects whose names start with A or B. --tile also writes OUTDIR/all.png.
Run four calls with "&" and "wait" to use all cores. Example: face:0:0:0,0,1.50:.4  shoulder:-60:10:-.18,0,1.22:.24:clay
"""
import sys, os, math
import bpy, addon_utils; from mathutils import Vector
a = sys.argv[1:]; opt = {a[i][2:]: int(a[i + 1]) for i in range(len(a) - 1) if a[i] in ("--res", "--tile")}; a = [x for i, x in enumerate(a) if not x.startswith("--") and not a[i - 1].startswith("--")]; res = opt.get("res", 800); done = []
if len(a) < 3: sys.exit(__doc__)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); addon_utils.enable("cycles", default_set=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; c = sc.cycles; c.samples = 12; c.use_denoising = False; c.max_bounces = 2; c.transparent_max_bounces = 32; sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = False
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.72, .75, .82, 1)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; sc.render.resolution_x = sc.render.resolution_y = res; os.makedirs(a[1], exist_ok=True)
su = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); su.data.energy = 2.4; su.rotation_euler = (math.radians(50), 0, math.radians(-30)); sc.collection.objects.link(su)
clay = bpy.data.materials.new("clay"); clay.use_nodes = True; b = clay.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.6, .6, .64, 1); b.inputs["Roughness"].default_value = 1
for s in a[2:]:
    q = s.split(":"); n, az, el, ct, sz = q[:5]; o = q[5:]; t = Vector([float(x) for x in ct.split(",")]); A, E = math.radians(float(az)), math.radians(float(el)); cam.location = t + Vector((math.sin(A) * math.cos(E), -math.cos(A) * math.cos(E), math.sin(E))) * 6; cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.ortho_scale = float(sz); L = (-.4354, -.7257, .5322); sc["toon_light"] = [math.cos(A) * L[0] - math.sin(A) * L[1], math.sin(A) * L[0] + math.cos(A) * L[1], L[2]]; cl = "clay" in o; hide = [x for h in o if h.startswith("hide=") for x in h[5:].split("+")]; bpy.context.view_layer.material_override = clay if cl else None; ch = []
    for ob in sc.objects:
        if ob.type == "MESH":
            if any(ob.name.startswith(x) for x in hide) and not ob.hide_render: ob.hide_render = True; ch.append(ob)
            for m in ob.modifiers:
                if m.type == "SOLIDIFY": m.show_render = not cl
    sc.render.filepath = os.path.join(a[1], n + ".png"); done.append(sc.render.filepath); bpy.ops.render.render(write_still=True)
    for ob in ch: ob.hide_render = False
if "tile" in opt:
    from PIL import Image
    c = opt["tile"]; S = Image.new("RGB", (res * c, res * math.ceil(len(done) / c)), "white"); [S.paste(Image.open(f).convert("RGB"), (i % c * res, i // c * res)) for i, f in enumerate(done)]; S.save(os.path.join(a[1], "all.png"))
