R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/"


def ubah(f, L):
    t = open(R + f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:80])
        t = t.replace(a, b)
    open(R + f, "w", encoding="utf8").write(t)


ubah("scripts/v5l/kic_stage.py", [
    # sudut burung tidak stabil saat ia hampir tepat di atas piala: sesudah KEJAR diteruskan dengan laju putar terakhir
    ("    while mulai < sa[i] + math.radians(200):", "    laju = (sa[i] - sa[i - int(12 * K)]) / int(12 * K)\n    sa = np.where(F <= F[i], sa, sa[i] + laju * (F - F[i]))\n    ra, za = np.where(F <= F[i], ra, ra[i]), np.where(F <= F[i], za, za[i])\n    while mulai < sa[i] + math.radians(200):"),
    ("        n = np.arange(0, int(1 + (TIBA - 1) * K), 3)\n", "        n = np.arange(0, int(1 + (TIBA - 1) * K))\n"),
    ("            for i, l in zip(n, Lb[::3]):\n                g[i:i + 3] = H.dorong(", "            for i, l in zip(n, Lb):\n                g[i] = H.dorong("),
    ("        for _ in range(30):\n", "        for _ in range(40):\n"),
    ("            P = P + lembut(g, 6 * K) * 1.3 *", "            P = P + lembut(g, 5 * K) * 1.5 *"),
])
ubah("uji/cek_stage.py", [("[round(float(x), 1) for x in v[::20]])", "[round(float(x), 1) for x in v[::10]])")])
print("DIUBAH")
