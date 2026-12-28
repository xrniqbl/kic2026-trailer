"""Proyeksi orto kepala Garuda ke gambar 2D: mata, paruh, dan bulu penutup. Hanya membaca; tidak mengubah scene."""
import sys

import bpy
import numpy as np
from mathutils import Vector as V

bpy.ops.wm.open_mainfile(filepath="C:/Users/Iqbal/Documents/kic2026-trailer/v5/hasil/v5l/Garuda-v5l.blend", use_scripts=False)
o = bpy.data.objects["Garuda"]
me = o.data
nama = [m.name for m in me.materials]
co = np.array([v.co[:] for v in me.vertices])
mat = np.zeros(len(co), "i")
for p in me.polygons:
    mat[list(p.vertices)] = p.material_index
matn = np.array(nama)[mat]

kepala = co[:, 1] > 1.30
print("titik kepala", kepala.sum())
for n in ("Iris", "Paruh", "Kulit", "Bulu"):
    m = (matn == n) & kepala
    if m.any():
        q = co[m]
        print(f"{n:6s} n={m.sum():6d} x {q[:,0].min():+.3f}..{q[:,0].max():+.3f}  y {q[:,1].min():.3f}..{q[:,1].max():.3f}  z {q[:,2].min():.3f}..{q[:,2].max():.3f}")

W, H = 900, 620
img = np.ones((H, W, 3), "f") * .06
warna = {"Bulu": (1.0, .62, .22), "Kulit": (.62, .30, .10), "Paruh": (1.0, .92, .55), "Iris": (0.0, .95, 1.0), "Perunggu": (.8, .8, .8), "Ekor": (.4, .4, .4)}
# proyeksi sisi kanan: sumbu gambar = (y, z)
ys, zs = 1.24, .28
sk = min((W - 40) / .60, (H - 40) / .40)
for i in np.argsort(co[:, 0])[::-1]:                     # yang x-nya paling besar digambar terakhir
    if co[i, 1] < ys or abs(co[i, 1] - ys) > .60:
        continue
    px = int(W / 2 + (co[i, 1] - (ys + .30)) * sk)
    py = int(H / 2 - (co[i, 2] - zs) * sk)
    if 0 <= px < W and 0 <= py < H:
        img[py, px] = warna.get(matn[i], (.5, .5, .5))
np.save("C:/Users/Iqbal/Documents/kic2026-trailer/v5/uji/peta_kepala.npy", img[::-1])
print("SIMPAN peta_kepala.npy")
