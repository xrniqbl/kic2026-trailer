"""Lorong 16 panji menuju stage, dari versi 4. Angka 1-16 diganti panji logo tim KIC 2026 (dari gambar_panji.py).

Pakai: blender -b --python v5/scripts/lorong.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> [awal akhir]
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
v = sys.argv[sys.argv.index("--") + 1:]
ROOT = v[0]
sys.path[:0] = [HERE, os.path.join(ROOT, "v3", "scripts"), os.path.join(ROOT, "blender")]
import bpy

N = 108
# urutan dari panji terdekat ke stage; wakil Indonesia (2-5) di baris yang paling lama terlihat
URUT = (12, 13, 6, 9, 2, 3, 4, 5, 10, 0, 7, 1, 14, 15, 8, 11)


def main():
    dst, width, samples, step = v[1], *(int(x) for x in v[2:5])
    q0, q1 = (int(v[5]), int(v[6])) if len(v) > 6 else (0, N)
    os.makedirs(dst, exist_ok=True)
    import assets as A
    import forest
    import kertas
    import venue3d as VN
    VN.crowd = lambda *a, **k: (lambda f: None)
    tulis = VN.text

    def panji(body, font, size, loc, material, extrude=.02, rot=(0, 0, 0)):
        """Angka diganti gambar panji selebar kainnya; teks lain tetap."""
        if not body.isdigit():
            return tulis(body, font, size, loc, material, extrude, rot)
        t, sx, y = URUT[int(body) - 1], (1 if loc[0] > 0 else -1), loc[1]
        m, _, _ = VN.picture(f"tim{t:02d}", [f"{ROOT}/v5/aset/panji/tim{t:02d}.png"], .85)
        x, d = sx * 2.868, -sx * .725
        return VN.screen("panji", m, [(x, y - d, .63), (x, y + d, .63), (x, y + d, 4.87), (x, y - d, 4.87)])
    VN.text = panji
    A.reset()
    s = forest.setup(samples, width, width * 9 // 16)
    s.eevee.volumetric_end = 40
    kertas.gpu(s, samples)
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 97
    s.render.use_persistent_data = True
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .3
    frame, _ = VN.build_stage(ROOT, "desk")
    s.camera.data.dof.aperture_fstop = 8
    k = time.time()
    for x in kertas.urut(s, dst, q0, q1, step):
        kertas.ke(s, x + 1)
        kertas.buram(s, frame, x, x + 1, (*(o for o in bpy.data.objects if o.name.startswith("trophy3d")),))
        bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk")


main()
