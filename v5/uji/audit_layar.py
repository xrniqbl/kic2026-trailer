"""Gerak foto dan kertas yang benar-benar terlihat di layar: loncatan letak, muncul atau hilang mendadak, dan sentakan kamera. Tanpa render.

Pakai: blender -b --factory-startup --python v5/uji/audit_layar.py -- <nama> <skrip> <awal> <akhir> [argumen tambahan]
Ukuran memakai lebar layar = 1. "Terlihat" = pusatnya di dalam bingkai dan tingginya lebih dari 2% layar.
"""
import collections
import os
import sys
import tempfile

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view as layar
from mathutils import Vector as V

R = "C:/Users/Iqbal/Documents/kic2026-trailer"
nama, skrip, a, b, *extra = sys.argv[sys.argv.index("--") + 1:]
f = f"{R}/v5/scripts/{skrip}.py"
t = open(f, encoding="utf8").read()
assert "bpy.ops.render.render(write_still=True)" in t
t = t.replace("bpy.ops.render.render(write_still=True)", "_catat()")
X, K = collections.defaultdict(dict), []
AWALAN = ("foto", "arus", "dinding", "kertas")


def _catat():
    s = bpy.context.scene
    bpy.context.view_layer.update()
    c, i = s.camera, len(K)
    K.append((*c.matrix_world.translation, *c.matrix_world.to_quaternion()))
    for o in s.objects:
        if o.type == "MESH" and o.name.startswith(AWALAN) and not o.hide_render:
            P = [layar(s, c, o.matrix_world @ V(q)) for q in o.bound_box]
            p = layar(s, c, o.matrix_world.translation)
            besar = max(max(q.x for q in P) - min(q.x for q in P), (max(q.y for q in P) - min(q.y for q in P)) * 9 / 16) if min(q.z for q in P) > .02 else 0
            X[o.name][i] = (p.x, p.y * 9 / 16, p.z, besar if p.z > 0 else 0, o.matrix_world.to_scale().x)


sys.argv = ["blender", "--", R, tempfile.mkdtemp() + "/" + nama, "640", "1", "1", *extra, a, b]
for k in ("FILM60", "SUDAH"):
    os.environ.pop(k, None)
exec(compile(t, f, "exec"), {"__name__": "__main__", "__file__": f, "_catat": _catat})
n = len(K)
print("LAYAR", nama, "gambar", n)
C = np.array(K)
c = np.linalg.norm(np.diff(C[:, :3], 2, axis=0), axis=1) * 100
print("   KAMERA sentak terbesar", [(int(i) + 1, round(float(c[i]), 2)) for i in np.argsort(-c)[:4]], "median", round(float(np.median(c)), 3))
loncat, muncul, hilang = [], [], []
for o, x in X.items():
    i = sorted(x)
    Q = np.array([x[j] for j in i])
    lihat = (Q[:, 3] > .02) & (Q[:, 0] > -.05) & (Q[:, 0] < 1.05) & (Q[:, 1] > -.05) & (Q[:, 1] < .62)
    for k in range(1, len(i) - 1):
        if lihat[k - 1:k + 2].all():
            e = float(np.linalg.norm(Q[k + 1, :2] - 2 * Q[k, :2] + Q[k - 1, :2]))
            loncat.append((round(e, 4), o, i[k], round(float(Q[k, 3]), 2)))
    for k in range(1, len(i)):
        u, w = Q[k - 1, 3], Q[k, 3]
        dalam = -.02 < Q[k, 0] < 1.02 and -.02 < Q[k, 1] < .58
        if dalam and w - u > .035 and u < .35 * w:
            muncul.append((round(float(w - u), 3), o, i[k]))
        if dalam and u - w > .035 and w < .35 * u:
            hilang.append((round(float(u - w), 3), o, i[k]))
for n_, L in (("LONCAT", loncat), ("MUNCUL mendadak", muncul), ("HILANG mendadak", hilang)):
    print("  ", n_, len([q for q in L if q[0] > .012]) if n_ == "LONCAT" else len(L), sorted(L, reverse=True)[:7])
