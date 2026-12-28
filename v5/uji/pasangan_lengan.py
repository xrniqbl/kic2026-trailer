"""Apakah lengan kanan asli bisa dipasangkan titik demi titik dengan lengan kiri lewat sambungan mukanya?"""
import bpy, sys
sys.path[:0] = ["v5/scripts", "v3/scripts"]
import numpy as np
import musashi as M
o = bpy.data.objects["Part3"]; me = o.data
mw = o.matrix_world.copy()
arm = {}
for ids in M.islands(o)[2:6]:
    q = [mw @ me.vertices[i].co for i in ids]
    if 500 < len(ids) < 600 and .8 < min(p.z for p in q) < .9: arm["L" if sum(p.x for p in q) > 0 else "R"] = ids
uv = {l.vertex_index: np.array(me.uv_layers[0].data[l.index].uv[:]) for l in me.loops}
F = {s: [tuple(f.vertices) for f in me.polygons if f.vertices[0] in set(arm[s])] for s in "LR"}
print("LENGAN muka", len(F["L"]), len(F["R"]), "sudut", {s: sorted({len(f) for f in F[s]}) for s in "LR"})
def comps(faces):
    p = {}
    def root(i):
        p.setdefault(i, i)
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    for f in faces:
        for a in f[1:]: p[root(a)] = root(f[0])
    g = {}
    for f in faces: g.setdefault(root(f[0]), []).append(f)
    return sorted(g.values(), key=len, reverse=True)
CL, CR = comps(F["L"]), comps(F["R"])
print("LENGAN potongan kiri", [(len(c), len({v for f in c for v in f})) for c in CL])
print("LENGAN potongan kanan", [(len(c), len({v for f in c for v in f})) for c in CR])
E = lambda fs: {tuple(sorted((f[i], f[(i + 1) % len(f)]))): None for f in fs for i in range(len(f))}
print("LENGAN tepi", len(E(F["L"])), len(E(F["R"])))
for c, d in zip(CL, CR):
    a, b = (np.array([uv[v] for v in {v for f in x for v in f}]) for x in (c, d))
    print("LENGAN uv kiri", a.min(0).round(3), a.max(0).round(3), "kanan", b.min(0).round(3), b.max(0).round(3))
