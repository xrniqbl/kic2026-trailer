"""Audit gerak sendi hero: sentakan, batas sendi, kaki meluncur, dan naik-turun badan. Tanpa render.

Pakai: blender -b --factory-startup --python v5/uji/audit_sendi_hero.py -- <hero.blend> <awal> <akhir> [...]
"""
import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
SENDI = ("Hips", "Spine1", "Head", "LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase", "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase", "Sarung")
for f, x, y in zip(a[::3], a[1::3], a[2::3]):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(f) as (s, d):
        d.collections = ["hero"]
    bpy.context.scene.collection.children.link(d.collections[0])
    rig = next(o for o in d.collections[0].objects if o.type == "ARMATURE")
    F = range(int(x), int(y))
    X, Q = {b: [] for b in SENDI}, {b.name: [] for b in rig.pose.bones}
    for g in F:
        bpy.context.scene.frame_set(g)
        for b in SENDI:
            X[b].append(tuple(rig.matrix_world @ rig.pose.bones[b].head))
        for b in rig.pose.bones:
            Q[b.name].append(tuple(b.matrix.to_quaternion()))
    X = {k: np.array(v) for k, v in X.items()}
    print("==", f.split("/")[-2], f.split("/")[-1], F[0], F[-1])
    L = []
    for b, v in Q.items():
        q = np.array(v)
        d = np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), 0, 1)))
        e = np.abs(np.diff(d))
        i = int(e.argmax())
        L.append((round(float(e[i]), 1), b, F[0] + i + 1, round(float(np.median(d[max(0, i - 6):i + 7])), 1), round(float(d.max()), 1)))
    print("   SENTAK putaran (selisih derajat/frame, tulang, frame, laju sekitar, laju maks)", sorted(L, reverse=True)[:6])
    L = []
    for b, p in X.items():
        c = np.linalg.norm(np.diff(p, 2, axis=0), axis=1) * 100
        i = int(c.argmax())
        L.append((round(float(c[i]), 1), b, F[0] + i + 1, round(float(np.median(c)), 2)))
    print("   SENTAK letak (cm/frame^2, tulang, frame, median)", sorted(L, reverse=True)[:5])
    for S in ("Left", "Right"):
        t = X[S + "ToeBase"]
        v = np.linalg.norm(np.diff(t[:, :2], axis=0), axis=1) * 100
        on = t[1:, 2] < np.percentile(t[:, 2], 5) + .012
        geser = [(round(float(v[i]), 1), F[0] + i + 1) for i in np.flatnonzero(on & (v > 1.5))]
        sudut = lambda u, w: np.degrees(np.arccos(np.clip((u * w).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(w, axis=1), -1, 1)))
        siku = sudut(X[S + "ForeArm"] - X[S + "Arm"], X[S + "Hand"] - X[S + "ForeArm"])
        lutut = sudut(X[S + "Leg"] - X[S + "UpLeg"], X[S + "Foot"] - X[S + "Leg"])
        lu = np.abs(np.diff(lutut, 2))
        print("  ", S, "| rendah tapi meluncur", len(geser), sorted(geser, reverse=True)[:3], "| siku", int(siku.min()), "-", int(siku.max()), "| lutut", int(lutut.min()), "-", int(lutut.max()), "tersentak maks", round(float(lu.max()), 1), "di", F[0] + int(lu.argmax()) + 1, "| ayunan tangan cm", round(100 * float(np.ptp((X[S + "Hand"] - X["Hips"])[:, 1]))))
    print("   KEPALA naik-turun cm", round(100 * float(np.ptp(X["Head"][:, 2])), 1), "| pinggul", round(100 * float(np.ptp(X["Hips"][:, 2])), 1))
