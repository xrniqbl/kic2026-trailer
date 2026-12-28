"""Bangun geometri Garuda dari sumber v5k dan ukur mata serta paruh. Hanya menghitung, tanpa render.

Ikut meniru pembesaran kepala 34% seperti di garuda.bangun, supaya angka yang keluar sama dengan mesh akhir.
"""
import collections
import math
import sys

import numpy as np
from mathutils import Vector as V

R = "C:/Users/Iqbal/Documents/kic2026-trailer"
sys.path[:0] = [R + "/v5/" + (__import__("os").environ.get("SUMBER") or "cycles_v5k")]
import garuda as g

J, d = g.bangun(geometri=True)
P = np.array(J.v, "f")
M = np.array(J.mat, "i")
# bahan: 0 bulu, 1 kulit, 2 paruh, 3 iris, 4 ekor, 5 perunggu
MI = np.zeros(len(P), "i")
for f_, m_ in zip(J.f, J.mat):
    MI[list(f_)] = m_
nama = np.array(["Bulu", "Kulit", "Paruh", "Iris", "Ekor", "Perunggu"])[MI]
kepala = P[:, 1] > 1.30
print("titik kepala", kepala.sum())


def ukur(tag):
    for n in ("Paruh", "Iris"):
        q = P[(nama == n) & kepala]
        if not len(q):
            print(f"  {n}: TIDAK ADA")
            continue
        ptp = q.max(0) - q.min(0)
        print(f"  {n:5s} n={len(q):4d} x {q[:,0].min():+.3f}..{q[:,0].max():+.3f} y {q[:,1].min():.3f}..{q[:,1].max():.3f} z {q[:,2].min():.3f}..{q[:,2].max():.3f}  (ptp {ptp[0]:.3f} {ptp[1]:.3f} {ptp[2]:.3f})")
    iris = P[(nama == "Iris") & (P[:, 0] > 0)]
    if len(iris):
        c = iris.mean(0)
        print(f"  iris kanan pusat {np.round(c,3)}  lebar x {iris[:,0].max()-iris[:,0].min():.3f}")


ukur("SEBELUM pembesaran kepala")
# tiru pembesaran kepala 34% + turun 8,3 cm dari garuda.bangun
pusat, turun = V((0, 1.13, .34)), V((0, -.18, -.083))
bobot = collections.defaultdict(float)
for i, w in enumerate(J.bobot):
    k = sum(b for n, b in w if n in ("kepala", "jambul"))
    l2 = sum(b for n, b in w if n == "leher2")
    if k or l2:
        P[i] = np.array(pusat + (V(P[i]) - pusat) * (1 + .34 * k + .10 * l2) + turun * (k + .55 * l2))
ukur("SESUDAH pembesaran kepala")

# berapa banyak iris terlihat dari arah depan? tiru uji coba_mata
from mathutils.bvhtree import BVHTree
t = BVHTree.FromPolygons([V(p) for p in P], [tuple(f) for f in J.f])
for sx in (1, -1):
    Q = P[(nama == "Iris") & (P[:, 0] * sx > 0) & (P[:, 1] > 1.3)]
    c = Q.mean(0)
    n = 0
    for p in Q[::3]:
        dd = V(p) - V(c)
        if dd.length < 1e-4:
            n += 1
            continue
        dd.normalize()
        a, _, hit, _ = t.ray_cast(V(p) + dd * .06, dd, .5)
        n += a is None
    print(f"MATA sx={sx}: {n}/{len(Q[::3])} arah terbuka ({100*n/max(1,len(Q[::3])):.0f}%)")
print("poligon", len(J.f), "| titik", len(J.v))
