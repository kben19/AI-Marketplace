"""Cut-out metal ornaments (butterfly wings, combs, crests, tsuba) for anime characters. Import after anime3d_kit.

  plate(name, outline, holes, frame, mat, thick, bevel)     flat plate with holes, both sides and rounded edges
  wing(ribs, base, rim, rib_w, split, inner)                outline and holes of a wing: a fan of cells between ribs
  smooth(points, n)                                         rounded corners (Chaikin), keeps the shape

frame = (origin, right, up): flat (x, y) in cm becomes origin + right*x + up*y, in metres. bend(x, y) -> cm out of the plane.
"""
import math
import bpy, numpy as np
A = np.array
def smooth(p, n=2):
    p = A(p, float)
    for _ in range(n): q = np.roll(p, -1, 0); p = np.stack([.75 * p + .25 * q, .25 * p + .75 * q], 1).reshape(-1, 2)
    return p
def wing(ribs, base=(0, 0), rim=.16, rib_w=.13, split=(.55,), inner=.16, skip=(), soft=1, bulge=1.0):
    """ribs: [(angle degrees, length cm), ...] in order. The edge bulges between ribs. bulge below 1 gives a scalloped edge. split: places along the rib where a cross vein closes a cell.
    Returns (outline, holes), both lists of (x, y) in cm."""
    b = A(base, float); a = np.radians([r[0] for r in ribs]); l = A([r[1] for r in ribs], float); d = lambda t: A((math.cos(t), math.sin(t))); n = len(ribs); edge = []
    for i in range(n - 1): edge += [b + d(a[i]) * l[i], b + d(a[i] * .5 + a[i + 1] * .5) * (l[i] + l[i + 1]) / 2 * bulge]
    out = [b - d((a[0] + a[-1]) / 2) * .10] + [b + d(a[0]) * l[0] * .45] + edge + [b + d(a[-1]) * l[-1], b + d(a[-1]) * l[-1] * .45]; holes = []
    for i in range(n - 1):
        cuts = [inner, *split, 1.0]; am = (a[i] + a[i + 1]) / 2
        for j in range(len(cuts) - 1):
            if (i, j) in skip: continue
            P = []
            for side, L, s in ((a[i], l[i], 1), (a[i + 1], l[i + 1], -1)):
                r0, r1 = cuts[j] * L + rib_w * .6, cuts[j + 1] * L - (rim if j == len(cuts) - 2 else rib_w * .6); nrm = d(side + math.pi / 2 * (1 if (am - side) > 0 else -1)); P.append([b + d(side) * r + nrm * rib_w * .55 for r in np.linspace(r0, r1, 3)])
            mid = lambda f, L_: b + d(am) * (f * (l[i] + l[i + 1]) / 2 + L_); top = mid(cuts[j + 1], -(rim if j == len(cuts) - 2 else rib_w * .6)) ; low = mid(cuts[j], rib_w * .6); q = P[0] + [top] + P[1][::-1] + [low]
            if np.linalg.norm(P[0][0] - P[1][0]) > rib_w * .5: holes.append(smooth(q, soft))
    return smooth(out, soft), holes
def plate(name, outline, holes, frame, mat, thick=.06, bevel=.03, bend=None, res=0, uv_size=22.0, group="Accessories"):
    """thick and bevel in cm. Returns a mesh object with flat UVs and smooth, bevel-weighted normals."""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = max(thick / 2 - bevel, 0); c.bevel_depth = bevel; c.bevel_resolution = res; c.offset = -bevel
    for p in [outline, *holes]:
        s = c.splines.new("POLY"); s.points.add(len(p) - 1); s.use_cyclic_u = True
        for q, v in zip(s.points, p): q.co = (float(v[0]), float(v[1]), 0, 1)
    t = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(t); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); bpy.data.curves.remove(c)
    o0, r, u = (A(x, float) for x in frame); r /= np.linalg.norm(r); u = u - r * (u @ r); u /= np.linalg.norm(u); w = np.cross(r, u)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(me); bm.free(); flat = [(v.co.x / uv_size + .5, v.co.y / uv_size + .5) for v in me.vertices]
    for v in me.vertices: x, y, z = v.co; v.co = o0 + (r * x + u * y + w * (z + (bend(x, y) if bend else 0))) * .01
    # the picture lies flat on the plate: (0, 0) of the drawing is the middle of the picture
    l = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap"); [setattr(l.data[c.index], "uv", flat[c.vertex_index]) for c in me.loops]; l.name = "UVMap"
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.clear(); me.materials.append(bpy.data.materials[mat]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(50)); me.uv_layers.new(name="UVMap") if not me.uv_layers else None; o["group"] = group; return o
