"""Kehalusan gerak antar-gambar yang berurutan: gambar kembar (berhenti sekejap), lonjakan, dan kedip terang."""
import cv2, glob, os, sys, numpy as np
for d in sys.argv[1:] or sorted(os.listdir("v5/hasil_final")):
    F = {int(x[-9:-4]): x for x in glob.glob(f"v5/hasil_final/{d}/*.jpg")}; G = []; lama = None
    for j in sorted(F):
        im = cv2.resize(cv2.imread(F[j]), (480, 270), interpolation=cv2.INTER_AREA)[:, :, 1]
        if lama is not None and lama[0] == j - 1:
            fl = cv2.calcOpticalFlowFarneback(lama[1], im, None, .5, 3, 21, 3, 5, 1.2, 0)
            G.append((j, 4 * float(np.linalg.norm(fl, axis=2).mean()), float(im.mean()) - float(lama[1].mean()), float(np.abs(im.astype("f4") - lama[1]).mean())))
        lama = (j, im)
    if len(G) < 8: print(d, "belum cukup berurutan", len(G)); continue
    v = np.array([g[1] for g in G]); m = np.array([np.median(v[max(0, i - 4):i + 5]) for i in range(len(v))])
    print(f"{d:10s} pasangan {len(G):4d} gerak piksel med {np.median(v):.2f} maks {v.max():.2f} | kembar", [g[0] for g in G if g[3] < .05][:6], "| lonjakan", [(g[0], round(g[1], 1), round(float(y), 1)) for g, y in zip(G, m) if g[1] > 2 * y + 1.5][:8], "| tersendat", [(g[0], round(g[1], 2), round(float(y), 2)) for g, y in zip(G, m) if g[1] < .4 * y - .15][:8], "| kedip", [(g[0], round(g[2], 1)) for g in G if abs(g[2]) > 6][:6])
