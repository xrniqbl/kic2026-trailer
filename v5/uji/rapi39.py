"""Garuda: bulu menutup dada, muka, dan tepi depan sayap; paruh halus; mata menyala; bulu tampak seperti cahaya."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


p = "v5/scripts/garuda.py"
s = open(p, encoding="utf8").read()
i, j = s.index("    # sisik bulu badan, dari ekor ke kepala"), s.index("    # paruh berkait")
s = s[:i] + '''    # sisik bulu badan, dari ekor ke kepala, makin kecil dan rapat ke kepala; menempel tepat di permukaan badan
    y, baris = -.92, 0
    while y < 1.585:
        z0, a, b = kulit(y)
        kecil = ss(y, .30, 1.10)
        L, W = campur(.30, .088, kecil), campur(.082, .031, kecil)
        n = max(12, int(2 * math.pi * (a + b) / 2 / (W * 1.22)))
        for i in range(n):
            q = 2 * math.pi * (i + .5 * (baris % 2)) / n + rnd.uniform(-.03, .03)
            p, p1 = permukaan(y, q), permukaan(y - .03, q)
            d = (p1 - p).normalized()
            nrm = (permukaan(y, q + .05) - permukaan(y, q - .05)).cross(d)
            nrm = (nrm if nrm.dot(p - V((0, y, z0))) > 0 else -nrm).normalized()
            if y > 1.47 and abs(math.cos(q)) < .62:           # tempat paruh
                continue
            bulu(J, p + nrm * .004, d + nrm * (campur(.10, .15, kecil) + rnd.uniform(0, .05)), nrm, L * rnd.uniform(.88, 1.12), W, lambda t, w=bobot_badan(y): w,
                 (0, .06), campur(.30, .74, kecil) + rnd.uniform(-.08, .08), .06, nx=2, ny=5, ujung=.55)
        y += L * .30
        baris += 1
''' + s[j:]
open(p, "w", encoding="utf8", newline="\n").write(s)
edit(p, [
    ("def bobot_badan(y):\n", '''def permukaan(y, q):
    """Titik di kulit badan pada y dan sudut q, sama persis dengan bentuk tabung badan."""
    z, a, b = kulit(y)
    d = V((0, .08, kulit(min(1.6, y + .04))[0] - kulit(max(-1., y - .04))[0])).normalized()
    return V((0, y, z)) + V((a * math.cos(q), 0, 0)) + V((1, 0, 0)).cross(d) * b * math.sin(q)


def rapat(titik, jari, n=5):
    """Haluskan potongan tabung dengan kurva Catmull-Rom."""
    P = [tuple(p) + tuple(r) for p, r in zip(titik, jari)]
    out = []
    for k in range(len(P) - 1):
        a, b, c, d = P[max(0, k - 1)], P[k], P[k + 1], P[min(len(P) - 1, k + 2)]
        for i in range(n):
            t = i / n
            out.append(tuple(.5 * (2 * q + (r - p_) * t + (2 * p_ - 5 * q + 4 * r - s_) * t * t + (3 * q - p_ - 3 * r + s_) * t ** 3) for p_, q, r, s_ in zip(a, b, c, d)))
    out.append(P[-1])
    return [o[:3] for o in out], [(max(.0008, o[3]), max(.0008, o[4])) for o in out]


def bobot_badan(y):
'''),
    # paruh lebih ramping dan halus
    ("    tabung(J, [(0, 1.50, .400), (0, 1.60, .420), (0, 1.70, .418), (0, 1.79, .390), (0, 1.855, .335), (0, 1.880, .262), (0, 1.868, .195), (0, 1.850, .150)],\n           [(.100, .098), (.088, .092), (.070, .080), (.052, .066), (.036, .050), (.022, .032), (.010, .015), (.001, .002)], kep, .9, 16, 2)\n",
     "    tabung(J, *rapat([(0, 1.49, .400), (0, 1.56, .412), (0, 1.63, .410), (0, 1.69, .388), (0, 1.735, .345), (0, 1.752, .292), (0, 1.745, .245), (0, 1.734, .212)],\n"
     "                     [(.088, .084), (.077, .078), (.062, .068), (.046, .055), (.031, .040), (.018, .025), (.008, .011), (.001, .001)]), kep, .9, 20, 2)\n"),
    ("    tabung(J, [(0, 1.53, .325), (0, 1.62, .315), (0, 1.71, .298), (0, 1.765, .285)], [(.066, .034), (.054, .028), (.034, .018), (.004, .003)], kep, .8, 12, 2)\n",
     "    tabung(J, *rapat([(0, 1.49, .322), (0, 1.56, .316), (0, 1.625, .304), (0, 1.67, .296)], [(.064, .032), (.052, .026), (.032, .017), (.003, .002)]), kep, .8, 14, 2)\n"),
    ("        c = V((sx * .142, 1.44, .452))                       # mata dan alis\n", "        c = V((sx * .138, 1.435, .462))                      # mata dan alis\n"),
    ("for r, m, g in ((.036, 3, 0), (.050, 2, -.012)):", "for r, m, g in ((.027, 3, .004), (.050, 2, -.012)):"),
    # tepi depan sayap: bulu kecil membungkus dari bawah ke atas
    ("        # bulu alula di pergelangan\n", '''        for q in (-62, -36, -12, 12, 36, 62):
            q = math.radians(q)
            for i in range(58):
                u = 3 * (i + .5 * (int(abs(q) * 10) % 2) + .25) / 58
                if u >= 2.97:
                    continue
                h, w = campur(.10, .030, u / 3), campur(.13, .06, u / 3)
                p = garis_sayap(u) + V((0, w * math.cos(q) - .048, h * math.sin(q)))
                nr = V((0, math.cos(q), math.sin(q) * 1.3)).normalized()
                bulu(J, M(p), M(V((.30, -.55 * abs(math.sin(q)) - .10, .9 * math.copysign(1, q) * math.cos(q)))) + M(nr) * .12, M(nr), campur(.125, .085, u / 3) * rnd.uniform(.9, 1.1), campur(.036, .025, u / 3),
                     lambda t, w_=bobot_sayap(p, s): w_, (.05 + u / 3 * .4, .12 + u / 3 * .4), .80 + rnd.uniform(-.06, .06), .05, nx=2, ny=5, ujung=.5)
        # bulu alula di pergelangan
'''),
    # juntai: rumbai lebih rapat dan panjang, tidak bergerigi
    ("        for k in range(46):                                  # rumbai kecil di kedua sisi batang\n            y = .20 + .62 * k / 46\n",
     "        for k in range(120):                                 # rumbai kecil di kedua sisi batang\n            y = .16 + .70 * k / 120\n"),
    ("d + V((sx * .75, 0, .05)), V((0, 0, 1)), .17 + .05 * math.sin(k * .7), .014,", "d + V((sx * .62, 0, .05)), V((0, 0, 1)), (.10 + .13 * math.sin(math.pi * (y - .16) / .74)) * rnd.uniform(.9, 1.1), .010,"),
    # bahan: bulu gelap tembus cahaya dengan urat dan tepi yang menyala
    ('def buat(nama, bulu_=True, dasar=(.30, .115, .016), nyala=1., dingin=0.):', 'def buat(nama, bulu_=True, dasar=(.10, .030, .004), nyala=1., dingin=0.):'),
    ('hitung("MULTIPLY", batang, .85)', 'hitung("MULTIPLY", batang, 1.9)'),
    ('hitung("MULTIPLY", tepi, .30)', 'hitung("MULTIPLY", tepi, .95)'),
    ('hitung("MULTIPLY", ujung, .22)', 'hitung("MULTIPLY", hitung("POWER", ujung, 2.), .85)'),
    ('hitung("MULTIPLY", hitung("POWER", gel, 2.6), .20), .035)', 'hitung("MULTIPLY", hitung("POWER", gel, 3.), .30), .05)'),
    ('hitung("MULTIPLY_ADD", kilau, 1.7, .85)', 'hitung("MULTIPLY_ADD", kilau, 2.2, .90)'),
    ("= .75, .34\n", "= .35, .42\n"),
    ("(.70, .36, .07), .9)", "(.45, .19, .025), 1.5)"),
    ("(.1, .3, .4), 14., .97)", "(.02, .10, .14), 5., 2.2)"),
    ('buat("kulit garuda", False, (.16, .055, .010), .55)', 'buat("kulit garuda", False, (.06, .018, .003), .9)'),
])
print("rapi39 ok")
