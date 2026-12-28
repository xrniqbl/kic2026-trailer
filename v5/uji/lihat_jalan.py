"""Lembar jalan hero: depan, samping kanan, belakang, samping kiri pada beberapa frame. Pakai: -- <hero.blend> <keluaran.jpg> <frame,frame,...>"""
import math
import sys
sys.path[:0] = [p for p in ("C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts", "C:/Users/Iqbal/Documents/kic2026-trailer/v3/scripts")]
import bpy
import numpy as np
from mathutils import Vector as V
import musashi as M

f, out, T = sys.argv[sys.argv.index("--") + 1:][:3]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
with bpy.data.libraries.load(f) as (a, b):
    b.collections = ["hero"]
s = bpy.context.scene
s.collection.children.link(b.collections[0])
rig = next(o for o in b.collections[0].objects if o.type == "ARMATURE")
c = M.studio(400, 560)
s.render.image_settings.file_format = "JPEG"
R = []
for g in (0, -90, 180, 90):
    B = []
    for t in T.split(","):
        s.frame_set(int(t))
        h = (rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation
        p, r = V((h.x, h.y, 1.02)), math.radians(g)
        c.location = p + V((math.sin(r) * 4.6, -math.cos(r) * 4.6, .15))
        c.rotation_euler = (p - c.location).to_track_quat("-Z", "Y").to_euler()
        c.data.lens = 62
        s.render.filepath = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/uji/_t.jpg"
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(s.render.filepath, check_existing=False)
        B.append(np.array(im.pixels[:], "f4").reshape(560, 400, 4))
        bpy.data.images.remove(im)
    R.append(np.hstack(B))
A = np.vstack(R[::-1])
im = bpy.data.images.new("l", A.shape[1], A.shape[0])
im.pixels.foreach_set(A.ravel())
im.filepath_raw, im.file_format = out, "JPEG"
im.save()
print("LEMBAR", A.shape)
