"""Cari tempat terbaik mengulang 4 bar lagu di dalam rentang arena: titik a yang paling mirip dengan titik a + 6 detik."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import stft
sr, x = wavfile.read("audio/song_long.wav"); m = x.astype("f8").mean(1) / 32768; hop = 240
f, t, Z = stft(m, sr, nperseg=4096, noverlap=4096 - hop); A = np.abs(Z); e = np.geomspace(40, 12000, 61)
B = np.array([np.log1p(60 * A[(f >= a) & (f < b)].sum(0)) for a, b in zip(e, e[1:])]); O = np.maximum(0, np.diff(B, axis=1)); O -= O.mean(1, keepdims=True); fr = sr / hop
def mirip(X, a, b, w):
    n = int(w * fr); p, q = (X[:, int(k * fr) - n:int(k * fr) + n].ravel() for k in (a, b)); return np.corrcoef(p - p.mean(), q - q.mean())[0, 1]
R = []
for L in (6.0,):
    for k in np.arange(0, 140):
        a = 44.79 + k * .375 / 1
        if a + L > 66: break
        R.append((round(mirip(O, a, a + L, 1.) + mirip(B, a, a + L, 1.) + .5 * mirip(O, a, a + L, 2.5), 3), round(a, 3), round(a + L, 3), round(mirip(O, a, a + L, 1.), 2), round(mirip(B, a, a + L, 1.), 2)))
for r in sorted(R, reverse=True)[:8]: print(r)
sr2, y = wavfile.read("sources/song/song.wav"); print("lagu utuh", sr2, len(y) / sr2)
