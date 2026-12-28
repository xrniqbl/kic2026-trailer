"""Baju penonton: logo bawaan dihapus, warna diganti hanya di bagian atas, sebagian memakai logo HOK Bandung.
Pakai dari folder proyek: python v5/scripts/baju.py  -> v5/aset/baju/<nomor>.png"""
import glob, os
import cv2
import numpy as np
from PIL import Image
os.makedirs("v5/aset/baju", exist_ok=True)
logo = Image.open("assets/logo/hokbdg_white.png").convert("RGBA")
# nomor orang: (baju, warna atasan, pusat logo di tekstur 0..1, putaran logo, pakai logo HOK)
SET = {0: ("male_casualsuit04", (18, 40, 120), (.558, .165), 0, True), 1: ("female_casualsuit01", (176, 178, 186), (.79, .235), 90, False), 3: ("female_casualsuit02", (150, 34, 44), (.79, .235), 90, False),
       4: ("male_casualsuit02", (22, 22, 28), (.558, .165), 0, True), 6: ("female_casualsuit01", (86, 40, 130), (.79, .235), 90, False), 7: ("male_casualsuit06", (30, 74, 92), (.53, .165), 0, True)}
for i, (name, col, at, turn, hok) in SET.items():
    f = glob.glob(f"v5/dl/orang/clothes/{name}/*diffuse*.png")[0]
    im = cv2.imread(f, cv2.IMREAD_COLOR)
    im = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA)
    h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
    H, S, V = h[..., 0], h[..., 1], h[..., 2]
    if name == "male_casualsuit06":
        top = np.zeros(im.shape[:2], bool); top[:420] = True
        shade = np.where(S > 40, 205, V) / 212.
    else:
        blue = (H > 96) & (H < 118) & (S > 128) & (V > 70)      # kain biru rata
        orange = (H > 4) & (H < 24) & (S > 150)
        ring = np.zeros(im.shape[:2], bool)
        if at:
            x, y = int(at[0] * 1024), int(at[1] * 1024)
            ring[max(0, y - 90):y + 90, max(0, x - 90):x + 90] = True
        zone = np.zeros(im.shape[:2], bool); zone[:425] = True; zone[560:, 700:] = name.startswith('female') or name == 'male_casualsuit02'
        zone[430:, :700] = False
        top = (blue | orange | ring) & (zone | (H < 24) & orange)
        shade = np.where(orange | ring, 150, V) / 150.
        shade = cv2.GaussianBlur(shade.astype(np.float32), (0, 0), 1.2)
    out = im.astype(np.float32)
    c = np.array(col[::-1], np.float32)
    out[top] = (c[None] * np.clip(shade[top], .35, 1.35)[:, None])
    if name != "male_casualsuit06" and not name.startswith("female_sport"):
        trim = top & (H > 4) & (H < 24) & (S > 150) & ~ring
        out[trim] = c * .55
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)[..., ::-1])
    if hok and at:
        w = 118
        g = logo.resize((w, int(w * logo.height / logo.width)), Image.LANCZOS).rotate(turn, expand=True)
        im.paste(g, (int(at[0] * 1024 - g.width / 2), int(at[1] * 1024 - g.height / 2)), g)
    im.save(f"v5/aset/baju/{i}.png")
S = Image.new("RGB", (1500, 1000))
for k, i in enumerate(SET):
    S.paste(Image.open(f"v5/aset/baju/{i}.png").resize((500, 500)), (k % 3 * 500, k // 3 * 500))
S.save("v5/uji/baju2.jpg"); print("baju", len(SET))
