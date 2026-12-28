"""Selalu ada satu kaki di lantai saat berjalan; shot stadion lebih terang, tanpa pohon dan sorot lampu di depan Garuda."""
R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/"
U = {
"kaki.py": [
('''def lurus(sk, P, lantai=0.,''', '''def rapatkan(L, n):
    """Panjangkan tapakan di celah saat kedua kaki sama-sama lepas, supaya langkahnya jalan, bukan lompat. Mengembalikan rentang baru."""
    E = {S: [list(q) for q in L[S]] for S in L}
    ada = np.zeros(n, bool)
    for S in E:
        for a, b in E[S]:
            ada[a:b + 1] = True
    f = 0
    while f < n:
        if ada[f]:
            f += 1
            continue
        g = f
        while g + 1 < n and not ada[g + 1]:
            g += 1
        akhir = [q for S in E for q in E[S] if q[1] == f - 1]
        awal = [q for S in E for q in E[S] if q[0] == g + 1]
        if akhir and awal and g - f < 9:
            t = f + int(round((g - f) * .6))                    # kaki belakang bertumpu lebih lama di ujungnya, lalu kaki depan mendarat
            akhir[0][1], awal[0][0] = min(n - 1, t + 1), max(0, t)
        f = g + 1
    return E


def lurus(sk, P, lantai=0.,'''),
('''    R = {}
    for S, sx in SISI:
        T = np.array([h[S + "ToeBase"][:] for _, h in WH])
        L = [list(q) for q in (rentang or {}).get(S) or tapakan(T)]
''', '''    R = {}
    asli = {S: [list(q) for q in (rentang or {}).get(S) or tapakan(np.array([h[S + "ToeBase"][:] for _, h in WH]))] for S, _ in SISI}
    panjang = rapatkan(asli, n)
    for S, sx in SISI:
        T = np.array([h[S + "ToeBase"][:] for _, h in WH])
        L = asli[S]
'''),
('''        for a, b in L:
            lama = float(ss(b - a, 26, 44))''', '''        for (a, b), (a1, b1) in zip(L, panjang[S]):
            lama = float(ss(b - a, 26, 44))'''),
('''            tempat.append((a, b, np.array([x,''', '''            tempat.append((a1, b1, np.array([x,'''),
('''            menapak[a:b + 1] = 1
            for f''', '''            menapak[a1:b1 + 1] = 1
            for f'''),
],
"v5l/kic_gbk.py": [
('''        w = dunia((x * T["pa"] * .80, y * T["pb"] * .80), .9 * S)
''', '''        w = dunia((x * T["pa"] * .80, y * T["pb"] * .80), .9 * S)
        for _ in range(30):                                          # digeser melingkar bila berdiri di bidang pandang kamera
            if all(math.hypot(w.x - p, w.y - q) > r_ + 8 * S for p, q, r_ in BEBAS):
                break
            w = T["pusat"] + Matrix.Rotation(math.radians(9), 3, "Z") @ (w - T["pusat"])
        keluar = T["putar"].transposed() @ (w - T["pusat"])
        x, y = math.copysign(1, keluar.x), math.copysign(1, keluar.y)
'''),
],
"v5l/rakit.py": [
('''            a, d = r.uniform(0, 2 * math.pi), r.uniform(20.5, 41)
''', '''            a, d = r.uniform(math.radians(142), math.radians(418)), r.uniform(20.5, 41)      # sisi kamera shot stadion dibiarkan terbuka
'''),
("MATAHARI=(5.0, -1.5))", "MATAHARI=(8.0, 2.5))"),
("d.energy, d.color, d.size = 5200, (1, .50, .20), 9", "d.energy, d.color, d.size = 21000, (1, .56, .26), 9"),
('''GB.langit(s, SHOT[2][2], s.frame_end)
''', '''GB.langit(s, SHOT[2][2], s.frame_end)
bg = next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND")      # cahaya langit dinaikkan khusus di shot stadion supaya burung terbaca
for f, k in ((SHOT[2][2] - 1, bg.inputs[1].default_value), (SHOT[2][2], .50), (s.frame_end, .85)):
    bg.inputs[1].default_value = k
    bg.inputs[1].keyframe_insert("default_value", frame=f)
'''),
],
}
T = {}
for f, L in U.items():
    t = open(R + f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:90])
        t = t.replace(a, b)
    T[f] = t
for f, t in T.items():
    open(R + f, "w", encoding="utf8", newline="\n").write(t)
print("DIUBAH", list(T))
