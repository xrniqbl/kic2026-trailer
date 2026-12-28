"""Render contoh kic_look_garuda.py pada scene Garuda-v5l.blend di GPU Colab.

blender -b Garuda-v5l.blend --python lukis_look.py -- <folder_hasil> <sampel> <frame,frame>
"""
import os
import runpy
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import bpy

import kic_lookdev as LD

if not os.path.isdir("/content"):
    raise SystemExit("Hanya untuk runtime Google Colab")
folder, sampel, F = sys.argv[sys.argv.index("--") + 1:][:3]
os.makedirs(folder, exist_ok=True)
s = bpy.context.scene
for f in map(int, F.split(",")):
    p = f"{folder}/{4000 + f}.png"
    if os.path.exists(p):
        continue
    s.frame_set(f)
    runpy.run_path(D + "/kic_look_garuda.py", run_name="__main__")
    print("GPU", LD.gpu(), flush=True)
    s.cycles.samples = int(sampel)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format, s.render.image_settings.color_depth = "PNG", "8"
    s.render.filepath = p
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("FRAME", f, round(time.time() - t, 1), "dtk", flush=True)
