"""Jalankan skrip adegan film apa adanya, tetapi perintah rendernya diganti pencatat gerak. Tidak ada gambar yang dirender.

Pakai: blender -b [berkas.blend] --factory-startup --python v5/uji/audit_adegan.py -- <nama> <skrip> <awal> <akhir> [argumen tambahan]
Melaporkan lompatan dan sentakan kamera serta benda, dan benda bergerak yang terlalu dekat ke kamera.
"""
import collections
import os
import sys
import tempfile

import bpy
import numpy as np

R = "C:/Users/Iqbal/Documents/kic2026-trailer"
nama, skrip, a, b, *extra = sys.argv[sys.argv.index("--") + 1:]
f = f"{R}/v5/scripts/{skrip}.py"
t = open(f, encoding="utf8").read()
n = t.count("bpy.ops.render.render(write_still=True)")
assert n, "perintah render tidak ditemukan"
t = t.replace("bpy.ops.render.render(write_still=True)", "_catat()")
KAM, LENSA, BENDA, W = [], [], collections.defaultdict(dict), []


def _catat():
    s = bpy.context.scene
    bpy.context.view_layer.update()
    i = len(KAM)
    m = s.camera.matrix_world
    KAM.append((*m.translation, *m.to_quaternion()))
    LENSA.append(s.camera.data.lens)
    W.append(s.frame_current_final)
    for o in s.objects:
        if o.type in ("MESH", "EMPTY", "ARMATURE", "CURVE", "FONT") and not o.hide_render:
            p = o.matrix_world
            BENDA[o.name][i] = (*p.translation, *p.to_quaternion(), max(o.dimensions) if o.type == "MESH" else 0)


tmp = tempfile.mkdtemp()
sys.argv = ["blender", "--", R, tmp + "/" + nama, "640", "1", "1", *extra, a, b]
os.environ.pop("FILM60", None)
os.environ.pop("SUDAH", None)
try:
    exec(compile(t, f, "exec"), {"__name__": "__main__", "__file__": f, "_catat": _catat})
except SystemExit as e:
    print("KELUAR", e)
K = np.array(KAM)
if not len(K):
    raise SystemExit("AUDIT " + nama + " tidak ada gambar tercatat")


def putar(q):
    return np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), 0, 1)))


v = np.linalg.norm(np.diff(K[:, :3], axis=0), axis=1)
w = putar(K[:, 3:])
potong = [i + 1 for i in range(len(v)) if v[i] > .5 and v[i] > 6 * np.median(v[max(0, i - 6):i + 7]) + 1e-6 or w[i] > 25]
bagian = np.split(np.arange(len(K)), potong)
print("AUDIT", nama, "gambar", len(K), "| potongan kamera di", potong)
for g in bagian:
    if len(g) < 4:
        continue
    p, q = K[g, :3], K[g, 3:]
    c, d = np.linalg.norm(np.diff(p, 2, axis=0), axis=1) * 100, np.abs(np.diff(putar(q)))
    l = np.abs(np.diff(np.array(LENSA)[g], 2))
    print("   KAMERA", g[0], "-", g[-1], "| laju maks m/dtk", round(float(np.linalg.norm(np.diff(p, axis=0), axis=1).max() * 24), 2), "| sentak cm/f2", round(float(c.max()), 2), "di", int(g[c.argmax()]) + 1, "median", round(float(np.median(c)), 2),
          "| putar maks", round(float(putar(q).max()), 2), "sentak putar", round(float(d.max()), 2), "di", int(g[d.argmax()]) + 1, "| lensa sentak", round(float(l.max()), 3))
G = collections.defaultdict(list)
for o, x in BENDA.items():
    i = sorted(x)
    if len(i) < 4:
        continue
    X = np.array([x[j] for j in i])
    p, q = X[:, :3], X[:, 3:7]
    c, d = np.linalg.norm(np.diff(p, 2, axis=0), axis=1) * 100, putar(q)
    if np.ptp(p, axis=0).max() < 1e-4 and d.max() < .05:
        continue
    e = np.abs(np.diff(d))
    dekat = np.linalg.norm(p - K[i, :3], axis=1)
    akar = o.split(".")[0].rstrip("0123456789")
    G[akar].append((float(c.max()), i[int(c.argmax())] + 1, float(e.max()), i[int(e.argmax())] + 1, float(dekat.min()), i[int(dekat.argmin())], o, float(np.median(c))))
for k, L in sorted(G.items(), key=lambda z: -max(q[0] for q in z[1]))[:16]:
    x, y, z = max(L), max(L, key=lambda q: q[2]), min(L, key=lambda q: q[4])
    print("   BENDA", k, len(L), "| sentak cm/f2", round(x[0], 1), "di", x[1], x[6], "median", round(x[7], 2), "| sentak putar", round(y[2], 1), "di", y[3], "| terdekat ke kamera m", round(z[4], 2), "di", z[5])
