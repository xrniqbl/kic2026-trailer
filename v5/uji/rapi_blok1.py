F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_blok.py"
t = open(F, encoding="utf8").read()
def g(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a[:70])
    t = t.replace(a, b)
g("r.choice((5.0, 8.0, 11.0)) * 0 + 6.5 *", "6.5 *")
g(" - (0 if b else 0)", "")
g("xj = sg * (xs[b] - 0)", "xj = sg * xs[b]")
g("        ind.rotation_euler.z += math.pi if sg > 0 and False else 0\n", "")
# atap memakai denah sesungguhnya + daerah inti yang sudah terisi
g("            self.atap.append((z, a, b))", "            self.atap.append((z, C, isi if isinstance(isi, tuple) else None))")
g("        G.atap.append((Z[-1], a, b, x))", "        G.atap.append((Z[-1], d, None))")
g("        G.dak(c, z, a * k, b * k, akhir)\n", "        G.dak(c, z, a * k, b * k, (a * k * .42, b * k * .42))\n        if i:\n            G.atap[i - 1] = (*G.atap[i - 1][:2], (a * k, b * k))        # teras: tingkat di atasnya menutup bagian tengah\n")
g("bagi(persegi(a * k * .5, b * k * .5), petak)", "bagi(persegi(a * k * .42, b * k * .42), petak)")
a, b = t.index("def isi_atap("), t.index("def gedung(jenis")
t = t[:a] + '''UKURAN = {"chiller": (4.4, 3.5), "pendingin": (1.9, 1.9), "tangki": (1.5, 1.5), "tangga": (2.0, 2.9), "saluran": (4.1, 4.5), "kondensor": (.95, .60), "helipad": (11.0, 11.0), "menara38": (2.9, 2.9), "menara24": (2.4, 2.4)}


def isi_atap(G, ind, kol):
    """Helipad atau menara komunikasi, lalu chiller, tangki, dan ruang tangga; semuanya di dalam denah atap dan tidak bersentuhan."""
    r = G.r
    for z, C, inti in G.atap:
        cx, cy = (sum(v) / len(C) for v in zip(*C))
        a, b = max(abs(p[0] - cx) for p in C), max(abs(p[1] - cy) for p in C)
        penuh = [(cx, cy, *inti)] if inti else []

        def dalam(x, y, jarak=.75):
            """Titik ada di dalam denah dan cukup jauh dari bibir atap."""
            di, n = False, len(C)
            for i in range(n):
                p, q = C[i], C[(i + 1) % n]
                if (p[1] > y) != (q[1] > y) and x < (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]) + p[0]:
                    di = not di
                d = (q[0] - p[0], q[1] - p[1])
                t = max(0, min(1, ((x - p[0]) * d[0] + (y - p[1]) * d[1]) / max(1e-9, d[0] ** 2 + d[1] ** 2)))
                if math.hypot(x - p[0] - d[0] * t, y - p[1] - d[1] * t) < jarak:
                    return False
            return di

        def muat(kunci, x, y, k):
            u, v = UKURAN[kunci] if k % 2 == 0 else UKURAN[kunci][::-1]
            if any(abs(x - e) < u + g + .25 and abs(y - f) < v + h + .25 for e, f, g, h in penuh):
                return False
            if not all(dalam(x + i * u, y + j * v) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                return False
            penuh.append((x, y, u, v))
            taruh(kunci, (x, y, z), k * math.pi / 2, kol, ind)
            return True
        if not inti:
            if r.random() < .55 and muat("helipad", cx, cy, r.randrange(2)):
                pass
            elif not muat("menara38" if G.puncak > 130 else "menara24", cx, cy, 0):
                muat("menara24", cx, cy, 0)
        for kunci, coba, batas in (("tangga", 60, 1), ("chiller", 120, 2), ("saluran", 60, 1), ("pendingin", 80, 3), ("tangki", 60, 2), ("kondensor", 160, 12)):
            ada = 0
            for _ in range(coba):
                ada += muat(kunci, cx + r.uniform(-a, a), cy + r.uniform(-b, b), r.randrange(4))
                if ada == batas:
                    break


''' + t[b:]
g('''    elif kunci == "tangki":
''', '''    elif kunci == "kondensor":                                         # unit AC luar
        for y in (-.35, .35):
            j.kotak((0, y, 0), (1.6, .10, .18), 2)
        j.kotak((0, 0, .18), (1.7, .95, 1.25), 0)
        for x in (-.40, .40):
            j.silinder((x, 0, 1.43), .33, .33, .07, 14, 1)
            j.silinder((x, 0, 1.47), .28, .28, .04, 14, 2)
        for i in range(6):
            j.kotak((0, 0, .34 + .17 * i), (1.55, 1.0, .05), 1)
    elif kunci == "tangki":
''')
open(F, "w", encoding="utf8").write(t)
