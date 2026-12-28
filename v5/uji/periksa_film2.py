"""Periksa film v5c utuh: gambar kembar, sendatan, lonjakan, bagian hitam, dan lembar contoh tiap adegan. Pakai: python v5/uji/periksa_film2.py <mp4>"""
import sys
import cv2
import numpy as np
from PIL import Image
W = [.8, 2.6, 4.6, 6.8, 9.2, 11.8, 12.6, 14.0, 15.0, 17, 22, 28, 34, 38, 44, 47.5, 49.5, 51.5, 52.5, 53.3, 54.2, 55.2, 56.4, 57.6, 58.5, 59.4, 61, 63, 65, 67, 69, 70.4, 72.5, 77, 81.5, 85.5, 88, 90.5, 93, 95, 100, 107]
c, G, p, n, S, H = cv2.VideoCapture(sys.argv[1]), [], None, 0, {}, []
E = {round(t * 60): t for t in W}
while True:
    ok, im = c.read()
    if not ok:
        break
    if n in E:
        S[n] = cv2.resize(im, (640, 360), interpolation=cv2.INTER_AREA)
    k = cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA)[:, :, 1].astype("f4")
    H.append(float(k.mean()))
    if p is not None:
        G.append((n, float(np.abs(k - p).mean())))
    p = k
    n += 1
v = np.array([g[1] for g in G])
m = np.array([np.median(v[max(0, i - 5):i + 6]) for i in range(len(v))])
print("gambar", n, "| kembar", [round(g[0] / 60, 2) for g in G if g[1] < .02][:12])
print("hitam (detik)", [round(i / 60, 2) for i, h in enumerate(H) if h < 2][::6][:20])
print("lonjakan", [(round(g[0] / 60, 2), round(g[1], 1)) for g, y in zip(G, m) if g[1] > 3 * y + 6][:20])
print("sendat", [(round(g[0] / 60, 2), round(g[1], 2), round(float(y), 2)) for g, y in zip(G, m) if g[1] < .3 * y - .3][:20])
K = sorted(S)
for h in range(3):
    s = Image.new("RGB", (1920, 1800))
    for i, k in enumerate(K[h * 15:h * 15 + 15]):
        s.paste(Image.fromarray(S[k][:, :, ::-1]), (i % 3 * 640, i // 3 * 360))
    s.save(f"v5/uji/film5c_{h}.jpg", quality=90)
