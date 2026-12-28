"""Ukur waktu per frame adegan pembuka dengan beberapa pengaturan.

Pakai: blender -b v3/intro.blend --python speed.py -- <folder_proyek> <keluaran>
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "blender")]
import bpy

import forest
import intro3d as I

root, out = sys.argv[-2:]
os.makedirs(out, exist_ok=True)
s = forest.setup(16, 1920, 1080)
s.render.image_settings.file_format = "JPEG"
s.render.image_settings.quality = 95
s.render.use_persistent_data = True
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
I.dress(rig, root)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
s.collection.objects.link(cam)
s.camera = cam
cam.data.dof.use_dof = True
f = [100]


def shoot(name, n=3):
    T, S = [], []
    for _ in range(n):
        f[0] += 1
        k = time.time()
        s.frame_set(I.PRE + 1 + f[0])
        S.append(time.time() - k)
        p, t, lens, d, fs = I.camera_at(rig, f[0])
        cam.location, cam.data.lens = p, lens
        cam.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
        cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = d, fs
        s.render.filepath = f"{out}/{name}.jpg"
        k = time.time()
        bpy.ops.render.render(write_still=True)
        T.append(time.time() - k)
    print("UKUR", name, "render", [round(x, 1) for x in T], "frame_set", [round(x, 1) for x in S], flush=True)


print("OBJEK", len(bpy.data.objects), "muka terlihat", sum(len(o.data.polygons) for o in s.objects if o.type == "MESH") // 1000, "ribu")
shoot("asli")
s.eevee.use_volumetric_shadows = False
shoot("tanpa_bayangan_kabut")
s.eevee.use_raytracing = False
shoot("tanpa_raytracing")
s.eevee.use_raytracing = True
s.eevee.shadow_resolution_scale = .5
shoot("bayangan_setengah")
s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 1, 3
s.eevee.taa_render_samples = 8
shoot("sampel_8")
cam.data.dof.use_dof = False
shoot("tanpa_dof")
cam.data.dof.use_dof = True
s.eevee.taa_render_samples = 16
s.render.resolution_x, s.render.resolution_y = 1280, 720
shoot("720p_16")
print("DONE")
