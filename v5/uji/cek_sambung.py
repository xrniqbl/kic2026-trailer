"""Penonton sesudah penonton.sambung(): apakah gerak benar-benar berlanjut melewati frame 144, dan seberapa halus sambungannya."""
import sys
R = "C:/Users/Iqbal/Documents/kic2026-trailer"
sys.path[:0] = [R + "/v5/scripts", R + "/v3/scripts", R + "/blender"]
import bpy, numpy as np, penonton
with bpy.data.libraries.load(R + "/v5/orang.blend") as (a, b): b.collections = [c for c in a.collections if c.startswith("org_")]
C = list(b.collections); penonton.sambung(C, True)
for c in C: bpy.context.scene.collection.children.link(c)
T = {c.name: next(o for o in c.objects if o.type == "ARMATURE") for c in C}
X = {n: [] for n in T}
for f in range(1, 326):
    bpy.context.scene.frame_set(f)
    for n, r in T.items(): X[n].append([*r.pose.bones["LeftHand"].head, *r.pose.bones["RightHand"].head, *r.pose.bones["Head"].head, *r.pose.bones["Hips"].head])
for n, x in X.items():
    x = np.array(x).reshape(325, 4, 3); v = np.linalg.norm(np.diff(x, axis=0), axis=2).max(1) * 100; a = np.linalg.norm(np.diff(x, 2, axis=0), axis=2).max(1) * 100
    print("S", n, "gerak cm/f sebelum 144", round(float(v[:140].mean()), 2), "sesudah 160", round(float(v[160:].mean()), 2), "| percepatan maks biasa", round(float(np.percentile(a, 99)), 1), "di sambungan", round(float(max(a[138:152].max(), a[282:296].max())), 1))
