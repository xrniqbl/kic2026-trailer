"""Periksa gambar final: ukuran, gambar rusak, lonjakan gerak, ketajaman, dan lembar contoh tiap adegan."""
import cv2, glob, os, sys, numpy as np
from PIL import Image
L = sys.argv[1:] or sorted(os.listdir("v5/hasil_final"))
for d in L:
    f = sorted(glob.glob(f"v5/hasil_final/{d}/*.jpg")); no = [int(x[-9:-4]) for x in f]; I = []; T = []
    for x in f:
        im = cv2.imread(x)
        if im is None or im.shape != (1080, 1920, 3): print("RUSAK", x); continue
        T.append(cv2.Laplacian(im[:, :, 1], cv2.CV_64F).var()); I.append(cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA))
    langkah = min(b - a for a, b in zip(no, no[1:])); G = []
    for p, q, a, b in zip(I, I[1:], no, no[1:]):
        if b - a == langkah:
            fl = cv2.calcOpticalFlowFarneback(p[:, :, 1], q[:, :, 1], None, .5, 3, 21, 3, 5, 1.2, 0); G.append((b, float(np.linalg.norm(fl, axis=2).mean()) * 4, float(q.mean() - p.mean())))
    v = np.array([g[1] for g in G]); m = np.array([np.median(v[max(0, i - 3):i + 4]) for i in range(len(v))])
    print(f"{d:10s} {len(f):4d} gerak med {np.median(v):5.1f} maks {v.max():5.1f} | tajam min {min(T):4.0f} med {np.median(T):4.0f} | lonjakan", [(g[0], round(g[1], 1), round(y, 1)) for g, y in zip(G, m) if g[1] > 2.2 * y + 3][:6], "| kedip terang", [(g[0], round(g[2], 1)) for g in G if abs(g[2]) > 9][:6])
    s = Image.new("RGB", (1920, 720))
    for i in range(9 if False else 6): s.paste(Image.open(f[round(i * (len(f) - 1) / 5)]).resize((640, 360), Image.LANCZOS), (i % 3 * 640, i // 3 * 360))
    s.save(f"v5/uji/fin_{d}.jpg", quality=90)
