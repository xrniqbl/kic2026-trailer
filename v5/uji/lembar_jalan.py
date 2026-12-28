import sys, glob
from PIL import Image
n = sys.argv[1]; f = sorted(glob.glob(f"v5/uji/mu/{n}_*.png")); print(len(f), "gambar")
if f:
    p = [f[i] for i in (0, 3, 6, 9, 18, 21, 24, 27) if i < len(f)]
    s = Image.new("RGB", (1920, 1280))
    for i, x in enumerate(p): s.paste(Image.open(x).convert("RGB"), (i % 4 * 480, i // 4 * 640))
    s.save(f"v5/uji/mu/{n}.jpg", quality=90)
