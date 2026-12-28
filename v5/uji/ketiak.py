"""Cari tinggi ketiak: di bawahnya lengan baju dan badan baju adalah dua potongan mesh yang terpisah. Juga letak sabuk dan kain pinggul."""
import sys, bpy
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V
import musashi as M
o = bpy.data.objects["Part3"]; m = o.matrix_world; P = [m @ v.co for v in o.data.vertices]
isl = M.islands(o); b = set(isl[0])
key = {}; ids = {}
for i in b: ids[i] = key.setdefault(tuple(round(x, 4) for x in P[i]), i)
T = [[ids[i] for i in f.vertices] for f in o.data.polygons if f.vertices[0] in b]
def bagian(z):
    p = {}
    def r(i):
        while p.setdefault(i, i) != i: i = p[i]
        return i
    for f in T:
        if all(P[i].z < z for i in f):
            for i in f[1:]: p[r(i)] = r(f[0])
    g = {}
    for i in list(p): g.setdefault(r(i), []).append(i)
    return sorted(g.values(), key=len, reverse=True)
for z in (1.14, 1.16, 1.18, 1.20, 1.22, 1.24, 1.26, 1.28, 1.30, 1.32):
    print("KETIAK", z, [(len(q), "x %.2f..%.2f z %.2f..%.2f" % (min(P[i].x for i in q), max(P[i].x for i in q), min(P[i].z for i in q), max(P[i].z for i in q))) for q in bagian(z) if len(q) > 12][:7])
for z in (.86, .90, .94, .98, 1.0, 1.02, 1.04, 1.06, 1.08, 1.12, 1.16):
    q = [P[i] for i in b if abs(P[i].z - z) < .012 and P[i].x < .19]
    if q: print("LEBAR", z, len(q), "x %.3f..%.3f y %.3f..%.3f" % (min(p.x for p in q), max(p.x for p in q), min(p.y for p in q), max(p.y for p in q)))
