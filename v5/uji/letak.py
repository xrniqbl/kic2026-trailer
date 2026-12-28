"""Letak tembusan mantel x sarung (dalam koordinat pose asli), dan muka kaki yang benar-benar keluar dari celana."""
import bpy, sys
sys.path[:0] = ["v5/scripts", "v3/scripts"]
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import pisah, musashi as M
hero, *T = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
with bpy.data.libraries.load(hero) as (a, b): b.collections = ["hero"]
s = bpy.context.scene; s.collection.children.link(b.collections[0])
o = next(x for x in b.collections[0].objects if x.name.split(".")[0] == "Part3")
F = pisah.bagian(o)
kaki = set()
for ids in M.islands(o):
    if max(o.data.vertices[i].co.z for i in ids) < .5: kaki |= set(ids)
K = [tuple(f.vertices) for f in o.data.polygons if f.vertices[0] in kaki]
g = {k.index: k.name for k in o.vertex_groups}
for t in T:
    s.frame_set(int(t)); X = pisah.titik(o); P = [V(x) for x in X]
    H = BVHTree.FromPolygons(P, F["mantel"]).overlap(BVHTree.FromPolygons(P, F["sarung"]))
    if H:
        A = {v for i, _ in H for v in F["mantel"][i]}; B = {v for _, j in H for v in F["sarung"][j]}
        r = lambda S: np.mean([o.data.vertices[v].co[:] for v in S], 0).round(2)
        w = {}
        for v in A:
            for q in o.data.vertices[v].groups: w[g[q.group]] = w.get(g[q.group], 0) + q.weight / len(A)
        print("LETAK", t, len(H), "mantel asli", r(A), "sarung asli", r(B), "bobot mantel", {k: round(x, 2) for k, x in sorted(w.items(), key=lambda q: -q[1])[:4]})
    C = BVHTree.FromPolygons(P, F["badan"]); n = 0; tot = 0
    for f in K:                                       # betis di atas ujung celana yang permukaannya terlihat dari luar
        c = sum((P[i] for i in f), V()) / 3
        if o.data.vertices[f[0]].co.z < .22: continue
        tot += 1; nr = (P[f[1]] - P[f[0]]).cross(P[f[2]] - P[f[0]]).normalized()
        if C.ray_cast(c + nr * .001, nr, 1.)[0] is None and C.ray_cast(c + nr * .001, V((nr.x, nr.y, 0)).normalized(), 1.)[0] is None: n += 1
    print("KAKI", t, "muka betis terlihat di luar celana", n, "/", tot)
