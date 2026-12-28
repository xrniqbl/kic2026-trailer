"""Rangkaian Garuda di Jakarta (langit, kota, Senayan) untuk film 60 fps, dirender Cycles di GPU Colab.

blender -b garuda.blend --python garuda_film.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> <awal> <akhir>
Awal dan akhir dalam frame 24 fps film (0..576). 24 detik film memutar frame scene 1..504, jadi gerak sedikit lebih lambat dan berat.
"""
import math
import os
import sys
import time

import bpy

if not os.path.isdir("/content"):
    raise SystemExit("Hanya untuk runtime Google Colab")
v = sys.argv[sys.argv.index("--") + 1:]
dst, lebar, langkah, q0, q1 = v[1], int(v[2]), int(v[4]), float(v[5]), float(v[6])
SAMPEL = int(os.environ.get("SAMPEL_GARUDA", "96"))
N, AKHIR = 1440, 503.4
sudah = set(open(os.environ["SUDAH"]).read().split()) if os.path.exists(os.environ.get("SUDAH", "")) else set()
os.makedirs(dst, exist_ok=True)
s = bpy.context.scene
p = bpy.context.preferences.addons["cycles"].preferences
for jenis in ("OPTIX", "CUDA"):
    p.compute_device_type = jenis
    p.refresh_devices()
    if any(d.type == jenis for d in p.devices):
        break
for d in p.devices:
    d.use = d.type == jenis
c = s.cycles
c.device, c.samples = "GPU", SAMPEL
c.denoiser, c.denoising_use_gpu = "OPENIMAGEDENOISE", True
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = lebar, lebar * 9 // 16, 100
s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 96
print("GARUDA", jenis, [d.name for d in p.devices if d.use], SAMPEL, flush=True)
gambar = [j for j in range(math.ceil(q0 * 2.5), min(N, math.ceil(q1 * 2.5))) if j % langkah == 0]
if os.environ.get("PILIH_GARUDA"):
    gambar = [int(x) for x in os.environ["PILIH_GARUDA"].split(",")]
nama = os.path.basename(dst.rstrip("/"))
for j in gambar:
    f = f"{dst}/{j:05d}.jpg"
    if os.path.exists(f) or f"{nama}/{j:05d}.jpg" in sudah:
        continue
    kunci = f + ".kerja"
    try:                                                       # beberapa proses boleh berbagi antrean yang sama
        os.close(os.open(kunci, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        if time.time() - os.path.getmtime(kunci) < 1500:
            continue
    x = 1 + j / (N - 1) * (AKHIR - 1)
    s.frame_set(int(x), subframe=x % 1)
    s.render.filepath = f[:-4] + ".sementara.jpg"
    t = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(f[:-4] + ".sementara.jpg", f)
    os.remove(kunci)
    print("GAMBAR", j, "frame", round(x, 2), s.camera.name, round(time.time() - t, 1), "dtk", flush=True)
