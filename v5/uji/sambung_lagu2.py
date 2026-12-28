"""Titik terbaik untuk memundurkan lagu 6, 9, atau 15 detik di bagian tengah film: kemiripan di sekitar a dan a + L."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import stft
sr, x = wavfile.read("audio/song_long.wav")
m, hop = x.astype("f8").mean(1) / 32768, 240
f, t, Z = stft(m, sr, nperseg=4096, noverlap=4096 - hop)
A, e, fr = np.abs(Z), np.geomspace(40, 12000, 61), sr / hop
B = np.array([np.log1p(60 * A[(f >= a) & (f < b)].sum(0)) for a, b in zip(e, e[1:])])
O = np.maximum(0, np.diff(B, axis=1))
O -= O.mean(1, keepdims=True)


def mirip(X, a, b, w):
    n = int(w * fr)
    p, q = (X[:, int(k * fr) - n:int(k * fr) + n].ravel() for k in (a, b))
    return np.corrcoef(p - p.mean(), q - q.mean())[0, 1]


for L in (6., 9., 12., 15.):
    R = []
    for k in range(400):
        a = 16.79 + k * .375 / 2
        if a + L > 84:
            break
        R.append((round(mirip(O, a, a + L, 1.) + mirip(B, a, a + L, 1.) + .5 * mirip(O, a, a + L, 2.5), 3), round(a, 3), round(a + L, 3)))
    print("JEDA", L, sorted(R, reverse=True)[:7])
