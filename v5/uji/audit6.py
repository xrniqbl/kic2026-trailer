"""Lembar audit: beberapa gambar ukuran besar per adegan dari gambar final yang ada (atau video v5 untuk yang belum)."""
import os
from PIL import Image
import glob
D = "v5/hasil_final"
P = {"A": [("intro", 60), ("intro", 200), ("kotak", 60), ("kotak", 230)], "B": [("kotak", 370), ("kenangan0", 80), ("kenangan0", 250), ("kenangan0", 420)],
     "C": [("arena", 20), ("arena", 180), ("arena", 344), ("lorong", 20)], "D": [("lorong", 240), ("hadiah", 60), ("hadiah", 230), ("piala", 60)],
     "E": [("piala", 240), ("panggung", 40), ("panggung", 200), ("panggung", 430)]}
for k, L in P.items():
    s = Image.new("RGB", (1920, 1080))
    for i, (n, j) in enumerate(L):
        F = sorted(glob.glob(f"{D}/{n}/*.jpg"))
        f = min(F, key=lambda f: abs(int(os.path.basename(f)[:-4]) - j))
        s.paste(Image.open(f).resize((960, 540), Image.LANCZOS), (i % 2 * 960, i // 2 * 540))
    s.save(f"v5/uji/audit6_{k}.jpg", quality=92)
