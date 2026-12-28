"""Potret kepala Garuda: rasterisasi z-buffer sendiri, tanpa render. Menyimpan dua sudut pandang.

Dipakai untuk memeriksa bentuk paruh, mata, dan bulu penutup dari dekat.
"""
import bpy
import numpy as np
from mathutils import Vector as V

R = "C:/Users/Iqbal/Documents/kic2026-trailer/"
bpy.ops.wm.open_mainfile(filepath=R + "v5/hasil/v5l/Garuda-v5l.blend", use_scripts=False)
o = bpy.data.objects["Garuda"]
me = o.data
nama = [m.name for m in me.materials]
co = np.array([v.co[:] for v in me.vertices], "f")
tri, mat = [], []
for p in me.polygons:
    vs = list(p.vertices)
    for k in range(1, len(vs) - 1):
        tri.append((vs[0], vs[k], vs[k + 1]))
        mat.append(p.material_index)
tri, mat = np.array(tri, "i"), np.array(mat, "i")
pusat = co[tri].mean(1)
pakai = pusat[:, 1] > 1.28
tri, mat = tri[pakai], mat[pakai]
print("SEGI TIGA KEPALA", len(tri))

WARNA = {"Bulu": (1.00, .55, .16), "Kulit": (.55, .26, .09), "Paruh": (1.00, .88, .48), "Iris": (.10, .85, 1.00), "Perunggu": (.72, .72, .78), "Ekor": (.45, .28, .12)}


def potret(arah, up, fokus_yz, sisi_yz, piksel=(760, 700)):
    """Rasterisasi orto. arah = dari kamera ke objek. fokus_yz = pusat bingkai, sisi_yz = tinggi bingkai (meter)."""
    a = V(arah).normalized()
    u = (V(up) - a * V(up).dot(a)).normalized()
    r = u.cross(a).normalized()
    w, h = piksel
    sk = h / sisi_yz
    P = co[tri] - V((0, fokus_yz[0], fokus_yz[1]))
    X = np.array([p.dot(r) for p in P.reshape(-1, 3)]).reshape(-1, 3, 1)
    Y = np.array([p.dot(u) for p in P.reshape(-1, 3)]).reshape(-1, 3, 1)
    Z = np.array([p.dot(a) for p in P.reshape(-1, 3)]).reshape(-1, 3, 1)
    px = (X * sk + w / 2)
    py = (h / 2 - Y * sk)
    z = Z
    img = np.zeros((h, w, 3), "f") + .05
    zb = np.full((h, w), 1e9, "f")
    A = np.stack([px[:, 0, 0], py[:, 0, 0]], 1)
    B = np.stack([px[:, 1, 0], py[:, 1, 0]], 1)
    C = np.stack([px[:, 2, 0], py[:, 2, 0]], 1)
    n = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]])
    n /= np.maximum(1e-9, np.linalg.norm(n, axis=1, keepdims=True))
    L = V((-.45, .55, .70)).normalized()
    cahaya = .30 + .70 * np.maximum(0, n @ np.array(L))
    for i in range(len(A)):
        lo = np.floor(np.minimum(np.minimum(A[i], B[i]), C[i])).astype(int)
        hi = np.ceil(np.maximum(np.maximum(A[i], B[i]), C[i])).astype(int)
        x0, y0 = max(0, lo[0]), max(0, lo[1])
        x1, y1 = min(w - 1, hi[0]), min(h - 1, hi[1])
        if x1 <= x0 or y1 <= y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        d = (B[i, 1] - C[i, 1]) * (A[i, 0] - C[i, 0]) + (C[i, 0] - B[i, 0]) * (A[i, 1] - C[i, 1])
        if abs(d) < 1e-9:
            continue
        l1 = ((B[i, 1] - C[i, 1]) * (gx - C[i, 0]) + (C[i, 0] - B[i, 0]) * (gy - C[i, 1])) / d
        l2 = ((C[i, 1] - A[i, 1]) * (gx - C[i, 0]) + (A[i, 0] - C[i, 0]) * (gy - C[i, 1])) / d
        l3 = 1 - l1 - l2
        dalam = (l1 >= -.002) & (l2 >= -.002) & (l3 >= -.002)
        if not dalam.any():
            continue
        zz = l1 * z[i, 0, 0] + l2 * z[i, 1, 0] + l3 * z[i, 2, 0]
        blok = zb[y0:y1 + 1, x0:x1 + 1]
        lebih = dalam & (zz < blok)
        if not lebih.any():
            continue
        blok[lebih] = zz[lebih]
        c = np.array(WARNA.get(nama[mat[i]], (.5, .5, .5))) * cahaya[i]
        img[y0:y1 + 1, x0:x1 + 1][lebih] = np.clip(c, 0, 1)
    print("SIMPAN", arah, "tertutup %.0f%%" % (100 * (zb > 1e8).mean()))
    return img


for tag, arah, up, fok, sisi in (
        ("sisi", (1, .18, .10), (0, 0, 1), (1.52, .34), .62),
        ("depan", (.55, .84, .12), (0, 0, 1), (1.56, .34), .62),
        ("bawah", (.45, .80, -.55), (0, 0, 1), (1.52, .30), .62)):
    img = potret(arah, up, fok, sisi)
    h, w, _ = img.shape
    I = bpy.data.images.new("kepala_" + tag, w, h, alpha=False)
    rgba = np.ones((h, w, 4), "f")
    rgba[:, :, :3] = img[::-1]
    I.pixels.foreach_set(rgba.reshape(-1))
    I.filepath_raw = R + f"v5/uji/kepala_{tag}.png"
    I.file_format = "PNG"
    I.save()
print("SELESAI")
