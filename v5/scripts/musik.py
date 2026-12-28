"""Suara film: soundtrack intro buatan sendiri (disintesis, tanpa sampel) sampai peti terbuka, hening sekejap, lalu lagu KIC masuk tepat saat tersedot.

Nada dasar G# minor dan ketukan .375 detik, sama dengan lagunya, supaya potongannya terasa disengaja.
Pakai dari folder proyek: python v5/scripts/musik.py  -> audio/film_v5d.wav dan audio/intro_sendiri.wav
"""
import json
import os

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR, BUKA, AKHIR = 48000, 12.29, 115.95        # peti terbuka; panjang film
HENING = 12.04                                # musik intro dipotong di sini
KETUK, FASE = .375, .29
ULANG = ((22.79, 16.79), (57.54, 51.54), (70.79, 64.79))      # lagu mundur 4 bar di tiga tempat yang bunyinya paling mirip, untuk dinding foto, arena, dan Garuda
r = np.random.default_rng(2026)
N = int(SR * (BUKA + 4))
kering, basah = np.zeros((N, 2)), np.zeros((N, 2))
hz = lambda n: 440 * 2 ** ((n - 69) / 12)      # nomor MIDI; G#3 = 56


def saring(x, jenis, f, orde=2):
    return sosfilt(butter(orde, np.array(f) / (SR / 2), jenis, output="sos"), x, axis=0)


def taruh(x, t, kuat=1., arah=0., gema=.3):
    """arah -1 kiri .. 1 kanan; gema = bagian yang masuk ruang."""
    i = int(t * SR)
    x = x[:max(0, N - i)]
    s = np.stack([x * np.cos((arah + 1) * np.pi / 4), x * np.sin((arah + 1) * np.pi / 4)], 1) * kuat * 1.41
    kering[i:i + len(x)] += s * (1 - gema)
    basah[i:i + len(x)] += s * gema


def koto(n, lama=2.6, keras=1.):
    """Senar dipetik (Karplus-Strong), dengan tekukan nada kecil di awal."""
    f = hz(n)
    p = SR / f
    L = int(p)
    b = saring(r.uniform(-1, 1, L), "low", 2600 + 5200 * keras, 1)
    b -= b.mean()
    b -= np.roll(b, int(L * .18)) * .8                       # dipetik dekat jembatan
    M = int(lama * SR)
    y = np.empty(M)
    y[:L] = b
    redam = .9968 - .0011 * (f / 400)
    blok = L - 1
    for i in range(L, M, blok):
        k = min(blok, M - i)
        y[i:i + k] = redam * (.5 * y[i - L:i - L + k] + .5 * y[i - L + 1:i - L + 1 + k]) if i > L else redam * .5 * (y[:k] + y[1:k + 1])
    t = np.arange(M) / SR
    geser = 2 ** (-(6 + .55 * (n - 52)) / 1200) + .006 * np.exp(-t * 16)      # selisih nada senar buatan ini diukur lalu dikoreksi
    x = np.interp(np.cumsum(geser * ((L + .5) / p)), np.arange(M), y, right=0)
    tubuh = saring(x, "band", (180, 900), 1) * .6
    x = (x + tubuh) * np.minimum(1, t * 900) * np.minimum(1, (lama - t) * 6)
    return x / np.abs(x).max()


def taiko(f=58, lama=1.5, kulit=.5):
    t = np.arange(int(lama * SR)) / SR
    ph = 2 * np.pi * np.cumsum(f * (1 + 1.5 * np.exp(-t * 32))) / SR
    x = np.sin(ph) * np.exp(-t * 3.6) + .45 * np.sin(1.593 * ph + .4) * np.exp(-t * 8) + .22 * np.sin(2.14 * ph) * np.exp(-t * 13)
    return np.tanh(1.5 * (x + kulit * saring(r.normal(size=len(t)), "band", (220, 2400), 1) * np.exp(-t * 58)))


def suling(nada, lama, napas=.16):
    """Suling bambu: nada meluncur masuk, getaran tumbuh, dan suara napas."""
    t = np.arange(int(lama * SR)) / SR
    f = hz(nada) * 2 ** ((-1.1 * np.exp(-t * 9) + .16 * np.minimum(1, t / 1.2) * np.sin(2 * np.pi * (4.6 + .5 * t) * t)) / 12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    a = np.minimum(1, t / .16) * np.minimum(1, (lama - t) / .5) * (.82 + .18 * np.sin(2 * np.pi * .43 * t + 1))
    u = saring(r.normal(size=len(t)), "band", (hz(nada) * .9, min(9000, hz(nada) * 3.2)), 1)
    return a * (np.sin(ph) + .30 * np.sin(2 * ph) + .10 * np.sin(3 * ph) + napas * u * 2.2 * (1 + 1.6 * np.exp(-t * 10)))


def dawai(nada, lama, naik=1.2, turun=1.2, f=1400):
    """Bentangan gesek rendah: beberapa gelombang yang sedikit sumbang satu sama lain."""
    t = np.arange(int(lama * SR)) / SR
    x = sum(2 * ((hz(nada) * 2 ** (c / 1200) * t + p) % 1) - 1 for c, p in ((-9, .1), (-4, .6), (0, .3), (5, .8), (10, .45)))
    return saring(x, "low", f, 3) * np.minimum(1, t / naik) * np.minimum(1, (lama - t) / turun) / 4


def angin(lama):
    n = int(lama * SR)
    t = np.arange(n) / SR
    x = np.zeros((n, 2))
    for c in range(2):
        d = r.normal(size=n)
        for f, k, w in ((320, 1., .11), (700, .5, .17), (1500, .17, .23)):
            x[:, c] += k * saring(d, "band", (f * .72, f * 1.35), 1) * (.5 + .5 * np.sin(2 * np.pi * w * t + c * .9 + f)) ** 1.4
    return x


# ---- suasana: angin malam dan dengung rendah
a = angin(BUKA)
t = np.arange(len(a)) / SR
kering[:len(a)] += a * (.20 * np.minimum(1, t / 1.2) * (1 - .45 * np.clip((t - 3) / 3, 0, 1)))[:, None]
for n, k in ((32, .30), (39, .15), (44, .10)):                    # G#1, D#2, G#2
    taruh(dawai(n, BUKA, 2.2, .1, 520), 0, k, 0, .35)

# ---- terbang ke reruntuhan: gong jauh, suling, petikan jarang
taruh(taiko(41, 3.4, .25), FASE, .75, 0, .55)
g = np.arange(int(5 * SR)) / SR
gong = sum(k * np.sin(2 * np.pi * f * g + 3 * np.sin(2 * np.pi * .7 * g) * .02) * np.exp(-g * d) for f, k, d in ((103.8, 1, .55), (155.9, .6, .8), (211, .45, 1.1), (287, .30, 1.5), (402, .2, 2.2), (611, .12, 3)))
taruh(gong * np.minimum(1, g * 60), FASE, .16, 0, .6)
taruh(suling(68, 1.75), FASE + 4 * KETUK * .5, .20, .25, .6)       # G#4 E4 D#4: tangga nada in, khas Jepang
taruh(suling(64, 1.0), FASE + 4.5 * KETUK + .35, .15, .25, .6)
taruh(suling(63, 1.9), FASE + 7 * KETUK + .1, .19, .25, .6)
# ---- berjalan: motif koto tiap setengah ketukan, dentum pelan di ketukan 1
motif = [(8, 56), (9, 63), (10, 64), (11.5, 63), (12, 68), (13, 64), (14, 63), (15, 57), (15.5, 56),
         (16, 56), (17, 63), (18, 64), (19, 68), (19.5, 69), (20, 68), (21, 64), (22, 63), (23, 64), (23.5, 63),
         (24, 52), (25, 59), (26, 64), (27, 63), (28, 57), (29, 64), (30, 63), (31, 57)]
for q, n in motif:
    taruh(koto(n, 2.4, .55 + .3 * (q % 4 == 0)), FASE + q * KETUK + r.uniform(-.006, .009), .30 if q % 4 == 0 else .21, -.35 + .02 * (n - 60), .38)
for q, k in ((8, .62), (12, .34), (16, .66), (20, .38), (22.5, .22), (24, .70), (26, .28), (28, .50), (30, .36)):
    taruh(taiko(52 if q % 8 == 0 else 60), FASE + q * KETUK, k, .08, .40)
taruh(dawai(56, 3.4, 1.4, 1.2, 900), 6.29, .13, -.2, .5)           # wajah hero: gesek naik, suling menjawab
taruh(dawai(63, 3.2, 1.4, 1.2, 1100), 6.29, .09, .3, .5)
taruh(suling(71, 1.5), 6.42, .16, .3, .6)

# ---- langkah kaki di batu basah, waktunya dari gerak hero
L = json.load(open("v5/hasil/langkah.json")) if os.path.exists("v5/hasil/langkah.json") else []
for i, x in enumerate(L):
    n = int(.22 * SR)
    e = np.arange(n) / SR
    k = saring(r.normal(size=n), "band", (170, 900), 1) * np.exp(-e * 42) + .30 * saring(r.normal(size=n), "band", (1800, 6000), 1) * np.exp(-e * 70) * (e > .012) + .9 * np.sin(2 * np.pi * 88 * e) * np.exp(-e * 60)
    taruh(k, x, .17, -.12 if i % 2 else .12, .30)

# ---- di depan peti: denyut makin rapat, tutup berderit, lalu tarikan panjang ke atas
for n, k in ((44, .16), (51, .12), (56, .10), (57, .055)):         # A di atas G#: tegang
    taruh(dawai(n, HENING - 8.9, 2.4, .05, 1300), 8.9, k, (n - 50) * .03, .35)
q, x = 8.99, .75
while q < HENING - .12:
    m = (q - 8.99) / (HENING - 8.99)
    taruh(taiko(50 + 16 * m, .9), q, .28 + .52 * m, .25 * (-1) ** int(q * 9), .28)
    q += x
    x = max(KETUK / 4, x * .80 if m > .30 else x)
e = np.arange(int(.85 * SR)) / SR                                  # derit engsel kayu
f = 210 + 120 * e + 34 * np.sin(2 * np.pi * 5.3 * e)
derit = saring(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (.4 + .6 * r.random(len(e))), "band", (420, 2600), 2) * np.sin(np.pi * np.clip(e / .85, 0, 1)) ** .7
taruh(derit, 11.16, .10, .2, .35)
m = int((HENING - 9.8) * SR)
u = np.linspace(0, 1, m)
tarik = np.zeros(m)
d = r.normal(size=m)
for a0 in range(0, m, 2400):                                       # derau yang saringannya naik
    f0 = 300 * 18 ** u[a0]
    b0 = max(0, a0 - 4800)
    tarik[a0:a0 + 2400] = saring(d[b0:a0 + 2400], "band", (f0 * .7, min(20000, f0 * 1.6)), 2)[a0 - b0:]
nada = sum(np.sin(2 * np.pi * np.cumsum(hz(n) * 2 ** (u ** 2.2)) / SR) for n in (56, 63, 68)) / 3
taruh(tarik * u ** 2.6 * .85 + nada * u ** 3 * .30, 9.8, .42, 0, .22)
for q, n in enumerate((56, 57, 63, 64, 68, 69, 75, 76, 80)):       # lari koto naik tepat sebelum hening
    taruh(koto(n, 1.2, .9), HENING - .12 - (8 - q) * KETUK / 4, .15 + .018 * q, -.4 + .1 * q, .25)

# ---- ruang: gema pelataran batu
n = int(2.6 * SR)
t = np.arange(n) / SR
ruang = np.stack([saring(r.normal(size=n), "low", 5200, 1) * np.exp(-t * 2.5) * np.minimum(1, t / .012) for _ in range(2)], 1)
ruang /= np.sqrt((ruang ** 2).sum(0))
gema = np.stack([fftconvolve(basah[:, c], ruang[:, c])[:N] for c in range(2)], 1)
I = saring(kering + gema * 1.15, "high", 30, 2)
I = I - .42 * saring(I, "low", 85, 1) + .75 * saring(I, "high", 1500, 1)      # melodi tetap terdengar di speaker kecil
t = np.arange(N) / SR
I *= np.where(t < HENING, 1, np.exp(-np.maximum(0, t - HENING) * 260))[:, None]      # terpotong bersih, termasuk gemanya
I = I[:int(BUKA * SR)]
I = np.tanh(I / np.percentile(np.abs(I), 99.95) * .95) * .74

# ---- lagu
sr, S = wavfile.read("audio/song_long.wav")
assert sr == SR
S = S.astype("f8") / 32768
x = int(.012 * SR)
w = np.sin(np.linspace(0, np.pi / 2, 2 * x))[:, None]
awal = int((BUKA - .004) * SR)
bagian, mulai = [], awal
for p, q in ULANG:
    p, q = int(p * SR), int(q * SR)
    bagian += [S[mulai:p - x], S[p - x:p + x] * w[::-1] + S[q - x:q + x] * w]
    mulai = q + x
lagu = np.vstack([*bagian, S[mulai:]])
lagu[:192] *= np.linspace(0, 1, 192)[:, None]
F = np.vstack([I[:awal], lagu])
F = F[:int(AKHIR * SR)]
F = np.vstack([F, np.zeros((max(0, int(AKHIR * SR) - len(F)), 2))])
for nama, d in (("film_v5d", F), ("intro_sendiri", I)):
    wavfile.write(f"audio/{nama}.wav", SR, (np.clip(d, -1, 1) * 32767).astype("i2"))
db = lambda a, b: round(20 * np.log10(np.sqrt((F[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-6), 1)
print("SUARA", round(len(F) / SR, 2), "detik | keras per 1,5 dtk", [db(k * 1.5 + .29, k * 1.5 + 1.79) for k in range(9)], "| hening", db(HENING + .05, BUKA - .01), "| puncak", round(np.abs(I).max(), 2), "| langkah", len(L))
