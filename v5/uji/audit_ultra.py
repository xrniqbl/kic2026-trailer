"""Isi scene Garuda Ultra Cinema: kamera, penanda, objek, bahan, volume, setelan, dan kemulusan gerak. Hanya membaca, tanpa render."""
import collections
import math

import bpy
import numpy as np

s = bpy.context.scene
c = s.cycles
print("SCENE", [x.name for x in bpy.data.scenes], s.name, s.frame_start, s.frame_end, s.render.fps, s.render.engine, s.render.resolution_x, s.render.resolution_y)
print("CYCLES", c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.use_denoising, c.denoiser, "bounce", c.max_bounces, c.volume_bounces, c.transparent_max_bounces, "blur", s.render.use_motion_blur, s.render.motion_blur_shutter)
print("WARNA", s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure, s.view_settings.gamma)
print("PENANDA", [(m.frame, m.name, m.camera and m.camera.name) for m in s.timeline_markers])
g = s.compositing_node_group
print("KOMPOSITOR", [(n.bl_idname, n.name, [(i.name, round(i.default_value, 3)) for i in n.inputs if isinstance(getattr(i, "default_value", None), float)][:7]) for n in g.nodes] if g else None)
k = collections.Counter((o.type, o.name.split(".")[0], o.hide_render) for o in s.objects)
for a, n in sorted(k.items(), key=lambda q: str(q)):
    print("OBJ", a, n)
print("GN", [(o.name, m.node_group and m.node_group.name) for o in s.objects for m in o.modifiers if m.type == "NODES"])
print("VOLUME", [m.name for m in bpy.data.materials if m.node_tree and any(n.type.startswith("VOLUME") or n.type == "PRINCIPLED_VOLUME" for n in m.node_tree.nodes)])
print("LAMPU", [(o.name, o.data.type, round(o.data.energy, 1), tuple(round(x, 2) for x in o.data.color)) for o in s.objects if o.type == "LIGHT"][:40])
rig = next(o for o in s.objects if o.type == "ARMATURE")
cams = {}
for m in sorted(s.timeline_markers, key=lambda m: m.frame):
    if m.camera:
        cams[m.frame] = m.camera
B = [b.name for b in rig.pose.bones]
P, Q, H = [], [], []
for f in range(s.frame_start, s.frame_end + 1):
    s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    m = [cams[x] for x in cams if x <= f]
    cam = (m[-1] if m else s.camera).evaluated_get(dg)
    r = rig.evaluated_get(dg)
    P.append((*r.matrix_world.translation, *cam.matrix_world.translation, cam.data.lens))
    Q.append([(*cam.matrix_world.to_quaternion(),), (*r.matrix_world.to_quaternion(),)])
    H.append([[v for row in r.pose.bones[n].matrix for v in row] for n in B])
P, Q, H = np.array(P), np.array(Q), np.array(H).reshape(len(P), len(B), 4, 4)
potong = [x - s.frame_start for x in cams]


def lonjak(x, nama, satuan):
    a = np.linalg.norm(np.diff(x, 2, axis=0), axis=-1)
    for q in potong:
        a[max(0, q - 2):q + 1] = 0
    i = np.argsort(a)[::-1][:6]
    print("LONJAK", nama, "median", round(float(np.median(a)), 5), "terbesar", [(int(j) + s.frame_start + 1, round(float(a[j]), 4)) for j in i], satuan)


lonjak(P[:, :3], "burung", "m/f2")
lonjak(P[:, 3:6], "kamera", "m/f2")
for j, n in ((0, "putaran kamera"), (1, "putaran burung")):
    q = Q[:, j]
    d = np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), 0, 1)))
    d2 = np.abs(np.diff(d))
    for x in potong:
        d2[max(0, x - 2):x + 1] = 0
    i = np.argsort(d2)[::-1][:6]
    print("LONJAK", n, "median", round(float(np.median(d2)), 4), "terbesar", [(int(t) + s.frame_start + 1, round(float(d2[t]), 2)) for t in i], "derajat/f2")
T = H[:, :, :3, 1]                                   # arah sumbu tulang
w = np.degrees(np.arccos(np.clip((T[1:] * T[:-1]).sum(-1) / np.maximum(1e-9, np.linalg.norm(T[1:], axis=-1) * np.linalg.norm(T[:-1], axis=-1)), -1, 1)))
a = np.abs(np.diff(w, axis=0))
z = a.max(0)
for j in np.argsort(z)[::-1][:14]:
    f = int(a[:, j].argmax())
    print("TULANG", B[j], "percepatan", round(float(z[j]), 2), "di frame", f + s.frame_start + 1, "laju maks", round(float(w[:, j].max()), 2))
diam = [(int(i) + s.frame_start) for i in np.where(w.max(1) < .02)[0]]
print("FRAME DIAM TOTAL", len(diam), diam[:5], diam[-5:])
kep = [i for i, n in enumerate(B) if n.lower().startswith("kepala")]
print("KEPALA laju per 25 frame", [round(float(w[i:i + 25, kep].mean()), 2) for i in range(0, len(w), 25)] if kep else B[:20])
for n in ("atasR", "bawahR", "tanganR", "badan"):
    if n in B:
        print("LAJU", n, [round(float(w[i:i + 25, B.index(n)].mean()), 2) for i in range(0, len(w), 25)])
