"""Ketepatan nada tiap alat musik, dan keseimbangan pita frekuensi intro dibanding lagu."""
import re, numpy as np
from scipy.io import wavfile
s = open("v5/scripts/musik.py", encoding="utf8").read(); exec(s[:s.index("# ---- suasana")])
def nada(x, n):
    x = x[int(.1 * SR):int(1.1 * SR)]; F = np.abs(np.fft.rfft(x * np.hanning(len(x)), 8 * SR)); f = np.fft.rfftfreq(8 * SR, 1 / SR); k = (f > hz(n) * .94) & (f < hz(n) * 1.06); return 1200 * np.log2(f[k][F[k].argmax()] / hz(n))
print("koto (sen)", {n: round(float(nada(koto(n), n)), 1) for n in (52, 56, 59, 63, 64, 68, 69)}); print("suling (sen)", {n: round(float(nada(suling(n, 1.6), n)), 1) for n in (63, 64, 68, 71)}); print("dawai (sen)", {n: round(float(nada(dawai(n, 3), n)), 1) for n in (32, 44, 56)})
_, F = wavfile.read("audio/film_v5b.wav"); F = F / 32768
def pita(a, b):
    x = F[int(a * SR):int(b * SR)].mean(1); P = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / SR); t = P.sum(); return {f"{p}-{q}": round(10 * np.log10(P[(f >= p) & (f < q)].sum() / t + 1e-9), 1) for p, q in ((20, 80), (80, 250), (250, 800), (800, 2500), (2500, 8000), (8000, 20000))}
for n, a, b in (("terbang", .3, 3.2), ("jalan", 3.3, 6.2), ("wajah", 6.3, 7.8), ("peti", 9, 12), ("lagu", 16.8, 30)): print(n, pita(a, b), "kiri-kanan dB", round(20 * np.log10(F[int(a * SR):int(b * SR), 0].std() / F[int(a * SR):int(b * SR), 1].std()), 1))
x = F.mean(1); d = np.abs(np.diff(x)); print("klik di sambungan", round(float(d[int(57.53 * SR):int(57.55 * SR)].max()), 3), "biasa", round(float(np.percentile(d[int(50 * SR):int(57 * SR)], 99.9)), 3), "| awal lagu", round(float(d[int(12.28 * SR):int(12.30 * SR)].max()), 3))
