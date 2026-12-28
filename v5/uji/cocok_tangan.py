"""Apakah lengan kiri dan kanan punya susunan titik yang sama? Bandingkan urutan titik, muka, UV, dan bentuk tangannya."""
import bpy, sys
sys.path[:0] = ["v5/scripts", "v3/scripts"]
import numpy as np
from mathutils import Vector as V
import musashi as M
rig, parts = M.build(); o = bpy.data.objects["Part3"]; me = o.data
A = {}
for ids in M.islands(o)[2:6]:
    q = [me.vertices[i].co for i in ids]
    if 500 < len(ids) < 600 and .8 < min(p.z for p in q) < .9: A["L" if sum(p.x for p in q) > 0 else "R"] = sorted(ids)
L, R = A["L"], A["R"]
print("COCOK jumlah", len(L), len(R), "rentang", L[0], L[-1], R[0], R[-1])
iL, iR = {v: k for k, v in enumerate(L)}, {v: k for k, v in enumerate(R)}
fL = [tuple(iL[v] for v in f.vertices) for f in me.polygons if f.vertices[0] in iL]
fR = [tuple(iR[v] for v in f.vertices) for f in me.polygons if f.vertices[0] in iR]
print("COCOK muka urutan sama", fL == fR, "| himpunan sama", {frozenset(f) for f in fL} == {frozenset(f) for f in fR}, "| terbalik", sum(a == b[::-1] or set(a) == set(b) for a, b in zip(fL, fR)), "/", len(fL))
uv = me.uv_layers[0].data
def U(idx, side): 
    d = {}
    for f in me.polygons:
        if f.vertices[0] in idx:
            for v, l in zip(f.vertices, f.loop_indices): d[idx[v]] = uv[l].uv.copy()
    return d
a, b = U(iL, 0), U(iR, 0)
print("COCOK selisih UV rata", sum((a[k] - b[k]).length for k in a if k in b) / len(a))
# pasangan lewat UV bila urutan berbeda
from mathutils.kdtree import KDTree
kd = KDTree(len(a))
for k, v in a.items(): kd.insert((v.x, v.y, 0), k)
kd.balance(); d = [kd.find((v.x, v.y, 0))[2] for v in b.values()]
print("COCOK pasangan UV terdekat maks", max(d), "rata", sum(d) / len(d))
# jarak antar titik di telapak: apakah bentuknya cermin
X = np.array([me.vertices[i].co[:] for i in L]); Y = np.array([me.vertices[i].co[:] for i in R])
r = np.random.default_rng(1).integers(0, len(L), (4000, 2))
e = abs(np.linalg.norm(X[r[:, 0]] - X[r[:, 1]], axis=1) - np.linalg.norm(Y[r[:, 0]] - Y[r[:, 1]], axis=1))
print("COCOK selisih jarak pasangan (urutan sama) rata %.4f maks %.4f m" % (e.mean(), e.max()))
