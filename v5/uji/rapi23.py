"""Fase 2 bisa membawa skrip yang diperbaiki dan mengulang hanya gambar yang terkena perbaikan."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/colab/final_perintah.py", [
    ('        env = {**os.environ, "SAMPEL"', '''        if fase != "1":                              # paket unduhan fase lama tidak boleh menimpa gambar perbaikan
            for z in glob.glob("/content/unduh/*.zip"):
                if os.path.basename(z).startswith("b1_"):
                    os.remove(z)
        n = 0
        for x in open("/content/buang.txt").read().split() if os.path.exists("/content/buang.txt") else []:
            f = "/content/final/" + x
            if ".." not in x and os.path.exists(f):
                os.remove(f)
                n += 1
        if os.path.exists("/content/buang.txt"):
            os.remove("/content/buang.txt")
        if os.path.exists("/content/perbaikan.zip"):
            import zipfile
            zipfile.ZipFile("/content/perbaikan.zip").extractall("/content/kirim")
            os.remove("/content/perbaikan.zip")
        print("gambar lama dibuang", n)
        env = {**os.environ, "SAMPEL"'''),
])
edit("v5/colab/final_kendali.py", [
    ('def mulai():\n    open(D + "/sudah.txt", "w").write("\n".join(sorted(punya())))\n', '''def mulai():
    open(D + "/sudah.txt", "w").write("\n".join(sorted(punya())))
    for n in ("buang.txt", "perbaikan.zip"):          # dibuat oleh ganti_gambar.py
        if os.path.exists(f"{D}/{n}") and not kirim(f"{D}/{n}", "/content/" + n):
            return False
'''),
    ('''        baru = [z for z in x["zip"] if z not in selesai]
''', '''        x["zip"] = {z: b for z, b in x["zip"].items() if z.startswith(f"b{FASE}_")}
        baru = [z for z in x["zip"] if z not in selesai]
'''),
])
open("v5/colab/ganti_gambar.py", "w", encoding="utf8", newline="\n").write('''"""Tandai gambar final yang harus dirender ulang dan bungkus skrip terbaru. Gambar lama dipindah, tidak dihapus.

Pakai dari folder proyek: python v5/colab/ganti_gambar.py kotak:151:187 [adegan:awal:akhir ...]   (frame 24 fps)
"""
import glob
import math
import os
import shutil
import sys
import time
import zipfile

A, D = "v5/hasil_final", f"v5/hasil_final_diganti_{time.strftime('%m%d_%H%M%S')}"
B = []
for x in sys.argv[1:]:
    n, a, b = x.split(":")
    a, b = (math.ceil(float(q) * 2.5 - 1e-6) for q in (a, b))
    B += [f"{n}/{j:05d}.jpg" for j in range(a, b)]
pindah = 0
for f in B:
    if os.path.exists(f"{A}/{f}"):
        os.makedirs(os.path.dirname(f"{D}/{f}"), exist_ok=True)
        shutil.move(f"{A}/{f}", f"{D}/{f}")
        pindah += 1
open("v5/colab/buang.txt", "w").write("\n".join(B))
with zipfile.ZipFile("v5/colab/perbaikan.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(glob.glob("v5/scripts/*.py")):
        z.write(f, f.replace(os.sep, "/"))
print("ditandai", len(B), "dipindah", pindah)
''')
print("rapi23 ok")
