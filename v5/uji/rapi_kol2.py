D = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/"
def ubah(nama, L):
    t = open(D + nama, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (nama, t.count(a), a[:80])
        t = t.replace(a, b)
    open(D + nama, "w", encoding="utf8").write(t)
ubah("kic_kolosal.py", [
('AWAN = ("Cumulus", "Awan", "Cloud")\n', 'AWAN = ("Cumulus", "Awan", "Cloud")\nHINDARI = ("Monas",)         # tugu yang dilewati di atasnya; jalur dinaikkan bila sayap akan menyentuhnya\n'),
('def rekam(s, burung, F, L, zp, pusat, jari):', '''def tugu(s, jari):
    """(x, y, jari-jari, puncak) bagian atas tiap tugu yang harus dilewati."""
    out = []
    for n in HINDARI:
        T = [o for o in s.objects if o.type == "MESH" and o.name.startswith(n)]
        if not T:
            continue
        Q = np.concatenate([ukur_satu(o) for o in T])
        p = Q[:, 2].max()
        a = Q[Q[:, 2] > p - .9 * jari]                               # hanya bagian setinggi sayap yang turun
        c = (a[:, :2].min(0) + a[:, :2].max(0)) / 2
        out.append((c[0], c[1], np.hypot(*(a[:, :2] - c).T).max() + .06 * jari, p))
    return out


def ukur_satu(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    q = np.empty(len(m.vertices) * 3, "f4")
    m.vertices.foreach_get("co", q)
    e.to_mesh_clear()
    M = np.array(e.matrix_world)
    return q.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def rekam(s, burung, F, L, zp, pusat, jari):'''),
("    B, U, R, rendah, tapak = [], [], [], [], []\n", "    B, U, R, rendah, tapak = [], [], [], [], []\n    T = tugu(s, jari)\n    tinggi = [[] for _ in T]\n"),
("        d = np.hypot(q[:, 0] - pusat.x, q[:, 1] - pusat.y) < jari * 1.35\n", "        for k, (x, y, rr, p) in enumerate(T):\n            d = np.hypot(q[:, 0] - x, q[:, 1] - y) < rr\n            tinggi[k].append(max(0, p + .10 * jari - q[d, 2].min()) if d.any() else 0)\n        d = np.hypot(q[:, 0] - pusat.x, q[:, 1] - pusat.y) < jari * 1.35\n"),
("    z = kontak + lembut(naik, 1.2) * (n < i)\n", '''    z = kontak + lembut(naik, 1.2) * (n < i)
    for k, h in enumerate(tinggi):                                   # naik landai sebelum tugu, turun landai sesudahnya
        h, w = np.maximum(0, np.array(h) - kontak * (np.array(h) > 0)), 40
        a = np.array([h[max(0, j - w):j + w + 1].max() for j in n])
        z += np.maximum(lembut(a, 16), 0) * ss(i - n, 0, 60)
        print("TUGU", HINDARI[k], "jalur dinaikkan sampai", round(float(a.max()), 2))
'''),
("    awan = F[0] + .52 * (a - F[0])\n", '''    A = [(o.matrix_world @ V(k)).z for o in s.objects if o.type == "MESH" and o.name.startswith(AWAN) for k in o.bound_box]
    awan = float(F[int(np.argmax(B[:, 2] < max(A) - .5 * jari))]) if A else F[0] + .35 * (a - F[0])      # badan masuk ke puncak awan
'''),
("            P_.append((awan - 20, awan + 24, 14, 4.6, .055, .013))", "            P_.append((awan - 12, awan + 30, 12, 4.6, .055, .013))"),
("(q * (1.30 + .12 * np.sin(math.pi * u)))", "(q * (1.06 + .10 * np.sin(math.pi * u)))"),
("(jari * (3.55 + .95 * u))", "(jari * (3.05 + 1.05 * u))"),
("d.dof.aperture_fstop, d.dof.aperture_blades = True, cari(BURUNG), 2.8, 9", "d.dof.aperture_fstop, d.dof.aperture_blades = True, cari(BURUNG), 2.0 / S, 9        # dibagi skala: blur sekuat f/2 di dunia nyata, supaya kota tidak tampak seperti miniatur"),
])
ubah("kic_gbk.py", [
("        if any((o_ - dunia(p).xy).length < 0 for o_ in ()):\n            continue\n", ""),
("            d.aperture_fstop = FSTOP\n", "            d.aperture_fstop = FSTOP / max(.01, METER or min(1.0, tempat(keluarga(cari(STADION)), None)[\"a\"] / 33))        # f-stop mengikuti skala scene\n"),
])
t = open(D + "rakit.py", encoding="utf8").read()
def g(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a[:80]); t = t.replace(a, b)
g("import kic_blok as BK\n", "import kic_blok as BK\nimport kic_gbk as GB\nimport kic_kolosal as KO\n")
a, b = t.index("# ---------------------------------------------------------------- ruang kamera dan burung"), t.index("# ---------------------------------------------------------------- buang bentuk lama")
t = t[:a] + t[b:]
g('"Arteri", "Lajur")', '"Arteri", "Lajur",\n         "Jejak emas", "Bara sumber", "Bara naik", "Pijar", "Debu atap", "Orbit emas 1", "Orbit emas 2", "Orbit emas 3")       # efek lama diganti efek kic_kolosal')
g('print("PLAZA di z", round(z_plaza, 2), flush=True)\n', '''print("PLAZA di z", round(z_plaza, 2), flush=True)

# ---------------------------------------------------------------- Garuda kolosal, kamera, efek, dan ruang bebasnya
hero = bpy.data.objects["Hero_Bird"]
W = KO.gerak()
SHOT = KO.sinema(W)
print("BULU", KO.bulu(hero, S_KOTA), flush=True)
B, U = W["B"], W["U"]
E, garis = [], []
for o, K, f0, f1 in SHOT:
    for f in range(max(0, f0 - 1), min(f1, len(K))):
        E.append(V(K[f]))
        if f % 3 == 0:                                       # garis pandang kamera ke badan dan kedua ujung sayap
            for q in (B[f], U[f, 0], U[f, 1]):
                garis += [K[f] + (q - K[f]) * x for x in np.linspace(.08, .95, 14)]
sayap = np.concatenate([B[:, None] + (U[:, [i]] - B[:, None]) * np.linspace(0, 1, 6)[None, :, None] for i in (0, 1)], 1).reshape(-1, 3)
mata, garis = np.array([tuple(p) for p in E]), np.array(garis)


def bebas(x, y, z, jari, sela):
    """Tabung setinggi z di (x, y) tidak menyentuh sapuan sayap, tidak dekat kamera, dan tidak memotong garis pandang."""
    for Q, r_, bawah in ((sayap, 2.2, 1.6), (mata, max(3.5, sela * .7), 1.5), (garis, .6, .5)):
        if ((np.hypot(Q[:, 0] - x, Q[:, 1] - y) < jari + r_) & (Q[:, 2] < z + bawah)).any():
            return False
    return True


''')
g("LD.kamera(s, 2.8, None, .5)                                       # f-stop yang sudah dianimasikan v5k dipertahankan\n", "s.render.use_motion_blur, s.render.motion_blur_shutter, s.render.motion_blur_position = True, .5, \"CENTER\"\n")
g("LD.compositor(s)\n", '''LD.compositor(s)
bebas_ = [(SENAYAN.x + d * math.cos(math.radians(q)), SENAYAN.y + d * math.sin(math.radians(q)), 1.7) for q in range(66, 137, 5) for d in (12, 15, 18)]
GB.atur(METER=S_KOTA, BEBAS=bebas_, MATAHARI=(5.0, -1.5))         # bidang pandang shot 3 dibiarkan terbuka
GB.suasana()
GB.langit(s, SHOT[2][2], s.frame_end)
GB.akhir(s, compositor=False)
for o, *_ in SHOT:
    o.data.dof.aperture_fstop = 2.0 / S_KOTA
s.frame_set(1)
''')
open(D + "rakit.py", "w", encoding="utf8").write(t)
