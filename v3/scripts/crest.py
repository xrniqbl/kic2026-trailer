"""Lambang HOK Bandung dari Downloads menjadi putih, transparan, dan tajam (tinggi 4096 piksel)."""
import cv2
import numpy as np
from PIL import Image

a = np.array(Image.open("C:/Users/Iqbal/Downloads/logohokbdg.png").convert("RGBA")).astype(np.float32)
al = a[..., 3] / 255
ys, xs = np.where(al > .5)
al = al[ys.min() - 6:ys.max() + 7, xs.min() - 6:xs.max() + 7]
rgb = a[ys.min() - 6:ys.max() + 7, xs.min() - 6:xs.max() + 7, :3]
dark = (rgb.max(2) < 60) & (al > .5)
print("lambang", al.shape, "piksel hitam", int(dark.sum()))
k = 4096 / al.shape[0]


def sharp(m):
    m = cv2.resize(m.astype(np.float32), None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    m = cv2.GaussianBlur(m, (0, 0), k * .45)
    return np.clip((m - .5) * 5 + .5, 0, 1)


full, sym = sharp(al), sharp(dark)
# simbol hitam di tengah diberi celah supaya tetap terbaca setelah semuanya putih
r = int(k * 2.2)
near = cv2.dilate(sym, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
out = np.maximum(np.clip(full - near, 0, 1), sym)
o = np.full((*out.shape, 4), 255, np.uint8)
o[..., 3] = (out * 255).astype(np.uint8)
o = np.pad(o, ((40, 40), (40, 40), (0, 0)), constant_values=0)
o[..., :3] = 255
Image.fromarray(o).save("assets/logo/hokbdg_white.png")
c = np.full((*o.shape[:2], 3), (90, 14, 20), np.float32)
m = o[..., 3:] / 255
Image.fromarray((c * (1 - m) + 255 * m).astype(np.uint8)).resize((o.shape[1] // 3, o.shape[0] // 3), Image.LANCZOS).save("v3/test/logo/crest.jpg", quality=92)
print("jadi", o.shape)
