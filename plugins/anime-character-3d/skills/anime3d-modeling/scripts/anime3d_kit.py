"""Parametric building blocks for anime characters in Blender (bpy, numpy, scipy).

Import it from a build script; do not copy code out of it:
    import sys; sys.path.insert(0, "<skill>/scripts"); import anime3d_kit as k
Metres, Z up, character faces -Y, character's left = +X, feet at z=0. Every mesh helper returns the object.

  k.reset()                                         empty scene
  k.set_light(az)                                   turn the toon light of all materials, e.g. with the review camera
  k.toon(name, lit, shade, thr, img, outline)       flat two-tone material, preview = export colour
  k.loft(name, rings, mats, seg, arc, matf)         torso, skirt, jacket (arc=(a0,a1) leaves it open)
  k.tube(name, pts, radii, mats, seg, n, flat)      limbs, sleeves, fingers, straps
  k.Skull(chin, top, profile)                       .at(azimuth_deg, t, off) .face(x, z) .mesh(name, mat)
  k.scalp(name, skull, mat)                         hair-coloured under-layer; add before any clump
  k.strand(name, pts, width, thick, mat, tip)       one hair clump; k.flow(skull, ...) makes its path
  k.decal(name, fn, skull, side, centre, ...)       eye, lash, brow, mouth strips laid on the face, with shape keys
  k.humanoid(J)                                     armature with VRM bone names (J: joint dict from k.joints(height))
  k.weight(obj, fn) / k.chain(bones, soft) / k.rigid(bone)      explicit weights
  k.outline(obj, metres)                            inverted-hull line; call last, after k.bind(obj, rig)
"""
import math
import bpy, bmesh, numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline

LIGHT = np.array((-.45, -.75, .55)) / np.linalg.norm((-.45, -.75, .55))
R = math.radians

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); set_light()

def set_light(az=None):
    """Direction of the toon light for every material at once. az: turn it with the camera (degrees), so that back views are not all shadow."""
    a = R(az or 0); c, s = math.cos(a), math.sin(a); x, y, z = LIGHT; bpy.context.scene["toon_light"] = [float(c * x - s * y), float(s * x + c * y), float(z)]

def light_in(nt, socket):
    """Connect the shared light direction (scene property toon_light) to a vector socket."""
    n = nt.nodes.new("ShaderNodeAttribute"); n.attribute_type = "VIEW_LAYER"; n.attribute_name = "toon_light"; nt.links.new(n.outputs["Vector"], socket)

def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1.0,)

def toon(name, lit, shade=None, thr=.5, soft=.02, img=None, outline=.0012):
    """thr: 0..1, higher = more shadow. Faces look best near .22, skin .36, cloth .5."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    out, em = N("ShaderNodeOutputMaterial"), N("ShaderNodeEmission"); L(em.outputs[0], out.inputs[0])
    if img: t = N("ShaderNodeTexImage"); t.image = img if not isinstance(img, str) else bpy.data.images.load(img); L(t.outputs[0], em.inputs[0])
    else:
        g, d, mr, r = N("ShaderNodeNewGeometry"), N("ShaderNodeVectorMath"), N("ShaderNodeMapRange"), N("ShaderNodeValToRGB")
        d.operation = "DOT_PRODUCT"; light_in(nt, d.inputs[1]); mr.inputs[1].default_value = -1
        L(g.outputs["Normal"], d.inputs[0]); L(d.outputs["Value"], mr.inputs[0]); L(mr.outputs[0], r.inputs[0]); L(r.outputs[0], em.inputs[0])
        e = r.color_ramp.elements; e[0].position, e[1].position = thr - soft, thr + soft; e[0].color, e[1].color = srgb(shade or lit), srgb(lit)
    m["export_color"], m["export_shade"], m["export_outline"] = lit, shade or lit, float(outline); return m

def _mat(m): return bpy.data.materials[m] if isinstance(m, str) else m

def grid(nu, nv, closed=True, flip=False):
    F = []
    for j in range(nv - 1):
        for i in range(nu if closed else nu - 1):
            a, b = j * nu + i, j * nu + (i + 1) % nu; f = (a, b, b + nu, a + nu); F.append(f[::-1] if flip else f)
    return F

def mesh(name, V, F, mats, fm=None, uv=None, smooth=True, fix_normals=True, group="Body"):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for m in mats: me.materials.append(_mat(m))
    if fm: me.polygons.foreach_set("material_index", fm)
    if uv is not None:
        l = me.uv_layers.new(name="UVMap")
        for li, lp in enumerate(me.loops): l.data[li].uv = uv[lp.vertex_index]
    if fix_normals: b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons)); o["group"] = group; return o

def dense(rows, n):
    """Resample a list of number tuples smoothly without overshoot."""
    r = np.array(rows, float); return PchipInterpolator(np.linspace(0, 1, len(r)), r)(np.linspace(0, 1, n))

def loft(name, rings, mats, seg=32, n=None, arc=None, matf=None, caps=True, mod=None, **kw):
    """rings: (cx, cy, z, half width, front depth, back depth). matf(ring, segment)->slot. mod(angle, 0..1)->radius factor (pleats)."""
    r = dense(rings, n or len(rings) * 4); V = []; m = len(r); A = np.linspace(R(arc[0]), R(arc[1]), seg) if arc else np.arange(seg) * 2 * math.pi / seg
    for k, (cx, cy, z, w, f, b) in enumerate(r):
        for a in A: s, c = math.sin(a), math.cos(a); q = mod(a, k / (m - 1)) if mod else 1; V.append((cx + w * s * q, cy - (f if c > 0 else b) * c * q, z))
    F = grid(seg, m, not arc); per = seg - 1 if arc else seg; fm = [matf(i // per, i % per) if matf else 0 for i in range(len(F))]
    if caps and not arc: F += [tuple(range(seg)), tuple(range((m - 1) * seg, m * seg))]; fm += [fm[0], fm[-1]]
    return mesh(name, V, F, mats, fm, **kw)

def tube(name, pts, radii, mats, seg=16, n=20, flat=1.0, matf=None, **kw):
    C = dense(pts, n); r = dense([(x,) for x in radii], n)[:, 0]; D = np.gradient(C, axis=0); V = []
    for i in range(n):
        d = D[i] / np.linalg.norm(D[i]); a = np.array((0, 1, 0)) if abs(d[1]) < .8 else np.array((0, 0, 1)); b = np.cross(d, a); b /= np.linalg.norm(b); a = np.cross(b, d)
        for j in range(seg): t = 2 * math.pi * j / seg; V.append(C[i] + a * r[i] * math.cos(t) + b * r[i] * flat * math.sin(t))
    F = grid(seg, n); fm = [matf(i // seg) if matf else 0 for i in range(len(F))]; F += [tuple(range(seg)), tuple(range((n - 1) * seg, n * seg))]; return mesh(name, V, F, mats, fm + [fm[0], fm[-1]], **kw)

class Skull:
    """Head surface from chin (t=0) to crown (t=1). profile rows: t, half width, front depth, back depth, centre y. Values are fractions of head height."""
    ANIME = [(0, .048, .052, .035, -.287), (.04, .104, .117, .087, -.243), (.10, .161, .187, .148, -.191), (.18, .217, .265, .226, -.122), (.28, .265, .328, .313, -.057), (.40, .300, .348, .387, -.017),
             (.52, .324, .365, .435, .009), (.64, .335, .370, .457, .026), (.76, .326, .348, .439, .035), (.87, .270, .278, .348, .043), (.95, .174, .178, .226, .052), (1, .017, .017, .017, .052)]
    def __init__(s, chin, top, profile=None, n=2.25, eye_t=.362, nose_t=.235):
        p = np.array(profile or s.ANIME, float); s.chin, s.h, s.n, s.eye_t, s.nose_t = chin, top - chin, n, eye_t, nose_t; s.f = [PchipInterpolator(p[:, 0], p[:, i] * s.h) for i in (1, 2, 3, 4)]
    def at(s, az, t, off=0.0):
        """Point at azimuth (0 = front, + = character's left). Below t=.40 hair must not follow the jaw: use flow()."""
        q = min(max(t, 0), 1); S, C = math.sin(R(az)), math.cos(R(az)); w, f, b, c = (float(g(q)) for g in s.f); e = 2 / s.n
        return np.array((( w + off) * math.copysign(abs(S) ** e, S), c - ((f if C > 0 else b) + off) * math.copysign(abs(C) ** e, C), s.chin + t * s.h + (off if t > .95 else off * max(0, (t - .6) / .35))))
    def face(s, x, z):
        """y of the face front at (x, z): nose, lips and eye sockets included."""
        t = min(max((z - s.chin) / s.h, 0), 1); w, f, _, c = (float(g(t)) for g in s.f); H = s.h
        y = c - f * max(0, 1 - (abs(x) / w) ** s.n) ** (1 / s.n); G = lambda v, m, d: math.exp(-((v - m) / d) ** 2)
        y -= .037 * H * G(x, 0, .0226 * H) * G(t, s.nose_t, .028) - .011 * H * G(x, 0, .026 * H) * G(t, s.nose_t + .09, .07)
        return y - .007 * H * G(x, 0, .052 * H) * G(t, s.nose_t - .113, .03) + .015 * H * G(abs(x), .1435 * H, .087 * H) * G(t, s.eye_t + .025, .08)
    def mesh(s, name, mat, seg=48, **kw):
        ts = np.concatenate([np.linspace(0, .5, 26), np.linspace(.53, 1, 16)]); V = []
        for t in ts:
            for i in range(seg):
                a = 360 * i / seg; p = s.at(a, t)
                if math.cos(R(a)) > .05: p[1] = s.face(p[0], p[2])
                V.append(p)
        m = len(ts); return mesh(name, V, grid(seg, m) + [tuple(range(seg)), tuple(range((m - 1) * seg, m * seg))], [mat], group="Face", **kw)

def scalp(name, sk, mat, off=.0065, hairline=((0, .80), (35, .78), (60, .66), (80, .50), (100, .32), (125, .12), (180, .06)), seg=48, n=12):
    """Under-layer in hair colour. Clumps never close the crown or the gaps between them by themselves: always add this first."""
    h = PchipInterpolator(*zip(*hairline)); V = []
    for j in range(n):
        for i in range(seg): a = 360 * i / seg; t0 = float(h(abs((a + 180) % 360 - 180))); V.append(sk.at(a, t0 + (1 - t0) * (j / (n - 1)) ** .8, off))
    return mesh(name, V, grid(seg, n) + [tuple(range((n - 1) * seg, n * seg))], [mat], group="Hair")

def flow(sk, az0, az1, t_end, off=(.010, .016), t0=.98, flick=0.0, hold=.40, n=6):
    """Clump path from the crown down to t_end (may be negative). Keeps the skull's width below t=hold: following the jaw makes the hair wrap round the neck."""
    P = []
    for u in np.linspace(0, 1, n):
        t = t0 + (t_end - t0) * u ** 1.15; a = az0 + (az1 - az0) * u ** .7; q = sk.at(a, max(t, hold), off[0] + (off[1] - off[0]) * u)
        if t < hold: d = hold - t; back = max(0, -math.cos(R(a))); q[2] = sk.chin + t * sk.h; q[0] *= 1 - .18 * d * (1 + back) + .25 * d * d * flick; q[1] = .006 + (q[1] - .006) * (1 - .55 * d * back + .5 * d * d * flick)
        P.append(q)
    return P

def strand(name, pts, width, thick, mat, tip=None, centre=None, n=16, m=8, taper=.45, **kw):
    """Tapered clump with a lens section, thin toward the head. centre: a point the clump faces away from (head centre)."""
    P = np.array(pts, float); s = np.linspace(0, 1, len(P)); cs = CubicSpline(s, P); q = np.linspace(0, 1, n); C, D = cs(q), cs(q, 1); V = []; ce = np.array(centre if centre is not None else P.mean(0) + (0, .1, 0), float)
    for i, t in enumerate(q):
        d = D[i] / np.linalg.norm(D[i]); o = C[i] - ce
        if C[i][2] < ce[2]: o[2] *= .1
        o = o - d * o.dot(d); o /= np.linalg.norm(o) + 1e-9; b = np.cross(d, o); k = max(min(1, .45 + t * 2.2) * (1 - max(0, (t - taper) / (1 - taper)) ** 1.7), .015)
        for j in range(m): a = 2 * math.pi * j / m; y = math.sin(a); V.append(C[i] + b * width * k * math.cos(a) + o * thick * k * abs(y) ** .8 * (1 if y > 0 else -.5))
    F = grid(m, n) + [tuple(range(m)), tuple(range((n - 1) * m, n * m))]; fm = [int(bool(tip) and j // m > n * .72) for j in range(m * (n - 1))] + [0, int(bool(tip))]
    return mesh(name, V, F, [mat] + ([tip] if tip else []), fm, group="Hair", **kw)

def decal(name, fn, sk, side, centre, mat, off=.0008, nu=25, nv=2, keys=None, uv_size=None):
    """Strip on the face. fn(u)->(dx, z_low, z_high) relative to centre=(x, z); side=+1/-1 mirrors x. keys={"blink": fn2}. uv_size: metres covered by a square texture centred on centre."""
    def pts(f):
        V, U = [], []
        for r in range(nv):
            for i in range(nu): dx, a, b = f(i / (nu - 1)); dz = a + (b - a) * r / (nv - 1); x, z = centre[0] + dx, centre[1] + dz; V.append((side * x, sk.face(x, z) - off, z)); U.append((.5 + dx / uv_size, .5 + dz / uv_size) if uv_size else (0, 0))
        return V, U
    V, U = pts(fn); o = mesh(name, V, grid(nu, nv, False, side < 0), [mat], uv=U if uv_size else None, fix_normals=False, group="Face")
    for n, f in (keys or {}).items():
        if not o.data.shape_keys: o.shape_key_add(name="Basis")
        kb = o.shape_key_add(name=n); kb.value = 0
        for i, v in enumerate(pts(f)[0]): kb.data[i].co = [float(c) for c in v]
    return o

def joints(h=1.6):
    """Joint positions for an adult figure of height h (7 heads), A-pose. Edit the dict to fit the character before k.humanoid()."""
    s = h / 1.645; J = dict(hips=(0, .012, .90), spine=(0, .010, 1.0), chest=(0, .010, 1.12), neck=(0, .014, 1.36), head=(0, .006, 1.43), top=(0, .006, 1.64), shoulder=(.03, .016, 1.335), upperArm=(.128, .016, 1.318), lowerArm=(.295, .022, 1.135), hand=(.445, .006, .975),
        upperLeg=(.074, .012, .86), lowerLeg=(.083, .012, .49), foot=(.087, .024, .085), toes=(.091, -.075, .02), toeEnd=(.092, -.125, .015), eye=(.0335, -.04, 1.498)); return {k: np.array(v) * s for k, v in J.items()}

def humanoid(J, fingers=True, name="Rig", curl=(6, 12, 10)):
    """curl: bend of the three finger joints in degrees toward the palm. A relaxed hand is never flat."""
    ad = bpy.data.armatures.new(name); rig = bpy.data.objects.new(name, ad); bpy.context.scene.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
    def B(n, h, t, p=None): b = ad.edit_bones.new(n); b.head = [float(x) for x in h]; b.tail = [float(x) for x in t]; b.parent = ad.edit_bones[p] if p else None
    B("hips", J["hips"], J["spine"]); B("spine", J["spine"], J["chest"], "hips"); B("chest", J["chest"], J["neck"], "spine"); B("neck", J["neck"], J["head"], "chest"); B("head", J["head"], J["top"], "neck")
    sc = J["top"][2] / 1.64; ar = (J["hand"] - J["lowerArm"]); ar = ar / np.linalg.norm(ar)
    for S, m in (("left", np.array((1, 1, 1))), ("right", np.array((-1, 1, 1)))):
        g = lambda k: J[k] * m; e = J["hand"] + ar * .09 * sc
        for n, a, b, p in (("Shoulder", g("shoulder"), g("upperArm"), "chest"), ("UpperArm", g("upperArm"), g("lowerArm"), S + "Shoulder"), ("LowerArm", g("lowerArm"), g("hand"), S + "UpperArm"), ("Hand", g("hand"), e * m, S + "LowerArm"),
            ("UpperLeg", g("upperLeg"), g("lowerLeg"), "hips"), ("LowerLeg", g("lowerLeg"), g("foot"), S + "UpperLeg"), ("Foot", g("foot"), g("toes"), S + "LowerLeg"), ("Toes", g("toes"), g("toeEnd"), S + "Foot"), ("Eye", g("eye"), g("eye") - np.array((0, .03, 0)), "head")): B(S + n, a, b, p)
        if fingers:
            inw = np.array((-1., 0, 0)); inw -= ar * (inw @ ar); inw /= np.linalg.norm(inw)      # palms face the thighs
            for n_, (f, y, l) in enumerate((("Index", -.026, .062), ("Middle", -.009, .070), ("Ring", .009, .066), ("Little", .026, .052))):
                q = J["hand"] + (ar * (.080 - .004 * (n_ == 3)) + np.array((0, y, 0))) * sc; p = S + "Hand"; g = 0; e_ = q
                for j, a, b, c_ in (("Proximal", 0, .42, curl[0]), ("Intermediate", .42, .72, curl[1]), ("Distal", .72, 1, curl[2])):
                    g += R(c_ * (.8 + .22 * n_)); d_ = ar * math.cos(g) + inw * math.sin(g) + np.array((0, y * .9, 0)); q2 = e_ + d_ / np.linalg.norm(d_) * l * (b - a) * sc; B(S + f + j, e_ * m, q2 * m, p); p = S + f + j; e_ = q2
            q = J["hand"] + (ar * .022 + np.array((0, -.022, 0))) * sc; v = ar * .062 * sc + np.array((0, -.026, 0)) * sc; p = S + "Hand"
            for j, a, b in (("Metacarpal", 0, .35), ("Proximal", .35, .7), ("Distal", .7, 1)): B(S + "Thumb" + j, (q + v * a) * m, (q + v * b) * m, p); p = S + "Thumb" + j
    bpy.ops.object.mode_set(mode="OBJECT"); return rig

def add_chain(rig, prefix, pts, parent):
    """Extra bones for hair, skirt, ribbons. pts: joints root to tip."""
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT"); p = parent; out = []
    for i in range(len(pts) - 1): b = rig.data.edit_bones.new(f"{prefix}{i+1}"); b.head = [float(x) for x in pts[i]]; b.tail = [float(x) for x in pts[i + 1]]; b.parent = rig.data.edit_bones[p]; p = b.name; out.append(p)
    bpy.ops.object.mode_set(mode="OBJECT"); return out

def rigid(bone): return lambda p: {bone: 1.0}

def chain(rig, bones, soft=.02):
    """Weights by distance to bone segments. soft: metres of blend; about half the limb radius works for joints."""
    S = {b: (np.array(rig.data.bones[b].head_local), np.array(rig.data.bones[b].tail_local)) for b in bones}
    def f(p):
        w = {}
        for b, (a, c) in S.items(): d = c - a; t = np.clip((p - a) @ d / (d @ d), 0, 1); w[b] = 1 / (np.linalg.norm(p - a - d * t) + soft) ** 6
        return w
    return f

def weight(o, fn, limit=4):
    for v in o.data.vertices:
        w = sorted(fn(np.array(v.co)).items(), key=lambda x: -x[1])[:limit]; s = sum(x for _, x in w); w = [(b, x / s) for b, x in w if x / s > .01]; s = sum(x for _, x in w)
        for b, x in w: (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([v.index], x / s, "REPLACE")

def bind(o, rig): o.parent = rig; m = o.modifiers.new("Rig", "ARMATURE"); m.object = rig

def outline(o, width=.0011, colour="2a1c2c"):
    m = bpy.data.materials.get("Outline")
    if not m:
        m = bpy.data.materials.new("Outline"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
        out, em, tr, mx, g = N("ShaderNodeOutputMaterial"), N("ShaderNodeEmission"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"), N("ShaderNodeNewGeometry"); em.inputs[0].default_value = srgb(colour)
        L(g.outputs["Backfacing"], mx.inputs[0]); L(em.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
    o.data.materials.append(m); s = o.modifiers.new("Outline", "SOLIDIFY"); s.thickness = width; s.offset = 1; s.use_flip_normals = True; s.use_rim = False; s.material_offset = len(o.data.materials) - 1
