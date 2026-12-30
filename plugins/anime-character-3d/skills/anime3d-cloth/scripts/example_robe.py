#!/usr/bin/env python3
"""Smallest complete outfit with the cloth kit: top with set-in armholes, wide sleeves, belt, pleated skirt, sheer shawl. Copy its structure, not its looks.

  python3 example_robe.py OUT.blend     about 10 seconds with a 1024 px atlas
"""
import math, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "..", "..", "anime3d-modeling", "scripts")]
import bpy, numpy as np
import anime3d_kit as k, cloth_kit as ck, cloth_paint as cp
from mathutils.bvhtree import BVHTree
A = np.array; out = os.path.abspath(sys.argv[1]); k.reset(); W = ck.Wardrobe(k, os.path.splitext(out)[0] + "_textures")
GREEN = dict(base=[(0, "4f8a78"), (1, "3f7466")], tint="a5a6d8", fold_paint=dict(dark="24504c", light="a6dcc4", ink="173a38", k=.9, line=.5, glow=.3), ao=dict(col="1d4442", k=.6))
CREAM = dict(base="fbf6ec", tint="cfc9e4", fold_paint=dict(dark="c3b2c8", ink="8d7ba0", k=1.0, line=.5, glow=.3), ao=dict(col="a898bc", k=.6))
# 1. surfaces: rows of points on the body, in metres
# left half of the top, one pattern from the front waist over the shoulder to the back waist. First column = middle of the body, last = side seam and armhole
TOP = [[(-.002, -.108, 1.10), (.055, -.102, 1.10), (.098, -.066, 1.10), (.114, .000, 1.10)], [(-.002, -.130, 1.19), (.060, -.128, 1.19), (.110, -.080, 1.18), (.134, .008, 1.17)], [(-.002, -.112, 1.27), (.070, -.108, 1.27), (.128, -.074, 1.245), (.160, -.040, 1.195)],
       [(.030, -.060, 1.340), (.080, -.052, 1.325), (.135, -.036, 1.290), (.182, -.018, 1.230)], [(.050, .010, 1.365), (.090, .010, 1.342), (.140, .010, 1.300), (.188, .010, 1.240)], [(.030, .062, 1.350), (.080, .062, 1.322), (.134, .054, 1.280), (.180, .036, 1.228)],
       [(-.002, .092, 1.27), (.070, .092, 1.255), (.126, .072, 1.225), (.158, .050, 1.190)], [(-.002, .092, 1.18), (.060, .090, 1.18), (.108, .064, 1.18), (.134, .008, 1.17)], [(-.002, .080, 1.10), (.055, .076, 1.10), (.096, .046, 1.10), (.114, .000, 1.10)]]
LEN = np.linalg.norm(np.diff(A(TOP)[:, 1], axis=0), axis=1); TV = np.r_[0, np.cumsum(LEN)] / LEN.sum(); TL = float(LEN.sum() * 100); top = ck.net(TOP, vat=TV)       # rows spaced by real length, or the painting stretches
skirt = ck.rings([(0, 0, 1.10, .118, .108, .092), (0, 0, .95, .150, .140, .130), (0, 0, .55, .225, .215, .205)])
hole = lambda u: top(np.ones(len(u)), np.interp(u, [0, .25, .5, .75, 1], TV[[7, 6, 4, 2, 1]]))       # armhole = last column of the top: lowest point, back, shoulder, front, lowest point
sleeve = ck.sleeve([((.192, .010, 1.235), (.126, .012, 1.14), .052), ((.232, .010, 1.15), (.140, .022, 1.03), .054), ((.285, .0, 1.03), (.205, .040, .84), .045), ((.335, -.02, .88), (.245, .055, .72), .035)], hole, open_=.03)
# 2. folds: one height field in cm per piece. It moves the mesh, bends the normals and is painted
edges = np.linspace(0, 130, 15); f_skirt = lambda X, Y: cp.pleats(X, Y, edges, 1.3, 0, 30, [0] * 14)
f_top = lambda X, Y: sum(cp.pull(X, y, [(21, 9), (16, 12.5), (9, 14.5)], [.9, 1.9], .4) + cp.gather(X, y, 3.4, 5, 21, 5, .15, 3) for y in (Y, TL - Y)); f_sleeve = lambda X, Y: (cp.pull(X, Y, [(30, 8), (24, 18), (16, 30)], [1.1, 2.6], .8) + cp.pull(X, Y, [(18, 10), (11, 20), (4, 32)], [1.1, 2.6], .7)) * np.clip((Y - 1) / 4, 0, 1)
# 3. pieces: size in cm decides the share of the atlas
us = np.unique(np.r_[0, (edges[1:-1, None] + [-.16, .16]).ravel(), (edges[1:] + edges[:-1]) / 2, 130]) / 130
W.piece("Skirt", skirt, (130, 57), us=us, nv=12, folds=f_skirt, soft=(.25, 2), closed=True, inner=(.8, 1), lining="2c5a50", paint=lambda T: T.hem("b", 1.0), **GREEN)
for n, m in (("TopL", 1), ("TopR", -1)): W.piece(n, (lambda U, V, m=m: top(U, V) * A((m, 1., 1.))), (21, TL), 14, 28, folds=f_top, paint=lambda T: T.hem("lr", .5), **CREAM)
for n, m, like in (("SleeveL", 1, None), ("SleeveR", -1, "SleeveL")): W.piece(n, (lambda U, V, m=m: sleeve(U, V) * A((m, 1., 1.))), (40, 50), 26, 22, folds=f_sleeve, closed=True, inner=(.5, 1), lining="d9cfe0", paint=lambda T: T.band("bottom", 1.6, "4f8a78"), like=like, **CREAM)
W.piece("Belt", ck.rings([(0, .000, 1.128, .134, .137, .108), (0, .000, 1.078, .134, .137, .110)]), (76, 5), 40, 4, closed=True, base="b8573f", tint="b59ccb", fold_paint=None, paint=lambda T: T.branch([(4, 4), (14, 2.5), (26, 1.5)], 6, 2.2, twigs=2, a=.8).hem("tb", .3))
mat = W.finish(int(os.environ.get("ATLAS", 1024)), samples=12); [k.outline(W.P[n]["o"], .0011) for n in W.order]
# 4. a sheer shawl in its own wardrobe, because transparency needs its own material
V, F = [], []
for n in W.order: b = len(V); V += [v.co.copy() for v in W.P[n]["o"].data.vertices]; F += [[b + i for i in p.vertices] for p in W.P[n]["o"].data.polygons]
edge = [(x, -.075 + 5 * x * x, 1.352 - 2.2 * x * x) for x in np.linspace(-.075, .075, 25)]; S = ck.Wardrobe(k, W.folder, "Shawl")
S.piece("Shawl", ck.drape(edge, BVHTree.FromPolygons(V, F), 1.16, gap=.009, flare=1.25), (22, 22), 24, 18, folds=lambda X, Y: cp.hang(X, Y, 22, 5, .3, 2, 20, 7), base="4a5670", fold_paint=dict(dark="26304a", light="93a3c4", k=.8), ao=None, paint=lambda T: T.hem("lrb", .3)); S.finish(512, samples=1, alpha=.8, rim=0)
bpy.ops.wm.save_as_mainfile(filepath=out); print("SAVED", out, sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons), "triangles")
