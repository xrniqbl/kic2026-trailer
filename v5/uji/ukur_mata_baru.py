"""Ukur mesh akhir dan periksa garis pandang dari kedua pupil, tanpa render."""
import os
from pathlib import Path
import sys

import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

sumber = os.environ.get("SUMBER") or "cycles_v5k"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / sumber))
import garuda as g

J, d = g.bangun(geometri=True)
P = np.array(J.v, "f")
assert len(P) == len(J.uv) == len(J.bobot) == len(J.sifat)
assert len(J.mat) == len(J.f)
assert np.isfinite(P).all()
assert all(abs(sum(w for _, w in baris) - 1.) < 1e-5 for baris in J.bobot)
assert all(n in d["tulang"] for baris in J.bobot for n, _ in baris)
# bahan: 0 bulu, 1 kulit, 2 paruh, 3 iris, 4 ekor, 5 perunggu
MI = np.zeros(len(P), "i")
for f_, m_ in zip(J.f, J.mat):
    MI[list(f_)] = m_
nama = np.array(["Bulu", "Kulit", "Paruh", "Iris", "Ekor", "Perunggu"])[MI]
kepala = P[:, 1] > 1.30
print("titik kepala", kepala.sum())


def ukur():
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


# bangun(geometri=True) sudah menerapkan pembesaran kepala dan perpindahan leher.
ukur()
bvh = BVHTree.FromPolygons(J.v, J.f)
radius = np.asarray(J.sifat)[:, 0]
for sx in (1, -1):
    mata = (MI == 3) & (P[:, 0]*sx > 0)
    pupil = P[mata & (radius < .37)]
    assert len(pupil) > 0
    for sudut, arah in (("depan", (0, 1, 0)), ("serong", (sx, 1, 0)), ("samping", (sx, 0, 0))):
        arah = V(arah).normalized()
        # Mulai tepat di atas permukaan. Abaikan hanya kornea itu sendiri.
        n = sum(bvh.ray_cast(V(p) + arah*.0001, arah, 1.)[0] is None for p in pupil)
        print(f"{sumber} mata {sx:+d} dari {sudut}: {n}/{len(pupil)} titik pupil terlihat")
        if sudut == "serong":
            assert n > .90*len(pupil), "Pupil tertutup dari arah tatapan"
print("poligon", len(J.f), "| titik", len(J.v), "| tulang", len(d["tulang"]))
