"""Periksa film final per gambar: gambar kembar, sendatan, lonjakan di luar pergantian adegan, dan lembar contoh."""
import cv2, sys, numpy as np
from PIL import Image
c = cv2.VideoCapture(sys.argv[1]); G = []; p = None; n = 0; T = []; S = {}
W = [.8, 2.2, 4.8, 7.0, 9.5, 12.2, 13.6, 14.6, 16.2, 19, 23, 28, 32, 38, 43, 48, 50, 51.8, 52.4, 53.6, 55.5, 58, 60.5, 62.5, 65, 67, 69.5, 71.5, 73.2, 75, 77, 79, 80.5, 82, 86, 95]
E = {round(t * 60): t for t in W}
while True:
    ok, im = c.read()
    if not ok: break
    if n in E: S[n] = cv2.resize(im, (640, 360), interpolation=cv2.INTER_AREA)
    k = cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA)[:, :, 1].astype("f4")
    if p is not None: G.append((n, float(np.abs(k - p).mean())))
    if n % 60 == 0: T.append((n // 60, round(cv2.Laplacian(im[:, :, 1], cv2.CV_64F).var())))
    p = k; n += 1
v = np.array([g[1] for g in G]); m = np.array([np.median(v[max(0, i - 5):i + 6]) for i in range(len(v))])
print("gambar", n, "| kembar", [round(g[0] / 60, 2) for g in G if g[1] < .02][:12])
print("lonjakan (detik)", [(round(g[0] / 60, 2), round(g[1], 1)) for g, y in zip(G, m) if g[1] > 3 * y + 6][:20])
print("sendat (detik)", [(round(g[0] / 60, 2), round(g[1], 2), round(float(y), 2)) for g, y in zip(G, m) if g[1] < .3 * y - .3][:20])
print("tajam per detik", T)
K = sorted(S); s = Image.new("RGB", (1920, 360 * 12))
for i, k in enumerate(K): s.paste(Image.fromarray(S[k][:, :, ::-1]), (i % 3 * 640, i // 3 * 360))
s.crop((0, 0, 1920, 2160)).save("v5/uji/film_A.jpg", quality=90); s.crop((0, 2160, 1920, 4320)).save("v5/uji/film_B.jpg", quality=90)
