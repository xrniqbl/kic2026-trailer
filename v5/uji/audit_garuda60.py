"""Kemulusan gerak Garuda pada langkah 60 fps, sambungan bulu juntai, dan apakah burung masih hidup sesudah mendarat. Tanpa render. Pakai: -- <langkah frame>"""
import sys
import bpy
import numpy as np
from mathutils import Vector as V

s = bpy.context.scene
L = float(sys.argv[-1])
rig = bpy.data.objects["Garuda_Rig"]
B = [b.name for b in rig.pose.bones]
K = np.array([b.head_local[:] for b in rig.data.bones])
n = int(503.2 / L)
P, Q, T, C = np.empty((n, 3)), np.empty((n, 4)), np.empty((n, len(B), 4)), np.empty((n, 7))
O = np.empty((n, len(B), 3))
for i in range(n):
    f = 1 + i * L
    s.frame_set(int(f), subframe=f % 1)
    m = rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world
    P[i], Q[i] = m.translation, m.to_quaternion()
    C[i] = (*s.camera.matrix_world.translation, *s.camera.matrix_world.to_quaternion())
    for j, b in enumerate(rig.pose.bones):
        T[i, j], O[i, j] = b.rotation_quaternion, b.location
sud = lambda a, b: np.degrees(2 * np.arccos(np.clip(np.abs((a * b).sum(-1)), 0, 1)))
F = 1 + np.arange(n) * L
def lap(nama, a, k=5):
    a = a.copy()
    for p in (83, 347): a[np.abs(F[1:len(a) + 1] - p) < 1.3] = 0
    j = np.argsort(a)[::-1][:k]
    print(nama, "median", round(float(np.median(a)), 4), "terbesar", [(round(float(F[x + 1]), 1), round(float(a[x]), 3)) for x in j])
print("LANGKAH", L, "gambar", n)
lap("JALUR m/gbr2", np.linalg.norm(np.diff(P, 2, axis=0), axis=1))
lap("PUTAR BADAN der/gbr", sud(Q[1:], Q[:-1]))
lap("PUTAR BADAN der/gbr2", np.abs(np.diff(sud(Q[1:], Q[:-1]))))
lap("KAMERA m/gbr2", np.linalg.norm(np.diff(C[:, :3], 2, axis=0), axis=1))
lap("KAMERA der/gbr2", np.abs(np.diff(sud(C[1:, 3:], C[:-1, 3:]))))
w = sud(T[1:], T[:-1]); a = np.abs(np.diff(w, axis=0)); z = a.max(0)
for j in np.argsort(z)[::-1][:8]: print("TULANG", B[j], round(float(z[j]), 2), "di", round(float(F[a[:, j].argmax() + 1]), 1), "laju maks", round(float(w[:, j].max()), 2))
tw = [max(float(sud(T[:, B.index(f"juntai{k}_{r}")], T[:, B.index(f"juntai{k}_{r+1}")]).max()) for r in range(1, 8)) for k in range(5) if f"juntai{k}_8" in B]
print("PUNTIR JUNTAI antar ruas maks", [round(x, 1) for x in tw])
print("DIAM TOTAL", int(((w.max(1) < .004) & (np.abs(np.diff(O, axis=0)).max((1, 2)) < 1e-5)).sum()), "gambar")
for m in ("kepala", "atasR", "juntai2_5", "badan"):
    j = B.index(m); print("GERAK", m, "sesudah 450:", round(float(w[F[1:] > 450, j].mean()), 3), "der/gbr", "naik turun", round(float(np.ptp(O[F > 450, j, 2])), 4))
# cakar terhadap atap: titik terendah kaki
g = bpy.data.objects["Garuda"]
atap = bpy.data.objects["Senayan atap membran"]
kaki = [v.index for v in g.data.vertices if any(g.vertex_groups[q.group].name.startswith("kaki") and q.weight > .5 for q in v.groups)]
from mathutils.bvhtree import BVHTree
for f in (405, 409, 413, 418, 430, 460, 490, 503):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    e = g.evaluated_get(dg); X = [e.matrix_world @ e.data.vertices[i].co for i in kaki[::3]]
    A = atap.evaluated_get(dg).matrix_world.inverted()
    p = min(X, key=lambda v: v.z); ok, c, nn, _ = atap.ray_cast(A @ (p + V((0, 0, 5))), A.to_3x3() @ V((0, 0, -1)))
    print("CAKAR", f, "tinggi di atas atap", round(p.z - (atap.matrix_world @ c).z, 3) if ok else "di luar atap")
