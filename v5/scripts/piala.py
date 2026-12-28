"""Piala KIC dari dekat di atas stage: hadiah (kamera mengitari, piala di kiri) dan piala (dari ukiran bawah naik lalu mundur, piala di kanan).

Pakai: blender -b --python v5/scripts/piala.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> <hadiah|piala> [awal akhir]
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
v = sys.argv[sys.argv.index("--") + 1:]
ROOT = v[0]
sys.path[:0] = [HERE, os.path.join(ROOT, "v3", "scripts"), os.path.join(ROOT, "blender")]
import bpy
from mathutils import Vector as V

N = 108


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def main():
    dst, width, samples, step, act = v[1], *(int(x) for x in v[2:5]), v[5]
    q0, q1 = (int(v[6]), int(v[7])) if len(v) > 7 else (0, N)
    os.makedirs(dst, exist_ok=True)
    import assets as A
    import forest
    import kertas
    import venue3d as VN
    VN.crowd = lambda *a, **k: (lambda f: None)
    A.reset()
    s = forest.setup(samples, width, width * 9 // 16)
    s.eevee.volumetric_end = 40
    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 3, 8
    kertas.gpu(s, samples)
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 97
    s.render.use_persistent_data = True
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .4
    old, _ = VN.build_stage(ROOT, "prize")
    cam = s.camera
    cup = tuple(o for o in bpy.data.objects if o.name.startswith("trophy3d"))

    def frame(f):
        old(f)
        u = f / N
        if act == "piala":
            e = 1 - (1 - min(1, max(0, u))) ** 2.2
            a, d = .62 - .50 * e, 1.75 + 1.05 * e
            cam.location = (d * math.sin(a), -d * math.cos(a), .92 + .42 * e)
            kanan = V((math.cos(a), math.sin(a), 0))
            t = V((0, 0, 1.02 + .30 * ss(u, 0, .8))) - kanan * (.34 + .20 * e)      # piala berada di sepertiga kanan
            cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
            cam.data.lens = 34
        cam.data.dof.focus_distance = (cam.location - V((0, 0, 1.25))).length - .12
        cam.data.dof.aperture_fstop = 5.
    k = time.time()
    for x in kertas.urut(s, dst, q0, q1, step):
        kertas.ke(s, x + 1)
        kertas.buram(s, frame, x, x + 1, cup)
        bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk")


main()
