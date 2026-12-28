"""Potret kepala Garuda langsung dari sumber v5k (tanpa membuka .blend), untuk memeriksa bentuk paruh dan mata.

Meniru pembesaran kepala seperti garuda.bangun, lalu merasterisasi z-buffer sendiri.
"""
import os
import sys

import bpy
import numpy as np
from mathutils import Vector as V

R = "C:/Users/Iqbal/Documents/kic2026-trailer"
sys.path[:0] = [R + "/v5/cycles_v5k"]
import garuda as g

J, d = g.bangun(geometri=True)
co = np.array(J.v, "f")
tri, mat = [], []
for f in J.f:
    vs = list(f)
    for k in range(1, len(vs) - 1):
        tri.append((vs[0], vs[k], vs[k + 1]))
        mat.append(0)
# material per titik, lalu per segitiga
bt = np.zeros(len(co), "i")
for f_, m_ in zip(J.f, J.mat):
    bt[list(f_)] = m_
# pecah poligon menjadi segitiga
T, MT = [], []
for f_, m_ in zip(J.f, J.mat):
    vs = list(f_)
    for k in range(1, len(vs) - 1):
        T.append((vs[0], vs[k], vs[k + 1]))
        MT.append(m_)
tri, mat = np.array(T, "i"), np.array(MT, "i")
pusat = co[tri].mean(1)
pakai = pusat[:, 1] > 1.24
tri, mat = tri[pakai], mat[pakai]
print("SEGI TIGA KEPALA", len(tri))

WARNA = {"Bulu": (1.00, .55, .16), "Kulit": (.55, .26, .09), "Paruh": (1.00, .88, .48), "Iris": (.10, .85, 1.00), "Perunggu": (.72, .72, .78), "Ekor": (.55, .45, .35)}
NAMA = ["Bulu", "Kulit", "Paruh", "Iris", "Ekor", "Perunggu"]


def potret(arah, up, fokus_yz, sisi_yz, piksel=(760, 700)):
    a = V(arah).normalized()
    u = (V(up) - a * V(up).dot(a)).normalized()
    r = u.cross(a).normalized()
    w, h = piksel
    sk = h / sisi_yz
    P = co[tri] - V((0, fokus_yz[0], fokus_yz[1]))
    X = np.array([[p.dot(r) for p in q] for q in P])
    Y = np.array([[p.dot(u) for p in q] for q in P])
    Z = np.array([[p.dot(a) for p in q] for q in P])
    px, py = X * sk + w / 2, h / 2 - Y * sk
    zb = np.full((h, w), 1e9, "f")
    img = np.zeros((h, w, 3), "f") + .06
    n = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]])
    n /= np.maximum(1e-9, np.linalg.norm(n, axis=1, keepdims=True))
    L = V((-.45, .55, .70)).normalized()
    cahaya = .30 + .70 * np.maximum(0, n @ np.array(L))
    for i in range(len(tri)):
        A, B, C = (px[i, 0], py[i, 0]), (px[i, 1], py[i, 1]), (px[i, 2], py[i, 2])
        x0, y0 = max(0, int(np.floor(min(A[0], B[0], C[0])))), max(0, int(np.floor(min(A[1], B[1], C[1]))))
        x1, y1 = min(w - 1, int(np.ceil(max(A[0], B[0], C[0])))), min(h - 1, int(np.ceil(max(A[1], B[1], C[1]))))
        if x1 <= x0 or y1 <= y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        d_ = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
        if abs(d_) < 1e-9:
            continue
        l1 = ((B[1] - C[1]) * (gx - C[0]) + (C[0] - B[0]) * (gy - C[1])) / d_
        l2 = ((C[1] - A[1]) * (gx - C[0]) + (A[0] - C[0]) * (gy - C[1])) / d_
        l3 = 1 - l1 - l2
        dalam = (l1 >= -.002) & (l2 >= -.002) & (l3 >= -.002)
        if not dalam.any():
            continue
        zz = l1 * Z[i, 0] + l2 * Z[i, 1] + l3 * Z[i, 2]
        blok = zb[y0:y1 + 1, x0:x1 + 1]
        lebih = dalam & (zz < blok)
        if not lebih.any():
            continue
        blok[lebih] = zz[lebih]
        c = np.array(WARNA[NAMA[mat[i]]]) * cahaya[i]
        img[y0:y1 + 1, x0:x1 + 1][lebih] = np.clip(c, 0, 1)
    print("SIMPAN", arah, "kosong %.0f%%" % (100 * (zb > 1e8).mean()))
    return img


for tag, arah, up, fok, sisi in (
        ("sisi", (1, .18, .10), (0, 0, 1), (1.52, .22), .52),
        ("depan", (.42, .88, .10), (0, 0, 1), (1.55, .22), .52),
        ("bawah", (.42, .82, -.55), (0, 0, 1), (1.5, .18), .52)):
    img = potret(arah, up, fok, sisi)
    h, w, _ = img.shape
    I = bpy.data.images.new("kepala2_" + tag, w, h, alpha=False)
    rgba = np.ones((h, w, 4), "f")
    rgba[:, :, :3] = img[::-1]
    I.pixels.foreach_set(rgba.reshape(-1))
    out = R + f"/v5/uji/baru_kepala_{tag}.png"
    I.filepath_raw = out
    I.file_format = "PNG"
    I.save()
    print("TULIS", out, os.path.exists(out))
print("SELESAI")
