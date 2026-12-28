"""Render frame scene v5l di GPU Colab. Menolak berjalan tanpa GPU atau di luar Colab.

blender -b Garuda-v5l.blend --python lukis.py -- <folder> <sampel> <persen> <frame,frame | awal-akhir[:langkah]> [potong]
Frame yang sudah ada dan utuh dilewati, jadi aman diulang.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

import kic_lookdev as LD

if not os.path.isdir("/content"):
    raise SystemExit("Hanya untuk runtime Google Colab")
a = sys.argv[sys.argv.index("--") + 1:]
folder, sampel, persen, pilih = a[0], int(a[1]), int(a[2]), a[3]
s = bpy.context.scene
print("GPU", LD.gpu(), flush=True)
s.cycles.samples, s.render.resolution_percentage = sampel, persen
s.render.image_settings.file_format, s.render.image_settings.color_depth = "PNG", "8"
if "-" in pilih:
    q, langkah = (pilih.split(":") + ["1"])[:2]
    x, y = map(int, q.split("-"))
    F = list(range(x, y + 1, int(langkah)))
else:
    F = [int(q) for q in pilih.split(",")]
os.makedirs(folder, exist_ok=True)
for f in F:
    p = f"{folder}/{f:04d}.png"
    if os.path.exists(p) and open(p, "rb").read()[-8:-4] == b"IEND":
        continue
    s.frame_set(f)
    s.render.filepath = p
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("FRAME", f, round(time.time() - t, 1), "dtk", flush=True)
