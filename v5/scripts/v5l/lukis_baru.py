"""Gambar uji di GPU Colab: tennis = stadion baru, malam = kic_malam_scbd.py di scene Garuda-Jakarta.

blender -b [scene.blend] --python lukis_baru.py -- <tennis|malam> <folder> <sampel>
"""
import os
import runpy
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import bpy
from mathutils import Vector as V

import kic_lookdev as LD

if not os.path.isdir("/content"):
    raise SystemExit("Hanya untuk runtime Google Colab")
apa, folder, sampel = sys.argv[sys.argv.index("--") + 1:][:3]
os.makedirs(folder, exist_ok=True)


def lukis(no):
    s = bpy.context.scene
    s.cycles.samples = int(sampel)
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1920, 1080, 100
    s.render.image_settings.file_format, s.render.image_settings.color_depth = "PNG", "8"
    s.render.filepath = f"{folder}/{no}.png"
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("FRAME", no, round(time.time() - t, 1), "dtk", flush=True)


if apa == "tennis":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    runpy.run_path(D + "/kic_tennis_indoor.py", run_name="__main__")
    print("GPU", LD.gpu(), flush=True)
    c = bpy.context.scene.camera
    lukis(5001)
    for no, a, b, lensa in ((5002, (-34, -74, 4.2), (4, -30, 10), 28), (5003, (-62, -52, 9), (-34, -26, 12.5), 45)):
        c.location, c.data.lens = a, lensa
        c.rotation_euler = (V(b) - V(a)).to_track_quat("-Z", "Y").to_euler()
        c.data.dof.focus_distance = (V(b) - V(a)).length
        lukis(no)
else:
    s = bpy.context.scene
    s.frame_set(440)
    runpy.run_path(D + "/kic_malam_scbd.py", run_name="__main__")
    print("GPU", LD.gpu(), flush=True)
    for f in map(int, os.environ.get("FRAME_MALAM", "385,440,500").split(",")):
        s.frame_set(f)
        lukis(6000 + f)
