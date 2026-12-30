"""A complete base body from joints: smooth volumes, relaxed hands, feet with toes, weights. Import after anime3d_kit.

  B = Body(k, rig, J, **options)       J = joint dict of k.joints(); options override the class attributes (rows, radii)
  V, F, N = B.mesh(tris)               the whole surface, cached on disk
  B.weight(p)                          weights of a point, for k.weight
  B.blush(V)                           0..1 per point: fingertips, knuckles, toes, heels, knees: feed it to a skin ramp (skin_ramp)
  skin_ramp(k, folder, base, rose, shade)   material whose picture runs from plain skin (u=0) to flushed skin (u=1)

The body wears nothing drawn on: add the underlayer as a second material by height, or clothes on top.
Basis for the default widths: head height 25 cm; limb widths follow the measured references in anime3d-study.
"""
import math, os
import numpy as np, bpy
import sculpt as s
A = np.array
def ss(v, a, b): t = np.clip((np.asarray(v, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

class Body:
    # z, half width, front depth, back depth, centre y
    TORSO = [(.84, .112, .078, .092, .012), (.90, .1205, .079, .104, .012), (.95, .1200, .076, .102, .011), (1.00, .1090, .070, .084, .009), (1.06, .0920, .063, .064, .008), (1.13, .0925, .068, .063, .008), (1.20, .1020, .078, .069, .009), (1.265, .1050, .070, .070, .013), (1.305, .0860, .051, .056, .016), (1.332, .045, .034, .038, .018)]
    BUST = ((.050, -.066, 1.205), .046)          # centre and radius; None for a flat chest
    LEG = [(.062, .010, .875), (.073, .003, .70), (.081, .000, .57), (.086, .004, .490), (.0905, .018, .385), (.0945, .025, .26), (.098, .026, .165), (.098, .026, .112)]; LEG_R = [.0690, .0615, .0500, .0430, .0455, .0365, .0275, .0268]
    ARM_R = [.0350, .0355, .0300, .0250, .0265, .0175]; NECK_R = [.040, .0300, .0290, .0290]
    FINGERS = [("Index", .0070), ("Middle", .0073), ("Ring", .0069), ("Little", .0060)]; PALM = (.0180, .0168); SOLE = .036          # height the foot stands on
    TOES = [(-.0235, -.126, .0112), (-.0065, -.127, .0082), (.0060, -.121, .0077), (.0170, -.112, .0072), (.0265, -.101, .0066)]     # x from the foot axis, y of the tip, radius
    def __init__(b, k, rig, J, **o):
        b.k, b.rig, b.J = k, rig, J; [setattr(b, n, v) for n, v in o.items()]; b.torso = s.Profile(b.TORSO); q = rig.data.bones; b.H = lambda n: A(q[n].head_local); b.T = lambda n: A(q[n].tail_local); b.ar = J["hand"] - J["lowerArm"]; b.ar /= np.linalg.norm(b.ar); b._c = {}
    SPLAY = 0.0          # degrees the feet turn outward; put the joints "toes" and "toeEnd" on the same line
    def straight(b, P):
        """Points of the left foot, turned back so that the toes point forward."""
        a = math.radians(b.SPLAY); c = b.J["foot"]; x, y = P[:, 0] - c[0], P[:, 1] - c[1]; return np.column_stack([c[0] + x * math.cos(a) + y * math.sin(a), c[1] - x * math.sin(a) + y * math.cos(a), P[:, 2]])
    def foot(b, P, g=0.0):
        return b.foot_flat(b.straight(P), g)
    def foot_flat(b, P, g=0.0):
        x = b.J["foot"][0]; z = b.SOLE; d = s.limb(P, [(x, .026, .118), (x, .030, z + .036), (x + .002, -.018, z + .030), (x + .004, -.066, z + .0185)], [.0268 + g, .0262 + g, .0262 + g, .0205 + g])
        for dx, y, r in b.TOES: X = x + .004 + dx; d = s.smin(d, s.limb(P, [(x + .004 + dx * .72, -.050, z + .018), (X, y * .5 - .046, z + r + .002), (X, y + r, z + r + .0005)], [r * 1.25 + g, r * .98 + g, r + g], sub=3, far=.03), .0045)
        d = s.smin(d, s.cone(P, (x + .012, .010, z + .018), (x + .016, -.056, z + .014), .018 + g, .016 + g), .012); return np.maximum(d, z - g - P[:, 2])
    def hand(b, P):
        h, ar = b.J["hand"], b.ar; d = s.limb(P, [h - ar * .03, h + ar * .012], b.PALM)
        for f, r in b.FINGERS:
            q = [b.H("left" + f + "Proximal"), b.H("left" + f + "Intermediate"), b.H("left" + f + "Distal"), b.T("left" + f + "Distal")]; off = (q[0] - h) @ A((0, 1, 0)); d = s.smin(d, s.cone(P, h + ar * .012 + A((0, off * .45, 0)), q[0], .0118, .0098), .012)
            d = s.smin(d, s.limb(P, [q[0] - ar * .012, q[1], q[2], q[3] - ar * .003], [r * 1.12, r, r * .90, r * .66]), .0032)
        q = [b.H("leftThumbMetacarpal"), b.H("leftThumbProximal"), b.H("leftThumbDistal"), b.T("leftThumbDistal")]; return s.smin(d, s.limb(P, q, [.0122, .0094, .0079, .0056]), .008)
    def field(b, P0):
        P = np.column_stack([np.abs(P0[:, 0]), P0[:, 1], P0[:, 2]]); J = b.J; d = b.torso(P)
        if b.BUST: d = s.smin(d, np.linalg.norm((P - A(b.BUST[0])) / A((1.05, 1.0, 1.0)), axis=1) - b.BUST[1], .030)
        leg = s.limb(P, b.LEG, b.LEG_R); lm = s.limb(P * (-1, 1, 1), b.LEG, b.LEG_R); d = s.smin(d, np.minimum(leg, lm), .028); lo = P[:, 2] < .22; d[lo] = np.minimum(d[lo], b.foot(P[lo])); n = J["neck"]; hd = J["head"]
        d = s.smin(d, s.limb(P, [(0, n[1] - .002, n[2] - .045), (0, n[1] - .006, n[2] + .015), (0, hd[1] - .004, hd[2] + .035), (0, hd[1] - .004, hd[2] + .10)], b.NECK_R), .022); u, e, h = J["upperArm"], J["lowerArm"], J["hand"]
        d = s.smin(d, s.limb(P, [(u[0] * .6, u[1] + .001, u[2] - .009), u, (u + e) / 2 + (0, -.003, 0), e, e * .7 + h * .3, h], b.ARM_R), .022); q = P[:, 0] > h[0] - .05; d[q] = s.smin(d[q], b.hand(P[q]), .006); return d
    def mesh(b, tris=17000):
        h = b.J["hand"]; x0 = h[0] - .045; X = s.axis((0, x0, .0045), (x0, h[0] + .105, .0014)); Y = s.axis((-.150, -.060, .0026), (-.060, .055, .0018), (.055, .135, .004)); zt = h[2] + .03; Z = s.axis((b.SOLE - .003, .12, .0024), (.12, zt - .24, .005), (zt - .24, zt, .0015), (zt, b.J["head"][2] + .075, .0045))
        V, F = s.surface(b.field, X, Y, Z, tris); return V, F, s.normals(b.field, V)
    # ---- weights
    def _ch(b, key, bones, soft):
        if key not in b._c: b._c[key] = b.k.chain(b.rig, bones, soft)
        return b._c[key]
    def upper(b, p, dt, ds):
        """Shoulder region. dt, ds: distance to the torso and to the sleeve volume: arm bones only get what belongs to the arm."""
        J = b.J; UA = J["lowerArm"] - J["upperArm"]; UA = UA / np.linalg.norm(UA); S = "left" if p[0] >= 0 else "right"; q = p * A((1 if p[0] >= 0 else -1, 1, 1)); al = (q - J["upperArm"]) @ UA; arm = float(ss(dt - ds, -.004, .046) * ss(al, -.045, .040)); z = p[2]
        c = float(ss(z, J["chest"][2] - .05, J["chest"][2] + .05)); h = 1 - float(ss(z, J["spine"][2] - .04, J["spine"][2] + .04)); W = {"hips": h * (1 - c), "spine": (1 - h) * (1 - c), "chest": c}; sh = .75 * float(ss(q[0], .035, .105) * ss(z, J["shoulder"][2] - .10, J["shoulder"][2] - .01)); W = {n: v * (1 - sh) for n, v in W.items()}; W[S + "Shoulder"] = sh; W = {n: v * (1 - arm) + 1e-7 for n, v in W.items()}
        for n, v in b._ch(S + "arm", [S + "UpperArm", S + "LowerArm"], .024)(p).items(): W[n] = v * arm + 1e-7
        return W
    def weight(b, p):
        J = b.J; S = "left" if p[0] >= 0 else "right"; ax = abs(p[0]); q = A((ax, p[1], p[2])); h = J["hand"]; FB = [S + f + j for f in ("Index", "Middle", "Ring", "Little") for j in ("Proximal", "Intermediate", "Distal")] + [S + "Thumb" + j for j in ("Metacarpal", "Proximal", "Distal")]
        if ax > h[0] - .06 and p[2] < h[2] + .06: return b._ch(S + "h", [S + "LowerArm", S + "Hand"] + FB, .004)(p)
        if ax > J["upperArm"][0] + .045 and p[2] > .75: return b._ch(S + "a", [S + "UpperArm", S + "LowerArm", S + "Hand"], .022)(p)
        if p[2] > J["neck"][2] - .02 and ax < .07: return b._ch("n", ["chest", "neck", "head"], .012)(p)
        if p[2] > J["hips"][2] + .03: return b.upper(p, float(b.torso(q[None])[0]), float(s.limb(q[None], [(.072, .015, J["upperArm"][2] - .009), J["upperArm"], J["lowerArm"]], b.ARM_R[:1] + [b.ARM_R[1], b.ARM_R[3]])[0]))
        w = b._ch(S + "l", ["hips", "spine"] + [S + x for x in ("UpperLeg", "LowerLeg", "Foot", "Toes")], .03)(p)
        if p[2] > J["upperLeg"][2] - .12: g = float(np.clip(ax / .03, 0, 1)); O = "right" if S == "left" else "left"; u = w.pop(S + "UpperLeg", 0); w[S + "UpperLeg"] = u * (.5 + .5 * g); w[O + "UpperLeg"] = u * (.5 - .5 * g)
        return w
    def blush(b, V):
        P = np.column_stack([np.abs(V[:, 0]), V[:, 1], V[:, 2]]); P = np.where(P[:, 2:] < .14, b.straight(P), P); o = np.zeros(len(P)); g = lambda c, r, a: a * np.exp(-(np.linalg.norm(P - A(c), axis=1) / r) ** 2)
        for f, _ in b.FINGERS: o = np.maximum.reduce([o, g(b.T("left" + f + "Distal"), .012, .95), g(b.H("left" + f + "Proximal"), .009, .40), g(b.H("left" + f + "Intermediate"), .007, .35)])
        o = np.maximum(o, g(b.T("leftThumbDistal"), .013, .9)); x = b.J["foot"][0] + .004
        for dx, y, r in b.TOES: o = np.maximum(o, g((x + dx, y + r, b.SOLE + r), .015, .85))
        return np.maximum.reduce([o, g((b.J["foot"][0], .052, b.SOLE + .015), .022, .7), g((b.J["lowerLeg"][0], -.045, b.J["lowerLeg"][2] + .01), .035, .45), g(b.J["lowerArm"] + A((0, .03, 0)), .03, .4)])

def skin_ramp(k, folder, base="fdeee6", rose="f3aea3", shade="f0c4b8", name="Skin", thr=.36, outline=.0008):
    import cloth_kit as ck, cloth_paint as cp
    os.makedirs(folder, exist_ok=True); u = np.linspace(0, 1, 256)[None, :, None].repeat(16, 0); L = cp.rgb(base) * (1 - u ** 1.2 * .62) + cp.rgb(rose) * u ** 1.2 * .62; S = L * cp.rgb(shade) / cp.rgb(base) * 1.0; return ck.toon_tex(k, name, ck.picture(L, os.path.join(folder, "skin.png")), ck.picture(S, os.path.join(folder, "skin_shade.png")), thr, .02, .10, outline=outline)
def set_ramp_uv(o, val):
    uv = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap"); lv = np.empty(len(o.data.loops), int); o.data.loops.foreach_get("vertex_index", lv); q = np.stack([.01 + .98 * np.clip(val, 0, 1)[lv], np.full(len(lv), .5)], 1); uv.data.foreach_set("uv", q.ravel())
