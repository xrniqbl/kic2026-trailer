"""Tembusan kertas di adegan sebenarnya: semua kertas foto lawan rambut, wajah, badan, mantel, lengan. Tidak merender."""
import sys, os
root, act, step = sys.argv[sys.argv.index("--") + 1:][:3]
sys.path[:0] = [root + "/v5/scripts", root + "/v3/scripts", root + "/blender", root + "/v5/uji"]
import bpy, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
name = "kenangan" if act.startswith("kenangan") else act
sys.argv = ["x", "--", root, root + "/v5/uji/kosong", "320", "4", "1"] + ([act[-1]] if name == "kenangan" else []) + ["0", "0"]
mod = __import__(name)
mod.main()
import pisah
s = bpy.context.scene
get = lambda n: next(o for o in bpy.data.objects if o.type == "MESH" and (o.name == n or o.name.startswith(n + ".")))
P = {n: get(n) for n in ("Part1", "Part1_1", "Part2", "Part3")}
F3 = pisah.bagian(P["Part3"])
fin = {g.index for g in P["Part3"].vertex_groups if g.name.startswith(("Right_", "Left_"))}
jari = {v.index for v in P["Part3"].data.vertices if sum(g.weight for g in v.groups if g.group in fin) > .5}
F = {"rambut": ("Part1", None), "rambut2": ("Part1_1", None), "wajah": ("Part2", None), "badan": ("Part3", F3["badan"]), "mantel": ("Part3", F3["mantel"]), "sarung": ("Part3", F3["sarung"]),
     "lengan kanan": ("Part3", [f for f in F3["Right"] if not all(i in jari for i in f)]), "jari kanan": ("Part3", [f for f in F3["Right"] if all(i in jari for i in f)]), "lengan kiri": ("Part3", F3["Left"])}
F = {k: (n, f or [tuple(q.vertices) for q in P[n].data.polygons]) for k, (n, f) in F.items()}
K = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("kertas", "foto", "arus"))]
def mesh(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    p = [e.matrix_world @ v.co for v in me.vertices]; f = [tuple(q.vertices) for q in me.polygons]; e.to_mesh_clear(); return p, f
F0, N = mod.F0, mod.N; R = {}; dekat = {}
for q in range(0, N, int(step)):
    s.frame_set(F0 + q); X = {n: mesh(o)[0] for n, o in P.items()}
    T = {k: BVHTree.FromPolygons(X[n], f) for k, (n, f) in F.items()}
    c = sum(X["Part2"], V()) / len(X["Part2"])
    for o in K:
        if o.scale.x < .05 or (o.matrix_world.translation - c).length > 3: continue
        p, f = mesh(o); t = BVHTree.FromPolygons(p, f)
        for k in F:
            n = len(t.overlap(T[k]))
            if n: R.setdefault((o.name, k), []).append((q, n))
    if act == "tangkap" and q % 6 == 0:
        p, _ = mesh(bpy.data.objects["kertas_utama"])
        dekat[q] = min(min(T[k].find_nearest(x)[3] for k in ("rambut", "rambut2", "wajah")) for x in p)
print("KERTAS", act, "tiap", step, "frame,", len(K), "kertas")
for (o, k), v in sorted(R.items()): print("KERTAS %-14s x %-13s %d frame: %d-%d, terbanyak %d muka di %d" % (o, k, len(v), v[0][0], v[-1][0], *max((n, q) for q, n in v)))
if dekat: print("KERTAS jarak foto utama ke kepala (cm):", {q: round(d * 100, 1) for q, d in dekat.items() if q >= 48})
