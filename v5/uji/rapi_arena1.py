F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/arena.py"
t = open(F, encoding="utf8").read()
L = [
("    tempat = lambda x, y, s, f: (x * (1 - .46 * ss(y + s * f, -26, -17.5)), y + s * f)\n",
 '''    ke_pintu = lambda x, y: x * (1 - .46 * ss(y, -26, -17.5))        # jalur merapat saat mendekati pintu

    def lintasan(x, y, s):
        """Letak dan arah hadap tiap frame: jarak di sepanjang jalur sama dengan langkahnya, badan menghadap arah jalan."""
        T, b = [], y
        for _ in range(N + 3):
            m = (ke_pintu(x, b + .4) - ke_pintu(x, b - .4)) / .8
            T.append((ke_pintu(x, b), b, m))
            b += s / math.hypot(1, m)
        return T

    def tempat(x, y, s, f):
        k = (x, y, s)
        if k not in rute:
            rute[k] = lintasan(x, y, s)
        i = min(len(rute[k]) - 2, max(0, int(f)))
        w = min(1, max(0, f - i))
        return tuple(p * (1 - w) + q * w for p, q in zip(rute[k][i], rute[k][i + 1]))
    rute = {}
'''),
("            a, b = tempat(x, y, s, f)\n", "            a, b = tempat(x, y, s, f)[:2]\n"),
("for p, q in (tempat(*w, f) for w in jalur)):", "for p, q, _ in (tempat(*w, f) for w in jalur)):"),
('            (a, b), (kx, ky) = tempat(x, y, k["laju"], f), kamera(f)[:2]\n', '            (a, b), (kx, ky) = tempat(x, y, k["laju"], f)[:2], kamera(f)[:2]\n'),
('''        jalur.append((x, y, c["laju"]))
''', '''        k = rnd.uniform(.97, 1.03)
        jalur.append((x, y, c["laju"] * k))              # orang yang lebih tinggi melangkah lebih jauh
'''),
('''        k = rnd.uniform(.97, 1.03)
        o.scale, o.rotation_euler.z = (k,) * 3, math.pi + rnd.uniform(-.05, .05)
        P.append((o, x, y, c["laju"]))
''', '''        o.scale, o.rotation_euler.z = (k,) * 3, math.pi
        P.append((o, x, y, c["laju"] * k))
'''),
('''            o.location = (x * (1 - .46 * ss(y + s * f, -26, -17.5)), y + s * f, .07 * ss(y + s * f, FRONT + .2, FRONT + .8))      # merapat saat mendekati pintu
''', '''            a, b, m = tempat(x, y, s, f)
            o.location, o.rotation_euler.z = (a, b, .07 * ss(b, FRONT + .2, FRONT + .8)), math.pi - math.atan(m)
'''),
]
for a, b in L:
    assert t.count(a) == 1, (t.count(a), a[:90])
    t = t.replace(a, b)
open(F, "w", encoding="utf8").write(t)
print("DIUBAH")
