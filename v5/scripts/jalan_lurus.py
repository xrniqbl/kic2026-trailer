"""Luruskan kaki pengunjung di v5/jalan.blend memakai kaki.py. Orang, baju, dan gerak lengan tidak diubah.

Pakai: blender -b --factory-startup --python v5/scripts/jalan_lurus.py -- <folder_proyek> <masuk.blend> <keluar.blend>
"""
import math
import os
import sys

R, MASUK, KELUAR = sys.argv[sys.argv.index("--") + 1:][:3]
sys.path[:0] = [R + "/v5/scripts", R + "/v3/scripts", R + "/blender"]
import bpy
import numpy as np
from mathutils import Vector as V

import kaki
import motion as MO

asli = kaki.sepatu


def sepatu(o):
    """Arah sepatu dari tumit ke ujung seluruh mesh sepatu; titik terendah sol saja tidak cukup untuk sepatu bertapak tipis."""
    X = asli(o)
    nama = {g.index: g.name for g in o.vertex_groups}
    out = {}
    for S, sx in kaki.SISI:
        q = np.array([v.co[:2] for v in o.data.vertices if sum(g.weight for g in v.groups if nama[g.group].startswith(S)) > .5])
        c = q.mean(0)
        d = np.linalg.eigh(np.cov((q - c).T))[1][:, 1]
        d *= np.sign(-d[1])
        t = (q - c) @ d
        d = q[t > np.percentile(t, 88)].mean(0) - q[t < np.percentile(t, 12)].mean(0)
        out[S] = *X[S][:2], math.degrees(math.atan2(d[0], -d[1]))
    return out


kaki.sepatu = sepatu
with bpy.data.libraries.load(MASUK) as (a, b):
    b.collections = [c for c in a.collections if c.startswith("jln_")]
C = list(b.collections)
for c in C:
    bpy.context.scene.collection.children.link(c)
    rig = next(o for o in c.objects if o.type == "ARMATURE")
    sh = next(o for o in c.objects if "shoes" in o.name)
    n = int(rig.animation_data.action.frame_range[1])
    v = c["laju"]
    sk = MO.Skel(rig)
    RI = sk.rest["Hips"].inverted()
    P = [(q, l + RI @ V((0, -v * f, 0))) for f, (q, l) in enumerate(MO.grab(rig, n))]
    X = sepatu(sh)
    lantai = min(X[S][0][:, 2].min() for S in X)
    # sol lama memakai tinggi rata-rata rekaman; tanah yang dipakai adegan = instance_offset.z
    tanah = c.instance_offset.z
    kaki.lurus(sk, P, tanah, nama=sh.name)
    P = [(q, l - RI @ V((0, -v * f, 0))) for f, (q, l) in enumerate(P)]
    MO.write(rig, P)
    print("ORANG", c.name, "arah sepatu", {S: round(X[S][2], 1) for S in X}, "sol diam z", round(float(lantai), 3), "tanah", round(tanah, 3), flush=True)
bpy.data.libraries.write(KELUAR, set(C), fake_user=True, compress=True)
print("DONE", len(C), os.path.getsize(KELUAR))
