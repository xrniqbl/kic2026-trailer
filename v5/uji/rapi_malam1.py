"""Lantai basah hanya mengenai lantai; lalu siapkan skrip dan tugas gambar uji uji4."""
import json
import os
import zipfile

R = "C:/Users/Iqbal/Documents/kic2026-trailer/"
F = R + "v5/scripts/v5l/sumber/kic_malam_scbd.py"
t = open(F, encoding="utf8").read()
L = [
("def basahkan(s, S):", "def basahkan(s, S, gedung):"),
("    M = {}\n    for o in s.objects:\n        if o.type == \"MESH\" and any(k in o.name.lower() for k in LANTAI):\n",
 "    M = {}\n    bukan = {x.name for x in gedung}\n    for o in s.objects:\n        n = o.name.lower()\n        if o.type == \"MESH\" and o.name not in bukan and any(k in n for k in LANTAI) and not any(k in n for k in (\"pohon\", \"tree\", \"tiang\", \"lampu\", \"lamp\", \"rumput\", \"grass\", \"bak \")):\n"),
("*basahkan(s, S))", "*basahkan(s, S, G))"),
]
for a, b in L:
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, b)
open(F, "w", encoding="utf8", newline="\n").write(t)
open(R + "v5/scripts/v5l/lukis_baru.py", "w", encoding="utf8", newline="\n").write('''"""Gambar uji di GPU Colab: tennis = stadion baru, malam = kic_malam_scbd.py di scene Garuda-Jakarta.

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
    for f in (385, 440, 500):
        s.frame_set(f)
        lukis(6000 + f)
''')
Z = R + "v5/hasil/v5l/baru.zip"
json.dump({"nama": "uji4", "kirim": {"v5/hasil/v5l/baru.zip": "/content/baru.zip"},
           "perintah": "set -e\nmkdir -p /content/uji4\ncd /content/v5l\npython3 -c \"import zipfile; zipfile.ZipFile('/content/baru.zip').extractall('.')\"\nB=/content/blender45/blender\n"
                       "$B -b --python-exit-code 1 --python lukis_baru.py -- tennis /content/uji4 64 || echo TENNIS GAGAL\n"
                       "$B -b --disable-autoexec Garuda.blend --python-exit-code 1 --python rakit.py -- /content/v5l/Garuda-uji4.blend\n"
                       "$B -b Garuda-uji4.blend --python-exit-code 1 --python lukis_baru.py -- malam /content/uji4 64",
           "ambil": ["/content/uji4/*.png"], "batas": 2400}, open(R + "v5/uji/tugas/uji4.json", "w", encoding="utf8"), indent=1)
exec(compile(open(R + "v5/scripts/v5l/sumber/bangun.py", encoding="utf8").read(), R + "v5/scripts/v5l/sumber/bangun.py", "exec"), {"__file__": R + "v5/scripts/v5l/sumber/bangun.py", "__name__": "__main__"})
S = R + "v5/scripts/v5l/"
with zipfile.ZipFile(Z, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(S)):
        if f.endswith((".py", ".json")) and f != "minta.py":
            z.write(S + f, f)
print("BARU.ZIP", round(os.path.getsize(Z) / 1e3), "KB")
