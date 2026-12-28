"""Jarak baju di bawah lambang dada kanan pada pose asli, dan bobot kedua lapis di sana."""
import sys, bpy
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import musashi as M
hero = sys.argv[sys.argv.index("--") + 1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
with bpy.data.libraries.load(hero) as (a, b): b.collections = ["hero"]
s = bpy.context.scene; s.collection.children.link(b.collections[0])
o = next(x for x in b.collections[0].objects if x.name.split(".")[0] == "Part3")
nama = {g.index: g.name for g in o.vertex_groups}; P = [v.co.copy() for v in o.data.vertices]
isl = M.islands(o); A, B = set(isl[0]), set(isl[1])
T = lambda S: [tuple(f.vertices) for f in o.data.polygons if f.vertices[0] in S]
baju = BVHTree.FromPolygons(P, T(A))
w = lambda i: {nama[g.group]: round(g.weight, 2) for g in o.data.vertices[i].groups if g.weight > .03}
import pisah
def lap(t):
    X = [V(p) for p in pisah.titik(o)] if t else P
    C = BVHTree.FromPolygons(X, T(A)); return X, C
Q = [i for i in B if P[i].x < -.08 and P[i].x > -.24 and 1.22 < P[i].z < 1.38 and P[i].y < 0]
D = sorted((baju.find_nearest(P[i])[3], i) for i in Q)
print("LAMBANG titik", len(Q), "jarak baju asli mm", [round(d * 1000, 1) for d, _ in D[:12]])
for t in (0, 60, 140, 200):
    if t: s.frame_set(t)
    X, C = lap(t); n = 0; m = []
    for i in Q:
        h, nr, _, d = C.find_nearest(X[i]); k = (X[i] - h).dot(nr); m.append(k * 1000); n += k < 0
    print("LAMBANG frame", t, "titik mantel di balik baju", n, "/", len(Q), "terdalam mm", round(min(m), 1))
for d, i in D[:6]: print("LAMBANG", tuple(round(x, 3) for x in P[i]), "jarak mm", round(d * 1000, 1), w(i))
