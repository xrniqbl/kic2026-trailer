"""Potongan dekat sepatu dari gambar uji0."""
from PIL import Image

R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/uji/colab/"
S = Image.new("RGB", (1600, 900))
for i, n in enumerate((3002, 3004, 3038, 3037)):
    m = Image.open(f"{R}uji0/{n}.png").convert("RGB")
    S.paste(m.crop((180, 680, 580, 905)).resize((800, 450), Image.LANCZOS), (i % 2 * 800, i // 2 * 450))
S.save(R + "kaki_dekat.jpg", quality=92)
print("OK")
