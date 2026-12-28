import sys, glob
from PIL import Image
n, ref = sys.argv[1], sys.argv[2]
f = sorted(glob.glob(f"v5/uji/km/{n}_*.png"))
r = Image.open(ref).convert("RGB"); r.thumbnail((700, 700))
s = Image.new("RGB", (2100, 1400)); s.paste(r, (0, 0))
for i, x in enumerate(f[:5], 1): s.paste(Image.open(x).convert("RGB").resize((700, 700)), (i % 3 * 700, i // 3 * 700))
s.save(f"v5/uji/km/{n}.jpg", quality=90); print(len(f), "gambar")
