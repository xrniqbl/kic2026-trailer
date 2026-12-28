"""kic_terbang_garuda.py pada rig buatan dengan nama tulang dan sumbu yang sengaja acak. Dua kali, tanpa render; pose dicatat untuk digambar."""
import json
import math
import runpy
import sys
import traceback

import bpy
import numpy as np
from mathutils import Vector as V

F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_terbang_garuda.py"
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
print("BLENDER", bpy.app.version_string)
ar = bpy.data.armatures.new("Garuda_Rig")
rig = bpy.data.objects.new("Garuda_Rig", ar)
s.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
B = [("Pelvis", None, (0, 0, 0), (0, .5, .1)), ("Spine", "Pelvis", (0, .5, .1), (0, 1.3, .3)), ("Neck", "Spine", (0, 1.3, .3), (0, 1.8, .7)), ("Head", "Neck", (0, 1.8, .7), (0, 2.3, .75)),
     *[(f"Tail_{i}", "Pelvis", (.06 * (i - 2), -.2, 0), (.22 * (i - 2), -1.7, -.05)) for i in range(5)]]
for S, x in (("L", -1), ("R", 1)):
    B += [(f"Wing_Shoulder.{S}", "Spine", (x * .4, 1.1, .35), (x * 1.6, 1.0, .4)), (f"Wing_Elbow.{S}", f"Wing_Shoulder.{S}", (x * 1.6, 1.0, .4), (x * 3.0, 1.2, .4)), (f"Wing_Wrist.{S}", f"Wing_Elbow.{S}", (x * 3.0, 1.2, .4), (x * 3.9, 1.1, .4)),
          *[(f"Wing_Tips_{i}.{S}", f"Wing_Wrist.{S}", (x * (3.9 - .15 * i), 1.1 - .1 * i, .4), (x * (5.6 - .35 * i), .9 - .55 * i, .4)) for i in range(4)],
          (f"Leg_Upper.{S}", "Pelvis", (x * .35, .1, -.2), (x * .35, .2, -.8)), (f"Leg_Lower.{S}", f"Leg_Upper.{S}", (x * .35, .2, -.8), (x * .35, .0, -1.4)), (f"Talons.{S}", f"Leg_Lower.{S}", (x * .35, .0, -1.4), (x * .35, .4, -1.5))]
for i, (n, up, a, b) in enumerate(B):
    e = ar.edit_bones.new(n)
    e.head, e.tail, e.roll = a, b, i * 1.3                             # sumbu tulang acak: hasil tidak boleh bergantung padanya
    if up:
        e.parent = ar.edit_bones[up]
bpy.ops.object.mode_set(mode="OBJECT")
rig.scale = (7, 7, 7)
me = bpy.data.meshes.new("atap")
me.from_pydata([(-45, -35, 22), (45, -35, 22), (45, 35, 22), (-45, 35, 22)], [], [(0, 1, 2, 3)])
st = bpy.data.objects.new("Tennis_Indoor_Senayan", me)
s.collection.objects.link(st)
for i in range(2):
    try:
        runpy.run_path(F, run_name="__main__")
    except Exception:
        traceback.print_exc()
        sys.exit(1)
    print("KE", i + 1, "aksi", len(bpy.data.actions))
X, H, T = [], [], []
for f in range(1, 241):
    s.frame_set(f)
    M = rig.matrix_world
    X.append({b.name: [tuple(M @ b.head), tuple(M @ b.tail)] for b in rig.pose.bones})
    H.append(tuple(M @ rig.pose.bones["Head"].head))
json.dump(dict(tulang=[b[0] for b in B], pose=X), open("C:/Users/Iqbal/Documents/kic2026-trailer/v5/uji/terbang.json", "w"))
A = lambda n, k=0: np.array([x[n][k] for x in X])
tal = (A("Talons.L") + A("Talons.R")) / 2
print("CAKAR frame 200-240 bergeser", np.ptp(tal[199:], axis=0).round(3), "| ujung cakar terendah", round(float(np.minimum(A("Talons.L", 1), A("Talons.R", 1))[199:, 2].min()), 2), "atap 22")
rd = [(round(p[k][2] - 22, 2), f + 1, n) for f, x in enumerate(X) for n, p in x.items() for k in (0, 1) if abs(p[k][0]) < 45 and abs(p[k][1]) < 35 and "Talon" not in n]
print("TERENDAH di atas atap (selain cakar)", min(rd), "| tinggi badan frame 150-200", [round(X[f - 1]["Pelvis"][0][2] - 22, 1) for f in range(150, 201, 10)])
e = lambda f: round(np.linalg.norm(np.array(X[f - 1]["Tail_0"][1]) - np.array(X[f - 1]["Tail_4"][1])), 1)
print("LEBAR EKOR terbang", e(40), "menukik", e(125), "mengerem", e(180), "diam", e(240))
up = A("Pelvis")
v = np.linalg.norm(np.diff(up, axis=0), axis=1) * 24
print("LAJU m/dtk", v[::20].round(1), "| percepatan maks", np.linalg.norm(np.diff(up, 2, axis=0), axis=1).max().round(2), "di", int(np.linalg.norm(np.diff(up, 2, axis=0), axis=1).argmax()) + 2)
# keterlambatan gelombang: korelasi sudut tiap ruas terhadap bahu selama terbang
def sudut(n):
    d = A(n, 1) - A(n, 0)
    return np.degrees(np.arcsin(d[:, 2] / np.linalg.norm(d, axis=1)))[:54]
rel = {}
D = {n: sudut(n) for n in ("Wing_Shoulder.R", "Wing_Elbow.R", "Wing_Wrist.R", "Wing_Tips_0.R")}
for n, y in D.items():
    print("PUNCAK", n, "atas di frame", int(y[14:44].argmax()) + 15, "ayunan", round(float(np.ptp(y))), "derajat")
q = np.array([tuple((rig.matrix_world @ rig.pose.bones[0].matrix).to_quaternion()) for _ in (0,)])
def putar(n):
    out = []
    for f in range(1, 241):
        s.frame_set(f)
        out.append(tuple((rig.matrix_world @ rig.pose.bones[n].matrix).to_quaternion()))
    q = np.array(out)
    return np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), 0, 1)))
for n in ("Pelvis", "Head", "Wing_Wrist.R", "Leg_Lower.R"):
    d = putar(n)
    print("PUTAR", n, "rata", d[:88].mean().round(2), "maks", d.max().round(1), "di", int(d.argmax()) + 1, "sentak maks", np.abs(np.diff(d)).max().round(1), "di", int(np.abs(np.diff(d)).argmax()) + 2)
import mathutils
c = rig.animation_data.action
L = list(c.fcurves) if hasattr(c, "fcurves") else [k for l in c.layers for z in l.strips for b in z.channelbags for k in b.fcurves]
print("KURVA", len(L), {(k.interpolation, k.handle_left_type) for x in L for k in x.keyframe_points}, "noise", sum(len(x.modifiers) for x in L))
