"""Cari foto yang nyaris sama di antara foto pilihan dinding kenangan."""
import numpy as np, itertools
from PIL import Image
L = "kctcam2_30 kis31_25 bkcall_03 kis8_28 bkc2_03 kis31_04 kct_03 bkc2_07 kis31_09 kct_05 bkc2_09 kis31_17 kct_08 bkc2_14 kis31_18 kct_10 bkc2_16 kct_18 bkc2_22 kis31_26 kct_26 bkc2_29 kis31_27 kct_28 bkc2_33 kis31_30 kct_31".split()
s = Image.new("RGB", (1400, 640))
for i, n in enumerate(L):
    im = Image.open(f"assets/photos/{n}.jpg").convert("RGB").resize((195, 130)); s.paste(im, (i % 7 * 200, i // 7 * 158))
    from PIL import ImageDraw; ImageDraw.Draw(s).text((i % 7 * 200 + 4, i // 7 * 158 + 132), n)
s.save("v5/uji/foto_pilihan.jpg")
