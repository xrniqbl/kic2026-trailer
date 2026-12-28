"""Kemulusan gerak Garuda di stage pada 60 fps: badan, tulang, puntiran bulu juntai, dan bagian yang diam. Tanpa render."""
import sys
sys.path.insert(0, "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts")
import bpy
import numpy as np
import garuda as GA
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
rig, o, d = GA.bangun(); GA.gerakkan(rig, d, 1)
s = bpy.context.scene
B = [b.name for b in rig.pose.bones]; n = 810
T, P, Q = np.empty((n, len(B), 4)), np.empty((n, 3)), np.empty((n, 4))
for i in range(n):
    f = 1 + i * .4; s.frame_set(int(f), subframe=f % 1)
    m = rig.matrix_world; P[i], Q[i] = m.translation, m.to_quaternion()
    for j, b in enumerate(rig.pose.bones): T[i, j] = b.matrix_basis.to_quaternion()
sud = lambda a, b: np.degrees(2 * np.arccos(np.clip(np.abs((a * b).sum(-1)), 0, 1)))
det = np.arange(n) / 60
a = np.linalg.norm(np.diff(P, 2, axis=0), axis=1); print("JALUR median", np.median(a).round(5), "maks", a.max().round(4), "di", det[a.argmax()].round(2))
r = sud(Q[1:], Q[:-1]); k = np.abs(np.diff(r)); print("PUTAR maks", r.max().round(2), "di", det[r.argmax()].round(2), "sentak", k.max().round(3), "di", det[k.argmax()].round(2))
w = sud(T[1:], T[:-1]); a = np.abs(np.diff(w, axis=0)); z = a.max(0)
for j in np.argsort(z)[::-1][:8]: print("TULANG", B[j], z[j].round(2), "di", det[a[:, j].argmax()].round(2), "laju", w[:, j].max().round(2))
print("PUNTIR", [round(max(float(sud(T[:, B.index(f"juntai{q}_{x}")], T[:, B.index(f"juntai{q}_{x+1}")]).max()) for x in range(1, 8)), 1) for q in range(5)])
for m in ("kepala", "atasR", "badan", "jambul"): print("GERAK", m, "sesudah TIBA", w[det[1:] > GA.TIBA + 1.5, B.index(m)].mean().round(3))
print("JARAK KEPALA laju", [w[int(x * 60):int(x * 60 + 60), B.index("kepala")].mean().round(2) for x in range(13)])
