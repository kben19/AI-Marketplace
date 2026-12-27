#!/usr/bin/env python3
"""Smallest complete use of anime3d_kit: a low-poly rigged figure. Usage: python3 example_mannequin.py OUT.blend
Also the kit's smoke test and the source of the eval fixtures. Defects for QA evals: --break (technical: lost hand bone, unweighted clump), --break-look (visual only: open crown)."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, anime3d_kit as k
out = next(a for a in sys.argv[1:] if not a.startswith("--")); broken = "--break" in sys.argv
k.reset(); k.toon("Skin", "fff0e6", "f3bfb0", .36); k.toon("Face", "fff0e6", "f3bfb0", .22); k.toon("Hair", "8a5a44", "5c3730"); k.toon("Cloth", "4c6a8a", "33465f"); k.toon("Shoe", "2e3038", "1c1d23"); k.toon("Eye", "2f6b4f", outline=0); k.toon("Line", "33222c", outline=0)
J = k.joints(1.62); rig = k.humanoid(J); s = 1.62 / 1.645; sk = k.Skull(1.415 * s, 1.645 * s); H = sk.h; ec = (.1435 * H, sk.chin + sk.eye_t * H); parts = []
def add(o, w, line=.0011): k.weight(o, w); k.bind(o, rig); parts.append(o); line and k.outline(o, line); return o
add(sk.mesh("Head", "Face", seg=32), k.rigid("head"))
hi = lambda u: -.004 + .0065 * u + .019 * math.sin(math.pi * u ** .86 if u > 0 else 0) ** .62 if 0 < u < 1 else -.004 + .0065 * u
lo = lambda u: -.004 + .0065 * u - .0125 * max(0, math.sin(math.pi * u)) ** .62
X = lambda u: (u - .5) * .0435
for sd, n in ((1, "L"), (-1, "R")):
    add(k.decal("Eye" + n, lambda u: (X(u), lo(u), hi(u)), sk, sd, ec, "Eye", .0004, nu=13, nv=5, keys={"blink": lambda u: (X(u), lo(u), lo(u) + .0004)}), k.rigid("head"), 0)
    add(k.decal("Lash" + n, lambda u: (X(u), hi(u), hi(u) + .003), sk, sd, ec, "Line", .0012, nu=13, keys={"blink": lambda u: (X(u), lo(u), lo(u) + .003)}), k.rigid("head"), 0)
mz = (0, sk.chin + .128 * H); mo = lambda w, c, d: (lambda u: ((u - .5) * w, c * (2 * u - 1) ** 2 - d * math.sin(math.pi * u) - .0004, c * (2 * u - 1) ** 2 + .0004))
add(k.decal("Mouth", mo(.019, .001, 0), sk, 1, mz, "Line", .0008, nu=11, keys={"aa": mo(.02, .001, .011), "happy": mo(.026, .004, .001)}), k.rigid("head"), 0)
c = (0, .01, sk.chin + .55 * H)
if "--break-look" not in sys.argv: add(k.scalp("Scalp", sk, "Hair", seg=32), k.rigid("head"))
for i, (a, t) in enumerate([(-48, .40), (-30, .47), (-10, .50), (10, .44), (30, .50), (48, .40)]): add(k.strand(f"Bang{i}", k.flow(sk, a * .6, a, t, (.009, .014)), .021, .006, "Hair", centre=c, n=9, m=6), k.rigid("head"))
for i, a in enumerate(range(70, 291, 20)): add(k.strand(f"Back{i}", k.flow(sk, a, a + (4 if i % 2 else -5), .02 + .06 * (i * 7 % 3 - 1), (.010, .020), flick=1.5 * (i % 2)), .030, .010, "Hair", centre=c, n=9, m=6), k.rigid("head"))
z = lambda *r: [tuple(np.array(x) * s) for x in r]
add(k.loft("Neck", z((0, .02, 1.34, .045, .034, .034), (0, .012, 1.39, .030, .029, .031), (0, .004, 1.455, .029, .026, .032)), ["Skin"], 14, 6), k.chain(rig, ["chest", "neck", "head"], .012))
add(k.loft("Torso", z((0, .018, 1.375, .034, .032, .034), (0, .016, 1.335, .112, .050, .055), (0, .012, 1.30, .137, .066, .066), (0, .008, 1.22, .130, .094, .069), (0, .010, 1.06, .094, .060, .058), (0, .012, .92, .132, .080, .092), (0, .012, .80, .138, .080, .088)), ["Cloth"], 20, 16), k.chain(rig, ["hips", "spine", "chest"], .05))
add(k.loft("Skirt", z((0, .012, .95, .128, .082, .096), (0, .012, .74, .205, .160, .172)), ["Cloth"], 48, 5, caps=False, mod=lambda a, t: 1 + .05 * t * math.cos(a * 12)), lambda p: {"hips": 1 - .6 * np.clip((.93 - p[2]) / .2, 0, 1), "leftUpperLeg": 1e-6 + .6 * np.clip((.93 - p[2]) / .2, 0, 1) * np.clip(p[0] * 5 + .5, 0, 1), "rightUpperLeg": 1e-6 + .6 * np.clip((.93 - p[2]) / .2, 0, 1) * np.clip(.5 - p[0] * 5, 0, 1)})
for S, m in (("left", np.array((1, 1, 1))), ("right", np.array((-1, 1, 1)))):
    ar = J["hand"] - J["lowerArm"]; ar /= np.linalg.norm(ar); g = lambda n: J[n] * m
    add(k.tube("Arm" + S, [(J["upperArm"] - (.05, 0, -.002)) * m, g("upperArm"), g("lowerArm"), g("hand")], [.028, .044, .034, .024], ["Cloth"], 12, 14), k.chain(rig, [S + b for b in ("Shoulder", "UpperArm", "LowerArm")], .025))
    add(k.tube("Palm" + S, [J["hand"] * m, (J["hand"] + ar * .04) * m, (J["hand"] + ar * .086) * m], [.021, .034, .027], ["Skin"], 10, 5, flat=.42), k.rigid(S + "Hand"))
    for f in ("Index", "Middle", "Ring", "Little", "Thumb"):
        bs = [S + f + j for j in (("Metacarpal", "Proximal", "Distal") if f == "Thumb" else ("Proximal", "Intermediate", "Distal"))]; B = rig.data.bones; add(k.tube(f + S, [B[bs[0]].head_local, B[bs[1]].head_local, B[bs[2]].head_local, B[bs[2]].tail_local], [.0095, .0085, .008, .004], ["Skin"], 7, 9), k.chain(rig, bs, .004), .0007)
    add(k.tube("Leg" + S, [J["upperLeg"] * m, g("lowerLeg"), J["foot"] * m], [.076, .060, .046, .049, .032], ["Skin"], 14, 16), k.chain(rig, [S + "UpperLeg", S + "LowerLeg"], .03))
    add(k.tube("Shoe" + S, [(J["foot"] + (0, .035, -.045)) * m, (J["foot"] + (0, 0, -.045)) * m, (J["toes"] + (0, 0, .022)) * m, (J["toeEnd"] + (0, 0, .015)) * m], [.024, .040, .038, .018], ["Shoe"], 10, 9), k.chain(rig, [S + "Foot", S + "Toes"], .02))
if broken:   # planted: a missing required bone and unweighted vertices
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT"); eb = rig.data.edit_bones; ch = eb["rightHand"].children; [setattr(x, "parent", eb["rightLowerArm"]) for x in ch]; eb.remove(eb["rightHand"]); bpy.ops.object.mode_set(mode="OBJECT")
    o = bpy.data.objects["Back5"]; o.vertex_groups.clear()
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out)); print("SAVED", out, len(parts), "parts")
