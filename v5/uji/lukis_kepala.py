"""Render close-up kepala Garuda di Colab untuk memeriksa bentuk mata dan paruh setelah perbaikan.

Hanya untuk runtime Colab. Membuka Garuda-v5l.blend, menaruh kamera dekat kepala,
lalu merender empat sudut. Tidak menyimpan scene.
"""
import math
import os
import sys

import bpy
from mathutils import Vector as V

if not os.path.isdir("/content"):
    raise SystemExit("Hanya untuk runtime Google Colab")
a = sys.argv[sys.argv.index("--") + 1:]
folder, sampel = a[0], int(a[1])
os.makedirs(folder, exist_ok=True)
s = bpy.context.scene
rig = bpy.data.objects["Garuda_Rig"]
s.frame_set(440)                                   # saat bertengger, kepala diam
dg = bpy.context.evaluated_depsgraph_get()
kepala = rig.matrix_world @ rig.pose.bones["kepala"].matrix
c = kepala.translation + V((0, .12, .06))
print("PUSAT KEPALA", [round(x, 2) for x in c], flush=True)

s.render.engine = "CYCLES"
s.cycles.samples = sampel
s.cycles.use_denoising = True
s.cycles.device = "GPU"
s.render.resolution_x, s.render.resolution_y = 1100, 900
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"

cam = s.camera
cam.data.lens = 85
cam.data.dof.use_dof = False
for k in list(cam.constraints):
    cam.constraints.remove(k)

for tag, arah in (("kanan", (1, .25, .12)), ("depan", (.30, 1, .10)), ("kiri", (-1, .25, .12)), ("bawah", (.5, .8, -.45))):
    p = c + V(arah).normalized() * .95
    cam.location = p
    cam.rotation_euler = (c - p).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = f"{folder}/kepala_{tag}.png"
    bpy.ops.render.render(write_still=True)
    print("SELESAI", tag, flush=True)
