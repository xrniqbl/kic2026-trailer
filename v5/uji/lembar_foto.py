import glob
from PIL import Image, ImageDraw
L = sorted(glob.glob("v5/ref/bangunan/tennis_*.jpg")) + ["v5/ref/bangunan/tg_0.jpg"]
S = Image.new("RGB", (1920, 1200))
for i, f in enumerate(L):
    m = Image.open(f).convert("RGB"); print(f, m.size); m.thumbnail((640, 400)); S.paste(m, (i % 3 * 640, i // 3 * 400)); ImageDraw.Draw(S).text((i % 3 * 640 + 8, i // 3 * 400 + 8), f[-12:], fill=(255, 0, 0))
S.save("v5/uji/colab/foto_tennis.jpg", quality=90)
