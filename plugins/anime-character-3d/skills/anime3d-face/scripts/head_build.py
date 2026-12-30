"""A finished anime head from numbers: skull, open eyes, painted face, ears, mouth with speech shapes, clean face light.

  H = head_build.Head(k, folder, preset, chin=1.380, top=1.630, **options)      options: see the class attributes
  objs = H.build(eye_bone, head_bone)       {"Head", "Eyes", "Iris", "Mouth"}: weighted by the functions given, not bound yet
  H.skull                                   for hair and accessories (.face(x, z) gives the front of the face)

rows = [(t, half width, front depth, back depth, centre y)] in head heights, t 0 = chin, 1 = crown. SOFT is young and round, SLIM is adult, with the wider cranium (WIDE) of current game heads.
"""
import math, os, sys
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import face_kit
A = np.array; cm = .01
LOW = [(0, .002, .002, .002, -.250), (.003, .026, .036, .030, -.254), (.012, .051, .070, .056, -.252), (.04, .099, .121, .094, -.236), (.10, .175, .194, .154, -.185), (.18, .244, .270, .230, -.120), (.28, .287, .330, .315, -.057)]
HIGH = [(.40, .306, .348, .387, -.017), (.52, .331, .365, .435, .009), (.64, .344, .370, .457, .026), (.76, .335, .348, .439, .035), (.87, .277, .278, .348, .043), (.95, .180, .178, .226, .052), (.978, .118, .120, .152, .052), (1, .012, .012, .012, .052)]
WIDE = [(.40, .318, .352, .392, -.017), (.52, .355, .372, .440, .009), (.64, .378, .378, .462, .026), (.76, .368, .356, .445, .035), (.87, .306, .286, .356, .043), (.95, .200, .185, .232, .052), (.978, .133, .125, .158, .052), (1, .012, .012, .012, .052)]      # cranium of measured anime heads: it carries the volume of the hair
SOFT = LOW + HIGH
SLIM = [(0, .002, .002, .002, -.262), (.003, .023, .034, .030, -.266), (.012, .046, .066, .056, -.263), (.04, .089, .114, .094, -.246), (.10, .160, .188, .154, -.193), (.18, .230, .266, .230, -.125), (.28, .284, .328, .315, -.059)] + WIDE

class Head:
    rows = SOFT; eye_t = .36; nose_t = .235; mouth_t = .130; ec = (.0427, None); skin = dict(base="fff0e6"); thr = .20; size = 2048; nose = 1.0; seg = 50; ears = True; mouth_w = 1.0; line = "7c3f42"; view = None
    def __init__(h, k, folder, preset, chin, top, **o):
        h.k, h.folder, h.chin, h.top = k, folder, chin, top; [setattr(h, a, b) for a, b in o.items()]; me = h; H = top - chin
        class S(k.Skull):
            def face(s, x, z):       # smaller, softer nose than the kit skull
                t = min(max((z - s.chin) / s.h, 0), 1); w, f, _, c = (float(g(t)) for g in s.f); u = s.h; G = lambda v, m, d: math.exp(-((v - m) / d) ** 2); y = c - f * max(0, 1 - (abs(x) / w) ** s.n) ** (1 / s.n)
                y -= me.nose * (.021 * u * G(x, 0, .024 * u) * (G(t, s.nose_t, .030) + .30 * G(t, s.nose_t + .045, .040)) + .010 * u * G(x, 0, .030 * u) * G(t, s.nose_t + .10, .07)); y -= .006 * u * G(x, 0, .052 * u) * G(t, me.mouth_t - .008, .035)
                return y + .012 * u * G(abs(x), .1435 * u, .087 * u) * G(t, s.eye_t + .025, .08)
        h.skull = S(chin, top, profile=h.rows, eye_t=h.eye_t, nose_t=h.nose_t); h.ec = (h.ec[0], h.ec[1] if h.ec[1] else chin + (h.eye_t - .028) * H); h.F = face_kit.Face(k, h.skull, preset, h.ec, view=h.view or (17.2, h.ec[1] - .009), skin=h.skin)
    def paint_middle(h, C, ep):
        """Painted nose, lips and soft warmth. cm, x = 0 middle of the face, z = 0 eye line."""
        G = lambda x, z, a, b: np.exp(-(((C.X - x) / a) ** 2 + ((C.Z - z) / b) ** 2)); K = h.F.skin; nz = (h.chin + h.nose_t * (h.top - h.chin) - h.ec[1]) / cm + .05; mz = (h.chin + h.mouth_t * (h.top - h.chin) - h.ec[1]) / cm
        C.im = ep.mul(C.im, K["warm"], .28 * G(0, nz - .35, .55, .42)); C.im = ep.mul(C.im, K["rose"], .30 * G(0, nz - .52, .30, .16)); C.im = ep.screen(C.im, "ffffff", .55 * G(-.05, nz - .02, .13, .20)); q = np.linspace(0, 1, 9)
        C.im = ep.mul(C.im, K["deep"], .90 * C.stroke(np.stack([.04 + .05 * q, nz - .22 - .26 * q], 1), .030 * np.sin(math.pi * np.clip(q, .05, .95)), .012)); C.im = ep.mul(C.im, K["rose"], .42 * G(0, mz - .37, .62, .17)); C.im = ep.screen(C.im, "fff4ee", .50 * G(-.10, mz - .40, .22, .07)); C.im = ep.mul(C.im, K["warm"], .40 * G(0, mz - .87, .55, .16)); C.im = ep.mul(C.im, K["warm"], .12 * ep.step(C.Z, 2.0, 6.5))
    def build(h, eye_weight, head_weight, extra=None):
        k, sk, FK = h.k, h.skull, h.F; ts = np.r_[0, .0015, .005, .012, .023, .038, np.linspace(.056, .165, 7), np.linspace(.18, .295, 11), np.linspace(.315, .5, 8), np.linspace(.53, .95, 13), .968, .982, .993, 1]; V = []; n = h.seg
        for t in ts:
            for i in range(n):
                a = 360 * i / n; a -= math.degrees(.45 * math.sin(math.radians(a))); p = sk.at(a, t)      # denser columns in front
                if math.cos(math.radians(a)) > .05 and t > .03: p[1] = sk.face(p[0], p[2])
                V.append(p)
        FK.paint(h.folder, h.size, extra=lambda C, ep: (h.paint_middle(C, ep), extra(C, ep) if extra else None), thr=h.thr); V, F, wall = FK.open_eyes(V, k.grid(n, len(ts)) + [tuple(range(n)), tuple(range((len(ts) - 1) * n, len(ts) * n))]); o = k.mesh("Head", V, F, ["Face", "LidWall"], [1 if i in wall else 0 for i in range(len(F))], group="Face"); FK.finish_head(o)
        me = o.data; c0 = A((0, .012, h.chin + .48 * (h.top - h.chin))); nn = []; e_ = A((.086, .098, .125)) * (h.top - h.chin) / .25       # clean face light: normals bent toward an egg, real ones kept under the jaw
        for v in me.vertices: p = A(v.co); e = (p - c0) / e_ ** 2; e /= np.linalg.norm(e); r = A(v.normal); t = np.clip((r[2] + .80) / .30, 0, 1) * (1 if p[1] < .03 else .3); q = e * t + (r + A((0, .5, -1.2)) * (r[2] < -.5)) * (1 - t); nn.append(tuple(q / np.linalg.norm(q)))
        me.normals_split_custom_set_from_vertices(nn); out = {"Head": o}; k.weight(o, head_weight)
        if h.ears:
            import sculpt as s; z0 = h.ec[1] - 1.463; Z = lambda z: z + z0; es = []
            for m in (1, -1):
                f = lambda P: np.maximum(s.smin(s.cone(P, (.081, .014, Z(1.452)), (.087, .021, Z(1.480)), .0065, .0125), s.cone(P, (.081, .014, Z(1.452)), (.079, .010, Z(1.442)), .0065, .0050), .006), -s.cone(P, (.091, .010, Z(1.462)), (.097, .016, Z(1.480)), .0015, .0045)); V, F = s.surface(f, s.axis((.06, .11, .0016)), s.axis((-.01, .045, .0016)), s.axis((Z(1.43), Z(1.50), .0016)), 420, False); N = s.normals(f, V); wx = float(sk.f[0]((Z(1.466) - h.chin) / (h.top - h.chin))); V = V + A((wx - .0875, .016, 0))
                if m < 0: V, N, F = V * (-1, 1, 1), N * (-1, 1, 1), F[:, ::-1]
                es.append(s.add("Ear", V, F, ["Face"], None, N, group="Face"))
            for e in es: e.data.uv_layers["UVMap"].data.foreach_set("uv", [.004, .9] * len(e.data.loops)); k.weight(e, head_weight)
            out["Head"] = s.join([o] + es, "Head"); H_ = out["Head"]; H_.vertex_groups["OutlineMask"].add([v.index for v in H_.data.vertices if v.co.y > .008 and abs(v.co.x) > .070 and Z(1.43) < v.co.z < Z(1.50)], .5, "REPLACE")
        ob = {}; [ob.setdefault(part, []).append(q) for q, part in FK.eyes(eye_weight, head_weight)]; ob["Mouth"] = h.mouth(head_weight)
        for part, L in ob.items():
            L.sort(key=lambda q: q.data.shape_keys is None)
            for q in L:
                if not q.data.uv_layers: q.data.uv_layers.new(name="UVMap")
            import sculpt as s; q = s.join(L, part); q["group"] = "Face"; out[part] = q
        return out
    SHAPES = dict(rest=(2.15, .12, 0, .0), aa=(2.2, .10, .15, 1.45), ih=(2.7, .12, .05, .62), ou=(1.15, .02, .30, .72), ee=(2.9, .22, .05, .85), oh=(1.6, .02, .30, 1.20), happy=(2.9, .42, .0, .95), sad=(1.9, -.20, 0, 0), angry=(1.9, -.24, 0, 0), relaxed=(2.5, .24, 0, 0), surprised=(1.3, .0, .25, .85))      # width, corner lift, opening up, opening down; cm
    def mouth(h, w):
        """Line, lower lip mark and a dark cavity with tongue and teeth, with one shape per sound and mood."""
        from PIL import Image, ImageDraw
        k, sk = h.k, h.skull; S = 256; rgb = lambda c: tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)); im = Image.new("RGB", (S * 2, S * 2), rgb("7a2335")); d = ImageDraw.Draw(im); d.ellipse((S * .45, S * 1.05, S * 1.55, S * 2.5), fill=rgb("e8838a")); d.rectangle((0, 0, S * 2, S * .30), fill=rgb("fffaf5")); f = os.path.join(h.folder, "mouth.png"); im.resize((S, S), Image.LANCZOS).save(f); i = bpy.data.images.load(f, check_existing=False); i.pack(); m = k.toon("Mouth", "ffffff", "ffffff", img=i, outline=0); m["export_texture"] = i.name; k.toon("Line", h.line, h.line, .5, outline=0)
        MO = {a: (b[0] * h.mouth_w, *b[1:]) for a, b in h.SHAPES.items()}; MC = (0, h.chin + h.mouth_t * (h.top - h.chin))
        def line(n): w_, c, up, dn = MO[n]; return lambda u: (lambda y, t: ((u - .5) * w_ * cm, (y - t) * cm, (y + t) * cm))(c * (2 * u - 1) ** 2 + up * math.sin(math.pi * u) + (0 if dn else .055 * math.exp(-((u - .5) / .10) ** 2) - .03 * math.sin(math.pi * u) ** 2), (.026 + .034 * abs(2 * u - 1) ** 1.5) * min(1, (1 - abs(2 * u - 1)) * 9 + .15) if not dn else .040 + .025 * math.sin(math.pi * u))
        def cav(n): w_, c, up, dn = MO[n]; return lambda u: ((u - .5) * w_ * .98 * cm, (c * (2 * u - 1) ** 2 - .015 - dn * max(0, math.sin(math.pi * u)) ** .6) * cm, (c * (2 * u - 1) ** 2 + .015 + up * math.sin(math.pi * u)) * cm)
        def low(n): w_, c, up, dn = MO[n]; return lambda u: (lambda y, t: ((u - .5) * w_ * .98 * cm, (y - t) * cm, (y + t) * cm))(c * (2 * u - 1) ** 2 - dn * max(0, math.sin(math.pi * u)) ** .6, .035 if dn else .02)
        mk = lambda f: {n: f(n) for n in MO if n != "rest"}; ca = k.decal("Cavity", cav("rest"), sk, 1, MC, "Mouth", .0007, 21, 7, mk(cav), uv_size=.03)
        for p in ca.data.polygons:
            for li in p.loop_indices: v = ca.data.loops[li].vertex_index; ca.data.uv_layers[0].data[li].uv = ((v % 21) / 20, (v // 21) / 6)
        L = [ca, k.decal("MLine", line("rest"), sk, 1, MC, "Line", .0011, 21, 2, mk(line)), k.decal("MLow", low("rest"), sk, 1, MC, "Line", .0010, 21, 2, mk(low))]
        for q in L: k.weight(q, w)
        return L
