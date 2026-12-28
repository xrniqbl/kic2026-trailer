"""Lorong dan stage 3D di arena, dinding foto, detail reruntuhan, podium, baju beragam, dan waktu film baru (109,95 detik)."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


# ---- arena: lorong, aula, dan stage sungguhan
p = "v5/scripts/arena.py"
s = open(p, encoding="utf8").read()
i, j = s.index("    # gerbang: bingkai neon berlapis"), s.index("def city():")
s = s[:i] + '''    lorong(A, VN, frame, floor)


AULA, SKALA = (0, 7., .86), .75        # letak dan ukuran stage di dalam gedung
UJUNG = FRONT + 10                      # ujung lorong, awal aula


def lorong(A, VN, frame, floor):
    """Lorong masuk: dinding layar LED di kedua sisi, plafon berbilah, garis cahaya di lantai, dan bingkai neon."""
    blue, gold, pink = VN.glow("neon biru", (.05, .45, 1), 5), VN.glow("neon emas", (1, .55, .14), 5), VN.glow("neon ungu", (.85, .08, .75), 4.5)
    gelap, putih = A.mat("lorong gelap", (.018, .019, .026), .5, .32), VN.glow("garis putih", (.80, .90, 1), 3.2)
    y0, y1, tinggi = FRONT + .45, UJUNG, 3.62
    L, my = y1 - y0, (y0 + y1) / 2
    A.cube("lantai lorong", (6.9, L, .02), (0, my, .062), A.mat("lantai kilap", (.022, .023, .030), .2, .10, bump=.02, scale=3), 0)
    A.cube("plafon lorong", (7.1, L, .10), (0, my, tinggi + .16), gelap, 0)
    for i in range(int(L / .30)):                      # bilah plafon
        A.cube("bilah", (6.7, .05, .13), (0, y0 + .15 + i * .30, tinggi + .04), gelap, 0)
    led, _, _ = VN.picture("led lorong", [ROOT + "/assets/stage/wall_bg.png", ROOT + "/assets/stage/wall_fg.png"], .95)
    for sx in (-1, 1):
        A.cube("dinding lorong", (.16, L, tinggi + .1), (sx * 3.50, my, tinggi / 2), gelap, 0)
        a, b = (y0 + .15, y1 - .15) if sx < 0 else (y1 - .15, y0 + .15)
        x, z0 = sx * 3.405, .74
        z1 = z0 + (L - .3) / 5
        VN.screen("led", led, [(x, a, z0), (x, b, z0), (x, b, z1), (x, a, z1)])
        for z in (z0 - .06, z1 + .06):                 # bingkai logam layar
            A.cube("bingkai led", (.07, L - .2, .05), (sx * 3.40, my, z), frame, 0)
        for i in range(6):                             # sambungan modul layar
            A.cube("sambungan", (.012, .012, z1 - z0), (sx * 3.400, y0 + .15 + (L - .3) * (i + 1) / 7, (z0 + z1) / 2), gelap, 0)
        A.cube("garis lantai", (.035, L, .012), (sx * 3.05, my, .076), putih, 0)
        A.cube("garis plafon", (.05, L, .02), (sx * 2.2, my, tinggi - .035), putih, 0)
        A.cube("plint", (.05, L, .16), (sx * 3.40, my, .14), frame, 0)
    for i, m in enumerate((gold, blue, pink, blue, gold, blue)):
        y, w, h = y0 + .05 + (L - .1) * i / 5, 3.22, 3.36
        for sx in (-1, 1):
            A.cube("gerbang", (.055, .07, h), (sx * w, y, h / 2 + .06), m, .015)
            A.cube("gerbang luar", (.20, .24, h + .18), (sx * (w + .14), y, h / 2 + .06), frame, .02)
        A.cube("gerbang", (2 * w + .055, .07, .055), (0, y, h + .06), m, .015)
        A.cube("gerbang luar", (2 * w + .48, .24, .17), (0, y, h + .19), frame, .02)
    for y, c, e in ((y0 + 1.6, (.62, .78, 1), 46), (my, (.86, .62, 1), 46), (y1 - 1.6, (.60, .80, 1), 46)):
        A.light("AREA", (0, y, 3.3), (0, y + .3, 0), c, e, 3).data.volume_factor = .1


def aula(VN, A):
    """Aula di ujung lorong: stage KIC yang sama dengan adegan berikutnya, dibangun utuh di dalam gedung, dengan penonton."""
    import penonton
    lama = set(bpy.data.objects)
    gerak, _ = VN.build_stage(ROOT, "stage")
    baru = [o for o in bpy.data.objects if o not in lama]
    akar = bpy.data.objects.new("stage", None)
    bpy.context.collection.objects.link(akar)
    akar.location, akar.scale = AULA, (SKALA,) * 3
    dalam = bpy.data.collections.new("dalam aula")     # lampu stage hanya menerangi isi aula
    for o in list(baru):
        if o.name.split(".")[0] in ("fog", "floor", "pit"):
            bpy.data.objects.remove(o)
            continue
        if not o.parent:
            o.parent = akar
        if o.type in ("MESH", "FONT"):
            dalam.objects.link(o)
        elif o.type == "LIGHT":
            o.data.volume_factor = 0
            o.light_linking.receiver_collection = dalam
    hitam, lt = A.mat("aula gelap", (.010, .011, .018), 0, .8), A.mat("lantai aula", (.014, .015, .020), .1, .22, bump=.03, scale=2.2)
    bibir = AULA[1] - 6.2 * SKALA
    K = [A.cube("lantai stage", (26, 14, .1), (0, bibir + 7, AULA[2] - .05), lt, 0), A.cube("lantai aula", (26, bibir - UJUNG, .06), (0, (bibir + UJUNG) / 2, .03), lt, 0),
         A.cube("aula belakang", (28, .2, 10), (0, 15.4, 5), hitam, 0), A.cube("aula atas", (28, 24, .2), (0, 4, 9.6), hitam, 0),
         A.cube("aula depan", (12, .2, 10), (-9.6, UJUNG + .1, 5), hitam, 0), A.cube("aula depan", (12, .2, 10), (9.6, UJUNG + .1, 5), hitam, 0),
         A.cube("aula depan", (7.3, .2, 5.9), (0, UJUNG + .1, 6.75), hitam, 0)]
    K += [A.cube("aula sisi", (.2, 24, 10), (sx * 13.5, 4, 5), hitam, 0) for sx in (-1, 1)]
    for o in K:
        dalam.objects.link(o)
    with bpy.data.libraries.load(ROOT + "/v5/orang.blend") as (a, b):
        b.collections = [c for c in sorted(a.collections) if c.startswith("org_")][::3]
    C, last, n = list(b.collections), None, 0
    penonton.sambung(C, True)
    q = random.Random(5)
    y, baris = bibir - .75, 0
    while y > UJUNG + 1.3:
        x = -7.5 + (baris % 2) * .36
        while x < 7.5:
            px, py = x + q.uniform(-.12, .12), y + q.uniform(-.12, .12)
            if abs(px) > .95 and q.random() < .93:
                c = q.choice([k for k in C if k is not last])
                last = c
                o = bpy.data.objects.new("fan", None)
                o.instance_type, o.instance_collection = "COLLECTION", c
                bpy.context.collection.objects.link(o)
                k = q.uniform(.95, 1.06)
                o.location, o.scale, o.rotation_euler.z = (px, py, .06), (k,) * 3, math.pi + q.uniform(-.2, .2)
                n += 1
            x += .72
        y -= .80
        baris += 1
    for x, c in ((-5, (.05, .75, 1)), (0, (1, .80, .64)), (5, (1, .10, .70))):      # cahaya stage mengenai penonton
        A.light("AREA", (x, bibir + .8, 4.2), (x, bibir - 5, 1), c, 420, 2.6).data.volume_factor = .1
    A.light("AREA", (0, UJUNG + .8, 5.6), (0, bibir - 1, .5), (.36, .46, 1), 190, 5).data.volume_factor = 0
    print("AULA penonton", n, "| benda stage", len(dalam.objects), flush=True)
    return gerak


''' + s[j:]
open(p, "w", encoding="utf8", newline="\n").write(s)
edit(p, [
    ('    A.cube("plafon", (44, 9, .1), (0, FRONT + 5.2, 3.45), A.mat("plafon", (.10, .08, .07), 0, .8), 0)\n    for sx in (-1, 1):\n',
     '    atap = A.mat("plafon", (.10, .08, .07), 0, .8)\n    for sx in (-1, 1):\n        A.cube("plafon", (18.4, 9, .1), (sx * 12.8, FRONT + 5.2, 3.45), atap, 0)\n'),
    ("    for i in range(-9, 10):\n        for y in (2.6, 5.0, 7.4):\n", "    for i in range(-9, 10):\n        for y in (2.6, 5.0, 7.4) if abs(i) > 1 else ():\n"),
    ("    for x in (-14, -7, 0, 7, 14):\n", "    for x in (-14, -7, 7, 14):\n"),
    ("    return .30 * math.sin(u * 2.2) * (1 - e), -44. + 23.5 * e, 1.95 - .25 * ss(u, .2, .95)\n", "    return .30 * math.sin(u * 2.2) * (1 - e), -39.5 + 25.7 * e, 1.95 - .22 * ss(u, .2, .95)\n"),
    ("    tempat = lambda x, y, s, f: (x * (1 - .30 * ss(y + s * f, -26, -17)), y + s * f)\n", "    tempat = lambda x, y, s, f: (x * (1 - .46 * ss(y + s * f, -26, -17.5)), y + s * f)\n"),
    ("o.location = (x * (1 - .30 * ss(y + s * f, -26, -17)), y + s * f, 0)", "o.location = (x * (1 - .46 * ss(y + s * f, -26, -17.5)), y + s * f, .07 * ss(y + s * f, FRONT + .2, FRONT + .8))"),
    ("    old, _ = VN.build_hall(ROOT)\n    import nyata\n", "    VN.BEAT = 1e9                                   # tidak ada lampu yang berkedip mengikuti ketukan di adegan ini\n    old, _ = VN.build_hall(ROOT)\n    kam = s.camera\n    stage = aula(VN, A)\n    s.camera = kam\n    import nyata\n    import penonton\n"),
    ('        if o.type == "FONT":\n', '        if o.type == "FONT" and not o.parent:\n'),
    ("    steps = [flags(A, VN), visitors()]\n", "    steps = [flags(A, VN), visitors(), stage]\n    penonton.rambut()\n    penonton.baju()\n"),
    ('if o.type in ("MESH", "FONT") and o.name.split(".")[0] in', 'if o.type in ("MESH", "FONT") and not o.parent and o.name.split(".")[0] in'),
    ("        hi = V((0, FRONT, 6.4)).lerp(V((0, FRONT + 8, 2.0)), ss(u, .22, .92))\n", "        hi = V((0, FRONT, 6.4)).lerp(V((0, 6, 2.55)), ss(u, .20, .88))\n"),
    ("max(3, (V((0, FRONT, 2)) - cam.location).length * .7), 11.", "max(4, (V((0, UJUNG, 2)) - cam.location).length * .8), 11."),
])
s = open(p, encoding="utf8").read()
i, j = s.index("    for m in b.collections and bpy.data.materials:"), s.index("    C = list(b.collections)\n    P, last = [], None")
s = s[:i] + s[j:]
open(p, "w", encoding="utf8", newline="\n").write(s)

# ---- stage: penonton memakai fungsi bersama
p = "v5/scripts/panggung.py"
s = open(p, encoding="utf8").read()
i, j = s.index("def sambung(cols):"), s.index("def fans(ok")
s = s[:i] + s[j:]
i, j = s.index("    for m in b.collections and bpy.data.materials:"), s.index("    C = list(b.collections)\n")
s = s[:i] + "    import penonton\n    penonton.rambut()\n    penonton.baju()\n" + s[j:]
s = s.replace("    sambung(C)\n", "    penonton.sambung(C)\n")
open(p, "w", encoding="utf8", newline="\n").write(s)

# ---- podium piala
edit("v3/scripts/venue3d.py", [('''    A.cube("pod", (1.9, 1.5, .66), (0, 0, .33), A.mat("podm", (.008, .008, .011), .3, .12), .012)
    A.cube("podline", (1.86, .010, .010), (0, -.752, .640), glow("e4", (.60, .75, 1), 1.6), 0)
''', '''    pm, pg, pl = A.mat("podm", (.008, .008, .011), .3, .12), A.mat("podgold", (.62, .40, .14), .95, .26), glow("e4", (.60, .75, 1), 1.6)
    A.cube("pod", (1.9, 1.5, .07), (0, 0, .625), pm, .012)                 # papan atas
    A.cube("pod", (1.72, 1.32, .47), (0, 0, .355), pm, .02)                # badan
    A.cube("pod", (2.04, 1.64, .12), (0, 0, .06), pm, .02)                 # alas
    for z, w, d in ((.578, 1.80, 1.40), (.132, 1.80, 1.40)):               # lis emas
        A.cube("podlis", (w, d, .022), (0, 0, z), pg, .006)
    A.cube("podline", (1.86, .010, .010), (0, -.752, .640), pl, 0)
    A.cube("podline", (2.00, .010, .012), (0, -.822, .035), glow("e5", (.05, .62, .95), 2.4), 0)
    for sx in (-1, 1):
        A.cube("podline", (.012, .010, .36), (sx * .78, -.664, .355), pl, 0)
        A.cube("podline", (.010, 1.46, .010), (sx * .952, 0, .640), pl, 0)
    text("KIC 2026", font, .27, (0, -.668, .352), pg, .010)
''')])

# ---- reruntuhan
edit("v5/scripts/reruntuhan.py", [
    ('''                    c = 7
                    for q in range(c):
                        hh = (H - .8) * min(1, max(.10, 1 - ruin * 1.3 * B.r.random() - ruin * .5 * abs(q / c - .5)))
                        B.box(M["wall"], (x + (q - c / 2 + .5) * W / bays / c, s * D / 2, base + hh / 2), (W / bays / c + .005, .16, hh), rough=.015)
''', '''                    P = [(H - .8) * min(1, max(.10, 1 - ruin * 1.3 * B.r.random() - ruin * .5 * abs(q / 7 - .5))) for q in range(7)]
                    tembok(B, M["wall"], x, s * D / 2, base, W / bays + .01, P, H - .8, seed * 31 + i * 7 + st)
'''),
    ("def gate(M, w=7.5", '''def tembok(B, mat, x, y, z, w, P, penuh, benih, n=34):
    """Tembok runtuh satu ruang: tepi atasnya patah tidak beraturan mengikuti tinggi P, dengan tebal dan bibir yang terkikis."""
    r = random.Random(benih)
    T = []
    for k in range(n + 1):
        u = k / n * (len(P) - 1)
        a = min(int(u), len(P) - 2)
        t = u - a
        t = t * t * (3 - 2 * t)
        h = P[a] * (1 - t) + P[a + 1] * t
        if h < penuh * .97:                             # bagian yang masih utuh tetap rata sampai ke balok
            h += .20 * noise.noise(V((k * .55, benih, 0))) + .11 * noise.noise(V((k * 1.7, benih, 4))) + r.uniform(-.045, .045)
        T.append(max(.16, min(penuh, h)))
    v, f = [], []
    for k, h in enumerate(T):
        px, g = x - w / 2 + w * k / n, .080
        c = r.uniform(.012, .040) if h < penuh * .97 else 0
        v += [(px, y - g, z), (px, y - g, z + h - c * 1.6), (px, y - g + c + .012, z + h), (px, y + g - c - .012, z + h + r.uniform(-.02, .02) * (c > 0)), (px, y + g, z + h - c * 1.6), (px, y + g, z)]
    for k in range(n):
        a, b = k * 6, k * 6 + 6
        f += [(a + q, b + q, b + q + 1, a + q + 1) for q in range(5)]
    f += [tuple(range(5, -1, -1)), tuple(range(n * 6, n * 6 + 6))]
    B.add(mat, v, f)


def gate(M, w=7.5'''),
    ('    B.box(M["gold"], (0, -.16, h - .98), (1.7, .10, .62), rough=.005)\n', '''    B.box(M["lak"], (0, -.16, h - .98), (1.72, .10, .64), rough=.004)                 # papan nama: lak gelap berbingkai emas
    for dz in (-.31, .31):
        B.box(M["gold"], (0, -.20, h - .98 + dz), (1.86, .14, .07), rough=.006)
    for dx in (-.895, .895):
        B.box(M["gold"], (dx, -.20, h - .98), (.07, .14, .66), rough=.006)
    for dz in (-.235, .235):
        B.box(M["gold"], (0, -.215, h - .98 + dz), (1.60, .012, .012))
'''),
    ('gold=plain("emas", (.72, .46, .16), .38, .9),', 'gold=plain("emas", (.62, .38, .13), .42, .9), lak=plain("lak", (.030, .012, .012), .35),'),
    ('    cu.materials.append(plain("ukir", (.03, .02, .02), .6))\n', '    cu.materials.append(plain("ukir", (.95, .62, .24), .32, .85, .10))\n'),
    (".035 * noise.noise(V((x * .5, y * .5, 3))) - .035 + max(0, abs(x) - 11)", "nyata.jalan(x) * .035 * noise.noise(V((x * .5, y * .5, 3))) - .035 + max(0, abs(x) - 11)"),
])
edit("v5/scripts/nyata.py", [
    ("def tinggi_lantai(x, y):\n", '''def jalan(x):
    """0 di jalur hero (lantainya rata supaya telapak menapak), 1 di luar jalur."""
    k = min(1, max(0, (abs(x) - 1.3) / 1.2))
    return k * k * (3 - 2 * k)


def tinggi_lantai(x, y):
'''),
    ("    return .035 * noise.noise(V((x * .5, y * .5, 3))) - .035", "    return jalan(x) * .035 * noise.noise(V((x * .5, y * .5, 3))) - .035"),
])

# ---- hero menapak
edit("v5/scripts/kenangan.py", [('    s = K.setup(width, samples)\n', '    s = K.setup(width, samples)\n    rig.location.z -= (.040, .024, .040)[ch]         # telapak menyentuh lantai jalan yang rata\n')])
edit("v5/scripts/tangkap.py", [('    H = track(rig)\n', '    rig.location.z -= .040                           # telapak menyentuh lantai jalan yang rata\n    H = track(rig)\n')])

# ---- dinding foto: susunan lebih rapat dan besar, foto Braga di tengah
edit("v5/scripts/dinding.py", [
    ('BESAR = ("bkcall_03", "kis31_25", "kctcam2_30", "kis8_28")\nLEWATI = {"bkcall_03", ', 'BESAR = ("kctcam2_30", "kis31_25", "bkcall_03", "kis8_28")\nLEWATI = {"bkcall_03", "bkcall_08", '),
    ("PUSAT = V((0, -10.5, 1.72))", "PUSAT = V((0, -10.5, 1.80))"),
    ('        o = KN.photo(files[n], .90 if tengah else .56, f"dinding{i}")\n', '        o = KN.photo(files[n], 1.02 if tengah else .69, f"dinding{i}")\n'),
    ("        lebar = (.90 if tengah else .56) * w / h\n        batas = 1.36 if tengah else .88\n", "        lebar = (1.02 if tengah else .69) * w / h\n        batas = 1.54 if tengah else 1.04\n"),
    ("        x = c * .96 + (.20 * (c > 0) - .20 * (c < 0))\n", "        x = c * 1.10 + (.27 * (c > 0) - .27 * (c < 0))\n"),
    ("r * -.66 - (.10 * r if c == 0 else 0)))", "r * -.755 - (.145 * r if c == 0 else 0)))"),
])

# ---- waktu film
edit("v5/scripts/film5.py", [
    ("T_WALL, T_VEN, T_DYA, T_YAR, T_CUP, T_STAGE, T_CTA, T_HIT, T_END = 46.79, 52.79, 64.79, 69.29, 73.79, 78.29, 85.79, 102.29, 103.95      # arena 12 detik\n",
     "T_WALL, T_MEM, T_VEN, T_DYA, T_YAR, T_CUP, T_STAGE, T_CTA, T_HIT, T_END = 46.79, 52.79, 58.79, 70.79, 75.29, 79.79, 84.29, 91.79, 108.29, 109.95      # dinding foto 6 detik, arena 12 detik\n"),
    ('''    if t > T_VEN - .95:
        swirl(t, T_VEN - .95, T_VEN, 800, (1.8, .95, .30), (.45, .70, 1.9), 1300)
    a = ss(q, .3, .6) * (1 - ss(q, 3.0, 3.4))
    card(PLATE, (0, -420, 0), 420, a=.60 * a, tint=(.004, .006, .02), screen=True, w=W, soft=(0, .5))
    label("turn", 0, -400, 104, a, reveal=out((q - .3) / .8), sweep=-.3 + 1.6 * ss(q, .9, 2.4))
''', '''    if t > T_MEM - .95:
        swirl(t, T_MEM - .95, T_MEM, 800, (1.8, .95, .30), (.45, .70, 1.9), 1300)


def s_memori(t):
    """Dinding foto kenangan di reruntuhan malam: foto berpusar keluar, tersusun, berbalik, lalu foto tengah membuka jalan ke arena."""
    q = t - T_MEM
    scene5("dinding", at(q), 144, 1.06)
    k = 1 - ss(q, .1, 1.5)
    if k > 0:                                         # sisa pusaran sedotan menyebar keluar
        e = E[:700]
        r, an = 40 + 1500 * (out(q / 1.5) * (.35 + .65 * e[:, 0])), e[:, 2] * 6.283 + 2.2 * q * (1 - e[:, 0])
        col = np.array([(1.8, .95, .30)]) * e[:, 3:4] + np.array([(.45, .70, 1.9)]) * (1 - e[:, 3:4])
        points(np.stack([r * np.cos(an), r * np.sin(an) * .72, 0 * r], 1), np.hstack([col, np.full((700, 1), k)]), 5 + 22 * e[:, 4] ** 3, True)
    embers(t, 110, (1.5, .8, .35), speed=1.1, wind=.4)
    s = (q - 2.35) / 1.5                              # kilau menyapu saat foto-foto berbalik
    if 0 < s < 1:
        card(PLATE, (-1300 + 2600 * s, 0, 0), H * 1.5, (0, 0, -.22), a=.20 * math.sin(math.pi * s), tint=(1., .82, .55), add=1., w=420, screen=True, soft=(.5, .1))
    a = ss(q, 1.5, 1.8) * (1 - ss(q, 4.7, 5.0))
    card(PLATE, (0, -430, 0), 520, a=.72 * a, tint=(.004, .006, .02), screen=True, w=W, soft=(0, .5))
    label("turn", 0, -385, 118, a, reveal=out((q - 1.5) / .8), sweep=-.3 + 1.6 * ss(q, 2.2, 3.8))
'''),
    ("kertas menyedot tepat 0,9 detik sebelum arena.", "kertas menyedot tepat 0,9 detik sebelum dinding foto."),
    ('    card(PLATE, (0, -520, 0), 620, a=.80, tint=(.004, .003, .016), screen=True, w=W, soft=(0, .5))\n    x = -860 + 7 * q\n',
     '    pergi = 1 - ss(q, 7.6, 8.3)                       # teks pergi sebelum kamera masuk lorong\n    card(PLATE, (0, -520, 0), 620, a=.80 * ss(q, .9, 1.6) * pergi, tint=(.004, .003, .016), screen=True, w=W, soft=(0, .5))\n    x = -860 + 7 * q\n'),
    ("a=ss(q, 1.35, 1.6), reveal", "a=ss(q, 1.35, 1.6) * pergi, reveal"),
    ("a=ss(q, 2.2, 2.8))\n", "a=ss(q, 2.2, 2.8) * pergi)\n"),
    ("(T_WALL, s_wall), (T_VEN, s_venue),", "(T_WALL, s_wall), (T_MEM, s_memori), (T_VEN, s_venue),"),
    ("(T_WALL - .1, T_WALL + 1.6)]", "(T_WALL - .1, T_WALL + 1.6), (T_MEM - .95, T_MEM + .9)]"),
    ("    elif T_VEN - .92 < t < T_VEN:\n        suck, ctr = 1.45 * ss(t, T_VEN - .92, T_VEN) ** 1.35, center(t)\n", "    elif T_MEM - .92 < t < T_MEM:\n        suck, ctr = 1.45 * ss(t, T_MEM - .92, T_MEM) ** 1.35, center(t)\n"),
    ("(T_VEN, .22, .55, (1.8, 1.35, .8)),", "(T_MEM, .22, .55, (1.8, 1.35, .8)), (T_VEN, .30, .80, (1.5, 1.35, 1.1)),"),
    ("    elif T_VEN <= t < T_VEN + .8:\n        radial = .16 * (1 - ss(t, T_VEN, T_VEN + .8))\n", "    elif T_MEM <= t < T_MEM + .8:\n        radial = .30 * (1 - ss(t, T_MEM, T_MEM + .8))\n    elif T_VEN - .5 < t < T_VEN:\n        radial = .14 * ss(t, T_VEN - .5, T_VEN)\n"),
    ("ss(t, T_TUN, T_TUN + .8)) if t < T_VEN else 0.", "ss(t, T_TUN, T_TUN + .8)) if t < T_MEM else 0."),
    ("(T_OPEN, T_VEN - .92, T_VEN, T_DYA,", "(T_OPEN, T_MEM - .92, T_MEM, T_DYA,"),
])

# ---- suara
edit("v5/scripts/musik.py", [
    ("SR, BUKA, AKHIR = 48000, 12.29, 103.95 ", "SR, BUKA, AKHIR = 48000, 12.29, 109.95 "),
    ("ULANG = (57.54, 51.54)                        # lagu mengulang 4 bar di adegan arena yang lebih panjang\n", "ULANG = ((22.79, 16.79), (57.54, 51.54))      # lagu mundur 4 bar di dua tempat yang bunyinya paling mirip, untuk dinding foto dan arena\n"),
    ("p, q, x = int(ULANG[0] * SR), int(ULANG[1] * SR), int(.012 * SR)\n", "x = int(.012 * SR)\n"),
    ("lagu = np.vstack([S[awal:p - x], S[p - x:p + x] * w[::-1] + S[q - x:q + x] * w, S[q + x:]])\n",
     "bagian, mulai = [], awal\nfor p, q in ULANG:\n    p, q = int(p * SR), int(q * SR)\n    bagian += [S[mulai:p - x], S[p - x:p + x] * w[::-1] + S[q - x:q + x] * w]\n    mulai = q + x\nlagu = np.vstack([*bagian, S[mulai:]])\n"),
    ('(("film_v5b", F)', '(("film_v5c", F)'),
    ("audio/film_v5b.wav dan", "audio/film_v5c.wav dan"),
])
edit("v5/scripts/simpan_scene.py", [])
print("rapi33 ok")
