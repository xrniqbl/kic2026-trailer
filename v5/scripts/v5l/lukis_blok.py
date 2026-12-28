"""Render contoh blok kota kic_blok.py di GPU Colab: lukis_blok.py -- <folder> <sampel>"""
import math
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
folder, sampel = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
runpy.run_path(D + "/kic_blok.py", run_name="__main__")
s = bpy.context.scene
print("GPU", LD.gpu(), flush=True)
s.cycles.samples = int(sampel)
s.render.image_settings.file_format = "PNG"
bpy.context.view_layer.update()
G = {o.name: o for o in s.objects if o.type == "EMPTY" and o.name.startswith("Gedung")}


def puncak(o):
    return max((c.matrix_world @ V(b)).z for c in o.children if c.name.startswith("Gedung") for b in c.bound_box)


def dekat(jenis):
    return min((o for n, o in G.items() if jenis in n), key=lambda o: abs(o.location.x) + .3 * abs(o.location.y))


pd, kb, lk = dekat("podium"), dekat("kembar"), dekat("lengkung")
sp = lambda o: math.copysign(1, o.location.x)
hl = next((o for o in s.objects if o.data and o.data.name == "Blok helipad"), pd).matrix_world.translation
K = [(1, tuple(s.camera.location), None, 24, 170),
     (2, (-150, -470, 210), (0, 20, 60), 30, 480),
     (3, (-sp(pd) * 12, pd.location.y - 46, 3.0), (pd.location.x - sp(pd) * 22, pd.location.y, 16), 26, 60),
     (4, (kb.location.x - sp(kb) * 85, kb.location.y - 60, .5 * puncak(kb)), (kb.location.x, kb.location.y, .55 * puncak(kb)), 40, 95),
     (5, tuple(hl + V((-44, -52, 34))), tuple(hl), 32, 76),
     (6, (lk.location.x - sp(lk) * 48, lk.location.y - 24, 42), (lk.location.x, lk.location.y, 46), 60, 40)]
os.makedirs(folder, exist_ok=True)
for n, a, b, lensa, fokus in K:
    p = f"{folder}/{1000 + n}.png"
    if os.path.exists(p):
        continue
    c = s.camera
    c.data.lens, c.data.dof.focus_distance = lensa, fokus
    c.location = a
    if b:
        c.rotation_euler = (V(b) - V(a)).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = p
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("FRAME", n, round(time.time() - t, 1), "dtk", flush=True)
