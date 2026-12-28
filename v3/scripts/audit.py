"""Audit gerak hero: sendi yang beku, sentakan, telapak meluncur, jarak tangan ke tutup peti.

Pakai: blender -b <file.blend> --python audit.py -- <folder_proyek> <intro|walk> [keluaran gambar tangan]
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "blender")]
import bpy
import numpy as np
from mathutils import Vector
v = sys.argv[sys.argv.index("--") + 1:]
root, kind = v[:2]
s = bpy.context.scene
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
import intro3d as I
if kind == "intro":
    I.dress(rig, root)
    f0, n = I.PRE + 1, I.CUTS[-1]
    parts = (("jalan", 0, 179), ("berhenti", 179, 222), ("meraih", 222, 295), ("terbuka", 295, 367))
else:
    f0, n = 42, 252
    parts = (("jalan", 0, 252),)
B = ["Hips", "Spine", "Spine1", "Neck", "Head", "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "LeftFingerBase", "RightShoulder", "RightArm", "RightForeArm", "RightHand", "RightFingerBase", "RThumb", "LeftUpLeg", "LeftLeg", "LeftFoot", "RightUpLeg", "RightLeg", "RightFoot"]
Q, P, L = [], [], []
for f in range(f0, f0 + n):
    s.frame_set(f)
    Q.append([(rig.matrix_world @ rig.pose.bones[b].matrix).to_quaternion() for b in B])
    P.append([(rig.matrix_world @ rig.pose.bones[b].head)[:] for b in B] + [(rig.matrix_world @ rig.pose.bones[b].tail)[:] for b in ("LeftFoot", "RightFoot")])
    L.append([rig.pose.bones[b].matrix_basis.to_quaternion() for b in B])
P = np.array(P)
ang = lambda A: np.array([[math.degrees(2 * math.acos(min(1, abs(a.dot(b))))) for a, b in zip(x, y)] for x, y in zip(A, A[1:])])
W, WL = ang(Q), ang(L)
print("AUDIT", kind, "| tiap sendi: gerak rata2 (derajat/frame), % frame beku (<0,03), sentakan maksimum (perubahan kecepatan)")
for j, b in enumerate(B):
    line = []
    for name, a, e in parts:
        w = W[a:e - 1, j]
        line.append(f"{name}: {w.mean():5.2f} beku {100 * (WL[a:e - 1, j] < .03).mean():3.0f}% sentak {np.abs(np.diff(w)).max():5.2f}@{a + int(np.abs(np.diff(w)).argmax())}")
    print(f"{b:15s}", " | ".join(line))
for k, nm in ((-2, "kiri"), (-1, "kanan")):
    z, d = P[:, k, 2], np.linalg.norm(np.diff(P[:, k, :2], axis=0), axis=1)
    on = z[:-1] < z.min() + .025
    print("TELAPAK", nm, "menapak", int(on.sum()), "frame, geser rata2 cm/frame", round(100 * d[on].mean(), 2), "maks", round(100 * d[on].max(), 2))
if kind == "intro":
    j = B.index("RightHand")
    sp = 100 * np.linalg.norm(np.diff(P[:, j], axis=0), axis=1)
    print("KECEPATAN tangan kanan cm/frame, frame 200-366 tiap 6:", [round(float(x), 2) for x in sp[200:366:6]])
    lid = bpy.data.objects.get("lid")
    print("OBJEK peti", [o.name for o in bpy.data.objects if "lid" in o.name.lower() or "chest" in o.name.lower()][:10])
if len(v) > 2 and kind == "intro":
    import forest
    out = v[2]; os.makedirs(out, exist_ok=True)
    s.render.engine = "BLENDER_EEVEE"; s.eevee.taa_render_samples = 6; s.eevee.use_raytracing = False
    s.render.resolution_x, s.render.resolution_y = 480, 400; s.render.image_settings.file_format = "JPEG"
    for o in bpy.data.objects:
        if o.name.startswith("fog"): o.hide_render = True
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(c); s.camera = c; c.data.lens = 40
    at = Vector((forest.ALTAR.x + forest.CHEST_DX + .15, forest.ALTAR.y + .1, forest.TOP + .35))
    for g in [int(x) for x in v[3].split(",")]:
        s.frame_set(I.PRE + 1 + g)
        for nm, off in (("a", Vector((1.35, 1.5, .55))), ("b", Vector((-1.5, .9, .75)))):
            c.location = at + off; t = at + Vector((-.05, .25, .05)); c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler()
            s.render.filepath = f"{out}/{nm}_{g:04d}.jpg"; bpy.ops.render.render(write_still=True)
print("DONE")
