"""Unduh elevasi nyata pegunungan karst Yangshuo, Guilin (AWS Terrain Tiles, data terbuka) menjadi satu peta tinggi.

Pakai dari folder proyek: python -I v5/scripts/ambil_gunung.py  -> v5/dl/nyata/gunung/tinggi.npy dan lihat.jpg
"""
import io
import math
import os
import urllib.request

import numpy as np
from PIL import Image

Z, LAT, LON, K = 13, 24.80, 110.50, 4            # K x K ubin, sekitar 4,4 km per ubin
D = "v5/dl/nyata/gunung"
os.makedirs(D, exist_ok=True)
n = 2 ** Z
x = (LON + 180) / 360 * n
y = (1 - math.asinh(math.tan(math.radians(LAT))) / math.pi) / 2 * n
x0, y0 = round(x) - K // 2, round(y) - K // 2
H = np.zeros((256 * K, 256 * K), "f4")
for j in range(K):
    for i in range(K):
        u = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x0 + i}/{y0 + j}.png"
        d = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "HOKBandungTrailer/1.0"}), timeout=60).read()
        p = np.asarray(Image.open(io.BytesIO(d)).convert("RGB")).astype("f4")
        H[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] = p[..., 0] * 256 + p[..., 1] + p[..., 2] / 256 - 32768
m = 156543.03 * math.cos(math.radians(LAT)) / n
np.save(f"{D}/tinggi.npy", H)
g = np.clip((H - np.percentile(H, 1)) / (np.percentile(H, 99.7) - np.percentile(H, 1)), 0, 1)
Image.fromarray((g * 255).astype("u1")).save(f"{D}/lihat.jpg")
print("GUNUNG", H.shape, "meter per titik %.1f" % m, "tinggi", H.min(), np.median(H), H.max())
