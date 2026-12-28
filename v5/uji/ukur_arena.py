"""Ukur isi dan waktu render scene arena: jumlah lampu, bayangan, titik mesh, lalu waktu tiap percobaan setelan.

Pakai: blender -b <05_arena.blend> --python v5/uji/ukur_arena.py -- <folder_gambar> [lebar]
"""
import collections
import os
import sys
import time

import bpy

a = sys.argv[sys.argv.index("--") + 1:]
out, lebar = a[0], int(a[1]) if len(a) > 1 else 1920
os.makedirs(out, exist_ok=True)
s = bpy.context.scene
s.render.resolution_x, s.render.resolution_y = lebar, lebar * 9 // 16
s.render.image_settings.file_format = "PNG"
s.render.use_persistent_data = True
L = [o for o in bpy.data.objects if o.type == "LIGHT"]
B = [o for o in L if o.data.use_shadow]
print("ISI lampu", len(L), "berbayang", len(B), collections.Counter((o.data.type, bool(o.parent), o.data.use_shadow) for o in L))
dg = bpy.context.evaluated_depsgraph_get()
n = collections.Counter()
for i in dg.object_instances:
    if i.object.type == "MESH":
        n[("orang" if i.is_instance else "benda")] += len(i.object.data.vertices)
print("ISI titik mesh", dict(n), "| sampel", s.eevee.taa_render_samples, "bayangan", s.eevee.shadow_ray_count, s.eevee.shadow_step_count, "raytracing", s.eevee.use_raytracing,
      "volume", s.eevee.volumetric_samples, s.eevee.volumetric_tile_size, "blur", s.render.use_motion_blur, s.render.motion_blur_shutter, "langkah", s.eevee.motion_blur_steps)


def ukur(nama, frame=(101, 241)):
    for f in frame:
        s.frame_set(f)
        s.render.filepath = f"{out}/{nama}_{f}.png"
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print("WAKTU", nama, f, round(time.time() - t, 1), "dtk", flush=True)


T = (241,)
ukur("panas", (240,))
ukur("asli", T)
s.render.use_motion_blur = False
ukur("tanpa_blur", T)
s.render.use_motion_blur = True
s.eevee.use_raytracing = False
ukur("tanpa_pantulan", T)
s.eevee.use_raytracing = True
O = [o for o in bpy.data.objects if o.name.startswith(("pengunjung", "fan"))]
for o in O:
    o.hide_render = True
ukur("tanpa_orang", T)
for o in O:
    o.hide_render = False
for o in B:
    o.data.use_shadow = False
ukur("tanpa_bayangan", T)
for o in B:
    o.data.use_shadow = True
s.eevee.volumetric_samples = 32
s.eevee.volumetric_tile_size = "16"
ukur("kabut_ringan", T)
s.eevee.taa_render_samples = 16
ukur("sampel16", T)
C = {}
for c in bpy.data.collections:
    if c.name.startswith(("jln_", "org_")):
        for o in c.objects:
            if o.type == "MESH":
                C[o.name.split(".")[0] + "|" + c.name] = len(o.data.vertices)
print("MESH", sorted(((v, k) for k, v in C.items()), reverse=True)[:24])
