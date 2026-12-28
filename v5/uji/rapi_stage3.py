F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_stage.py"
t = open(F, encoding="utf8").read()
L = [
('    def dorong(self, T, sela):\n        """Geseran terkecil yang mengeluarkan titik T (n x 3) dari semua benda."""\n',
 '    def dorong(self, T, sela, badan=None):\n        """Geseran terkecil yang mengeluarkan titik T (n x 3) dari semua benda. badan = titik yang harus tetap di sisi asalnya."""\n'),
('''                turun, naik = (q - lo).max(0), (hi - q).max(0)       # geser semua titik ke sisi terdekat
                j = int(np.minimum(turun, naik).argmin())
                d = np.zeros(3)
                d[j] = naik[j] if naik[j] < turun[j] else -turun[j]
''', '''                turun, naik = (q - lo).max(0), (hi - q).max(0)       # geser semua titik ke sisi terdekat
                if badan is not None and np.any((badan < lo) | (badan > hi)):
                    turun, naik = np.full(3, 1e9), np.full(3, 1e9)   # sayap yang sudah tembus ditarik balik ke sisi badan
                    for j in range(3):
                        a, b = [i for i in range(3) if i != j]
                        w = T[(T[:, a] > lo[a]) & (T[:, a] < hi[a]) & (T[:, b] > lo[b]) & (T[:, b] < hi[b])][:, j]
                        if badan[j] < lo[j]:
                            turun[j] = w.max() - lo[j]
                        elif badan[j] > hi[j]:
                            naik[j] = hi[j] - w.min()
                j = int(np.minimum(turun, naik).argmin())
                d = np.zeros(3)
                d[j] = naik[j] if naik[j] < turun[j] else -turun[j]
'''),
("+ P[i], SELA[0] * METER)\n", "+ P[i], SELA[0] * METER, P[i])\n"),
("        for _ in range(16):\n", "        for _ in range(30):\n"),
("np.arctan2(tuju.z + .30 * w - C[:, 2], jauh)", "np.arctan2(tuju.z + .36 * w - C[:, 2], jauh)"),
]
for a, b in L:
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, b)
open(F, "w", encoding="utf8").write(t)
print("DIUBAH")
