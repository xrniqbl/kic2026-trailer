"""Audit gerak pengunjung arena (jalan.blend) dan penonton stage (orang.blend). Tanpa render.

Kaki diukur pada mesh dan tulang: arah, meluncur terhadap laju yang dipakai adegan, lutut, serta sambungan siklus.
"""
import math
import sys

import bpy
import numpy as np

R = "C:/Users/Iqbal/Documents/kic2026-trailer"
sudut = lambda u, w: np.degrees(np.arccos(np.clip((u * w).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(w, axis=1), -1, 1)))
for berkas, awalan, F in ((R + "/v5/jalan.blend", "jln_", range(1, 290)), (R + "/v5/orang.blend", "org_", range(1, 326))):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(berkas) as (a, b):
        b.collections = [c for c in a.collections if c.startswith(awalan)]
    print("==", berkas.split("/")[-1], len(b.collections))
    lihat = set()
    for c in b.collections:
        rig = next((o for o in c.objects if o.type == "ARMATURE"), None)
        if not rig or not rig.animation_data or not rig.animation_data.action:
            print("  ", c.name, "tanpa gerak rangka", [o.type for o in c.objects][:5])
            continue
        kunci = rig.animation_data.action.name
        if kunci in lihat:
            continue
        lihat.add(kunci)
        bpy.context.scene.collection.children.link(c)
        laju = c.get("laju", 0)
        N = ("Hips", "Head", "Spine1", "LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase", "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase")
        X, Q = {n: [] for n in N}, {b_.name: [] for b_ in rig.pose.bones}
        for f in F:
            bpy.context.scene.frame_set(f)
            for n in N:
                p = rig.matrix_world @ rig.pose.bones[n].head
                X[n].append((p.x, p.y - laju * f, p.z))
            for b_ in rig.pose.bones:
                Q[b_.name].append(tuple(b_.matrix.to_quaternion()))
        X = {k: np.array(v) for k, v in X.items()}
        sen = []
        for n, v in Q.items():
            q = np.array(v)
            d = np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), 0, 1)))
            e = np.abs(np.diff(d))
            sen.append((round(float(e.max()), 1), n, int(e.argmax()) + 2))
        S_ = []
        for S, sx in (("Left", 1), ("Right", -1)):
            t = X[S + "ToeBase"]
            v = np.linalg.norm(np.diff(t[:, :2], axis=0), axis=1) * 100
            on = t[1:, 2] < np.percentile(t[:, 2], 5) + .012
            k = t - X[S + "Foot"]
            u = np.degrees(np.arctan2(sx * k[1:, 0], -k[1:, 1]))
            lutut = sudut(X[S + "Leg"] - X[S + "UpLeg"], X[S + "Foot"] - X[S + "Leg"])
            siku = sudut(X[S + "ForeArm"] - X[S + "Arm"], X[S + "Hand"] - X[S + "ForeArm"])
            S_.append((S[0], "ujung kaki", tuple(int(z) for z in np.percentile(u[on], (5, 50, 95))), "luncur cm/f", round(float(np.percentile(v[on], 95)), 1), "lutut", (int(lutut.min()), int(lutut.max())), "siku", (int(siku.min()), int(siku.max()))))
        sela = 100 * (X["LeftFoot"][:, 0] - X["RightFoot"][:, 0])
        print("  ", c.name, "laju", round(laju * 24, 2), "|", *S_, "| sela kaki cm", tuple(int(z) for z in np.percentile(sela, (1, 50, 99))), "| sentak", sorted(sen, reverse=True)[:2], flush=True)
        bpy.context.scene.collection.children.unlink(c)
