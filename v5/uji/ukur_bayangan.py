"""Coba beberapa cara meringankan bayangan di arena, catat waktunya, dan simpan gambarnya untuk dibandingkan dengan aslinya.

Pakai: blender -b <05_arena.blend> --python v5/uji/ukur_bayangan.py -- <folder_gambar>
"""
import os
import sys
import time

import bpy

out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
s = bpy.context.scene
s.render.resolution_x, s.render.resolution_y = 1920, 1080
s.render.image_settings.file_format, s.render.use_persistent_data = "PNG", True
B = [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.use_shadow]
for o in B:
    r = o.light_linking.receiver_collection
    print("LAMPU", o.name, o.data.type, [round(x, 1) for x in o.matrix_world.translation], round(o.data.energy), "stage" if o.parent else "", r.name if r else "-")


def ukur(nama, F=(61, 241)):
    for f in F:
        s.frame_set(f)
        s.render.filepath = f"{out}/{nama}_{f}.png"
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print("WAKTU", nama, f, round(time.time() - t, 1), "dtk", flush=True)


ukur("panas", (60,))
ukur("asli")
ukur("asli_ulang", (241,))                     # selisih alami antara dua render yang sama
halus = 0
for o in bpy.data.objects:                      # helai rambut, mata, dan alis; topi rambut di bawahnya tetap berbayang
    if o.type == "MESH" and any(k in o.name for k in ("helai", "high-poly", "eyebrow")):
        o.visible_shadow = False
        halus += 1
print("HALUS", halus)
ukur("a_rambut")
fasad = [o for o in B if o.light_linking.receiver_collection and o.light_linking.receiver_collection.name.startswith("muka")]
for o in fasad:                                 # lampu sorot dinding luar: hanya mengenai gedung
    o.data.use_shadow = False
print("FASAD", len(fasad))
ukur("b_fasad")
spot = [o for o in B if o.data.type == "SPOT" and o not in fasad and not o.parent and o.data.energy < 200]
for o in spot:                                  # lampu kecil di bawah panji
    o.data.use_shadow = False
print("PANJI", len(spot))
ukur("c_panji")
