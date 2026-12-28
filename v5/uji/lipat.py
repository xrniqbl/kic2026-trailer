"""Tinggi ujung lengan baju di sekitar kedua lengan, dan jumlah muka betis terlihat pada pose asli."""
import sys, bpy
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import musashi as M
o = bpy.data.objects["Part3"]; m = o.matrix_world; P = [m @ v.co for v in o.data.vertices]
isl = M.islands(o); b = set(isl[0]); T = [tuple(f.vertices) for f in o.data.polygons if f.vertices[0] in b]
for S, s in (("Left", 1), ("Right", -1)):
    k = "L" if s > 0 else "R"
    q = sorted(P[i].z for i in isl[0] if P[i].x * s > .19 and 1.02 < P[i].z < 1.35 and M.seg(P[i], M.J[k + "arm"], M.J[k + "elb"]) < .14)
    print("LIPAT", S, [round(q[int(len(q) * x)], 3) for x in (0, .05, .1, .25, .5)])
C = BVHTree.FromPolygons(P, T); kaki = set()
for ids in isl:
    if max(P[i].z for i in ids) < .5: kaki |= set(ids)
n = t = 0
for f in o.data.polygons:
    f = f.vertices
    if f[0] not in kaki or P[f[0]].z < .22: continue
    t += 1; c = sum((P[i] for i in f), V()) / len(f); nr = (P[f[1]] - P[f[0]]).cross(P[f[2]] - P[f[0]]).normalized()
    if C.ray_cast(c + nr * .001, nr, 1.)[0] is None and C.ray_cast(c + nr * .001, V((nr.x, nr.y, 0)).normalized(), 1.)[0] is None: n += 1
print("BETIS pose asli terlihat", n, "/", t)
