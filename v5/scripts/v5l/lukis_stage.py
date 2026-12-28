"""Render contoh kic_stage.py di stage KIC film (Blender 5.3, GPU Colab).

blender -b --factory-startup --python lukis_stage.py -- <folder_proyek> <folder_hasil> <sampel> <frame,frame>
Dengan sampel 0 scene hanya dibangun dan dilaporkan, tanpa render (untuk pemeriksaan di laptop).
"""
import os
import runpy
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))
R, keluar, sampel, F = sys.argv[sys.argv.index("--") + 1:][:4]
sampel = int(sampel)
if sampel and not os.path.isdir("/content"):
    raise SystemExit("Render hanya di runtime Google Colab")
sys.path[:0] = [D, R + "/v5/scripts", R + "/v3/scripts", R + "/blender"]
import bpy

# fungsi stage film dipakai tanpa menjalankan bagian utamanya
sumber = open(R + "/v5/scripts/panggung.py", encoding="utf8").read()
assert sumber.rstrip().endswith("\nmain()")
PG = {"__file__": R + "/v5/scripts/panggung.py", "__name__": "panggung"}
sys.argv = ["x", "--", R, keluar, "1920", str(sampel), "1"]
exec(compile(sumber.rstrip()[:-6], "panggung.py", "exec"), PG)
import assets as A
import garuda as GA
import math

VN = PG["module"]()
A.reset()
s = bpy.context.scene
old, _ = VN.build_stage(R, "stage")
jalan = lambda y: .30 * math.sin(y * .35)
PG["fans"](lambda x, y: abs(x - jalan(y)) > .55, (-10.5, 10.5), (-16.5, -6.9), -1.15)
GA.atur(LAHIR=False, TIBA=7.5, DURASI=10.0)
rig, o, d = GA.bangun()
simpul = GA.bahan(o)
GA.gerakkan(rig, d, 1, 1.0)
rig.name = "Hero_Garuda"
next(x for x in bpy.data.objects if x.name.startswith("trophy3d")).name = "Piala_KIC"
old(1)
for f in ("kic_stage.py", "kic_grading.py"):
    runpy.run_path(D + "/" + f, run_name="__main__")
cam = s.camera
asli = [(k.type, k.target.name) for k in cam.constraints]
s.render.engine = "CYCLES"
c = s.cycles
c.samples, c.use_adaptive_sampling, c.use_denoising, c.max_bounces, c.transparent_max_bounces, c.volume_bounces = max(1, sampel), True, True, 8, 24, 1
c.sample_clamp_indirect = 8.0
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1920, 1080, 100
s.render.image_settings.file_format = "PNG"
print("STAGE SIAP", len(s.objects), "objek | kamera", cam.name, asli, flush=True)
if sampel:
    import kic_lookdev as LD
    print("GPU", LD.gpu(), flush=True)
os.makedirs(keluar, exist_ok=True)
for f in map(int, F.split(",")):
    p = f"{keluar}/{2000 + f}.png"
    if os.path.exists(p):
        continue
    s.camera = bpy.data.objects["KIC_Stage_Cam"]
    s.frame_set(f)
    lama = bpy.data.objects["KIC_Stage_Cam"]
    # frame() stage lama ikut menggerakkan lampu, layar, dan kameranya sendiri; kamera itu bukan kamera yang dipakai
    old(f - 1)
    for w, k in simpul:
        w.outputs[0].default_value = f / 24
    s.render.filepath = p
    t = time.time()
    if sampel:
        bpy.ops.render.render(write_still=True)
    print("FRAME", f, round(time.time() - t, 1), "dtk | mata", [round(x, 1) for x in lama.matrix_world.translation], "burung", [round(x, 1) for x in rig.matrix_world.translation], "skala", round(rig.scale.x, 2), flush=True)
