"""Struktur lagu per bar (1,5 detik, awal .29): keras-lembut, bas, terang, nada dasar; dan bar mana yang bisa disambung."""
import numpy as np
from scipy.io import wavfile
sr, x = wavfile.read("audio/song_long.wav"); m = x.astype("f8").mean(1) / 32768; print("sr", sr, "durasi", round(len(m) / sr, 2))
B, P = 1.5, .29; N = int((len(m) / sr - P) / B); C = []; E = []
f = np.fft.rfftfreq(int(B * sr), 1 / sr); pc = (np.round(12 * np.log2(np.maximum(f, 1) / 440)) % 12).astype(int); k = (f > 80) & (f < 2000)
for b in range(N):
    s = m[int((P + b * B) * sr):][:int(B * sr)]; F = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2
    c = np.bincount(pc[k], F[k], 12); C.append(np.sqrt(c / c.sum())); E.append((20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-6), 10 * np.log10(F[f < 120].sum() + 1e-6), (F * f).sum() / F.sum()))
nama = "A A# B C C# D D# E F F# G G#".split()
for b in range(N): print(f"bar {b:2d} t={P + b * B:6.2f} rms {E[b][0]:6.1f} bas {E[b][1]:5.1f} terang {E[b][2]:5.0f}", " ".join(nama[i] for i in np.argsort(-C[b])[:4]))
t = sum(C); print("nada keseluruhan", [(nama[i], round(t[i], 2)) for i in np.argsort(-t)[:7]])
