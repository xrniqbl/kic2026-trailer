"""Tandai gambar final yang harus dirender ulang dan bungkus skrip terbaru. Gambar lama dipindah, tidak dihapus.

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
