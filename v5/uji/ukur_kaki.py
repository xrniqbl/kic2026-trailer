"""Bentuk kaki hero saat berjalan, tanpa render: arah kaki dan lutut terhadap arah jalan, lebar pijakan, dan tekukan lutut.

Pakai: blender -b --factory-startup --python v5/uji/ukur_kaki.py -- <hero.blend> <awal> <akhir> [...]
Sudut positif = mengarah ke luar. Orang berjalan biasa: ujung kaki 5-10 derajat, lutut sekitar 0-8, lebar pijakan 5-13 cm, lutut saat menapak hampir lurus.
"""
import math
import sys

import bpy
import numpy as np
from mathutils import Vector as V

a = sys.argv[sys.argv.index("--") + 1:]
for f, x, y in zip(a[::3], a[1::3], a[2::3]):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(f) as (s, d):
        d.collections = ["hero"]
    bpy.context.scene.collection.children.link(d.collections[0])
    rig = next(o for o in d.collections[0].objects if o.type == "ARMATURE")
    F = range(int(x), int(y))
    T = {}
    for g in F:
        bpy.context.scene.frame_set(g)
        for b in rig.pose.bones:
            if any(k in b.name for k in ("Hips", "UpLeg", "Leg", "Foot", "ToeBase", "Spine1")):
                T.setdefault(b.name, []).append((*(rig.matrix_world @ b.head), *(rig.matrix_world @ b.tail)))
    T = {k: np.array(v) for k, v in T.items()}
    H = T["Hips"][:, :3]
    n = len(H)
    arah = np.array([H[min(n - 1, i + 12)] - H[max(0, i - 12)] for i in range(n)]) * [1, 1, 0]
    arah /= np.maximum(1e-6, np.linalg.norm(arah, axis=1))[:, None]
    print("==", f.split("/")[-1], F[0], F[-1], "maju", np.round(H[-1] - H[0], 2), "goyang x cm", round(100 * float(np.ptp(H[:, 0])), 1))
    luar = {}
    for S, sx in (("Left", 1), ("Right", -1)):
        samping = np.stack([-arah[:, 1], arah[:, 0], 0 * arah[:, 0]], 1) * (1 if S == "Left" else -1)       # ke kiri tokoh = kiri arah jalan
        kaki = T[S + "ToeBase"][:, :3] - T[S + "Foot"][:, :3]
        kaki2 = kaki * [1, 1, 0]
        ujung = np.degrees(np.arctan2((kaki2 * samping).sum(1), (kaki2 * arah).sum(1)))
        hip, lutut, mata = T[S + "UpLeg"][:, :3], T[S + "Leg"][:, :3], T[S + "Foot"][:, :3]
        A, B = lutut - hip, mata - lutut
        tekuk = np.degrees(np.arccos(np.clip((A * B).sum(1) / np.linalg.norm(A, axis=1) / np.linalg.norm(B, axis=1), -1, 1)))
        garis = (mata - hip) / np.linalg.norm(mata - hip, axis=1)[:, None]
        q = A - garis * (A * garis).sum(1)[:, None]
        arah_lutut = np.degrees(np.arctan2((q * samping).sum(1), (q * arah).sum(1)))
        keluar_lutut = 100 * (q * samping).sum(1)
        diam = np.r_[np.linalg.norm(np.diff(T[S + "ToeBase"][:, :2], axis=0), axis=1), 1] < .015
        jejak = 100 * ((mata - H) * samping).sum(1)
        luar[S] = jejak
        p = lambda v, m=None: tuple(int(round(z)) for z in np.percentile(v if m is None else v[m], (5, 50, 95)))
        print("  ", S, "ujung kaki menapak", p(ujung, diam), "melangkah", p(ujung, ~diam), "| lutut mengarah", p(arah_lutut, tekuk > 12), "| lutut ke samping cm", p(keluar_lutut), "| tekuk menapak", p(tekuk, diam), "melangkah", p(tekuk, ~diam), "| mata kaki dari tengah cm", p(jejak, diam))
    print("   lebar pijakan cm", tuple(int(round(z)) for z in np.percentile(luar["Left"] + luar["Right"], (5, 50, 95))))
