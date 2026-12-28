F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/kaki.py"
t = open(F, encoding="utf8").read()
L = [
    # jari kaki berubah halus saat kaki lepas dari lantai
    ("        jari = np.where(ujung < 0, ujung * (1 - .92 * kontak), ujung)      # tumit terangkat: jari kaki tetap rata di lantai\n",
     "        jari = halus(np.where(ujung < 0, ujung * (1 - .92 * kontak), ujung), 1.4)      # tumit terangkat: jari kaki tetap rata di lantai\n"),
    ("tinggi(S, f, 4.5) for S", "tinggi(S, f, LUTUT) for S"),
    ("ANGKAT = .045 ", "LUTUT = 8.0                    # tekukan lutut paling lurus; lutut manusia tidak terkunci saat berjalan\nANGKAT = .045 "),
    ("    RI = sk.rest[\"Hips\"].inverted()\n    for f, p in enumerate(P):\n", '''    RI = sk.rest["Hips"].inverted()
    # tekukan lutut dihaskan di dekat posisi lurus: di sana selisih beberapa milimeter saja sudah membuat lutut tersentak
    jangkau, geser = {}, 0
    for S, _ in SISI:
        d = np.array([np.linalg.norm(A[S][f][0] - pangkal[S][f] - [0, 0, dz[f]]) for f in range(n)])
        d = np.minimum(d, (la[S] + lb[S]) * .9996)
        k = np.degrees(np.arccos(np.clip((d * d - la[S] ** 2 - lb[S] ** 2) / (2 * la[S] * lb[S]), -1, 1)))
        w = 1 - ss(k, 20, 34)
        k = k * (1 - w) + halus(k, 1.3) * w
        baru = np.sqrt(la[S] ** 2 + lb[S] ** 2 + 2 * la[S] * lb[S] * np.cos(np.radians(k)))
        geser = max(geser, float(np.abs(baru - d).max()))
        jangkau[S] = baru
    for f, p in enumerate(P):
'''),
    ("            d = min(v.length, (la[S] + lb[S]) * .9996)\n", "            d = float(jangkau[S][f])\n"),
    ('round(100 * float(dz.max()), 1))\n', 'round(100 * float(dz.max()), 1), "| telapak bergeser maks mm", round(1000 * geser, 1))\n'),
]
for a, b in L:
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, b)
t = t.replace("dihaskan", "dihaluskan")
open(F, "w", encoding="utf8").write(t)
print("DIUBAH")
