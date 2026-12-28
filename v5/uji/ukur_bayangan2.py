"""Lanjutan ukur_bayangan.py: rambut tanpa bayangan, lalu orang tidak ikut dihitung di lampu yang hanya menerangi dinding luar, panji, dan langit.

Pakai: blender -b <scene.blend> --python v5/uji/ukur_bayangan2.py -- <folder_gambar> <frame,frame> [arena]
"""
import os
import sys
import time

import bpy

a = sys.argv[sys.argv.index("--") + 1:]
out, F = a[0], [int(x) for x in a[1].split(",")]
os.makedirs(out, exist_ok=True)
s = bpy.context.scene
s.render.resolution_x, s.render.resolution_y = 1920, 1080
s.render.image_settings.file_format, s.render.use_persistent_data = "PNG", True


def ukur(nama, F=F):
    for f in F:
        s.frame_set(f)
        s.render.filepath = f"{out}/{nama}_{f}.png"
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print("WAKTU", nama, f, round(time.time() - t, 1), "dtk", flush=True)


ukur("panas", F[:1])
if "arena" not in a:
    ukur("asli")
for o in bpy.data.objects:
    if o.type == "MESH" and any(k in o.name for k in ("helai", "high-poly", "eyebrow")):
        o.visible_shadow = False
if "arena" not in a:
    ukur("a_rambut")
else:
    L = [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.use_shadow and not o.parent and o.data.type == "SPOT"]
    langit = [o for o in L if o.data.energy > 50000]
    for o in langit:
        o.data.use_shadow = False
    ukur("d_langit")
    k = bpy.data.collections.new("bukan penghalang")
    for c in bpy.data.collections:
        if c.name.startswith(("jln_", "org_")):
            k.children.link(c)
    for c in k.collection_children:
        c.light_linking.link_state = "EXCLUDE"
    n = 0
    for o in L:
        if o.data.energy < 200 or o.light_linking.receiver_collection:
            o.light_linking.blocker_collection = k
            n += 1
    print("LAMPU tanpa penghalang orang", n)
    ukur("e_penghalang")
