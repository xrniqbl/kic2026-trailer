"""Gambar rangka hasil cek_terbang.py: tampak samping dan depan (bukan render 3D)."""
import json

import numpy as np
from PIL import Image, ImageDraw

D = json.load(open("C:/Users/Iqbal/Documents/kic2026-trailer/v5/uji/terbang.json"))
F = (1, 5, 9, 13, 17, 21, 25, 40, 75, 100, 125, 145, 158, 165, 172, 180, 188, 196, 200, 204, 208, 216, 226, 240)
W, H, K = 320, 300, 6
S = Image.new("RGB", (W * K, 2 * H * (len(F) // K)), (18, 20, 26))
g = ImageDraw.Draw(S)
for i, f in enumerate(F):
    x = D["pose"][f - 1]
    c = np.array(x["Spine"][0])
    for t, (a, nm) in enumerate(((1, "samping"), (0, "depan"))):
        ox, oy = (i % K) * W + W // 2, (i // K * 2 + t) * H + H // 2
        g.rectangle([ox - W // 2, oy - H // 2, ox + W // 2 - 1, oy + H // 2 - 1], outline=(50, 54, 64))
        g.text((ox - W // 2 + 6, oy - H // 2 + 4), f"{f} {nm}", fill=(230, 200, 90))
        k = 3.6
        if f > 150:
            y = oy - (22 - c[2]) * k
            g.line([ox - W // 2, y, ox + W // 2, y], fill=(90, 90, 100))
        for n, (p, q) in x.items():
            p, q = np.array(p) - c, np.array(q) - c
            w = (255, 190, 80) if ".R" in n else (90, 170, 255) if ".L" in n else (240, 240, 240)
            if "Leg" in n or "Talon" in n:
                w = (255, 110, 110) if ".R" in n else (200, 120, 255)
            g.line([ox + p[a] * k, oy - p[2] * k, ox + q[a] * k, oy - q[2] * k], fill=w, width=3)
S.save("C:/Users/Iqbal/Documents/kic2026-trailer/v5/uji/colab/terbang.png")
print(S.size)
