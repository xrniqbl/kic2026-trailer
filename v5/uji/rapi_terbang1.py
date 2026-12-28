F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_terbang_garuda.py"
t = open(F, encoding="utf8").read()
L = [
    # kipas ekor: tulang di kanan harus berputar ke kanan saat mengembang
    ("Ru(atas, -u * 24 * float(", "Ru(atas, u * 24 * float("),
    # skala rig dibaca setelah scene diperbarui
    ("    T = kenali(rig)\n    B = rig.data.bones\n    s.render.fps", "    bpy.context.view_layer.update()\n    T = kenali(rig)\n    B = rig.data.bones\n    s.render.fps"),
    # seluruh jalur masuk diangkat setinggi kaki, jadi burung selalu datang dari atas atap
    ("    masuk = ss(F_, SENTUH - 34, SENTUH)[:, None]\n    geser[:SENTUH - 1] = (geser[SENTUH - 1] * masuk)[:SENTUH - 1]\n", "    geser[:SENTUH - 1] = geser[SENTUH - 1]                            # seluruh jalur masuk ikut terangkat setinggi kaki\n"),
    ("| koreksi cakar maks\", round(float(np.abs(geser).max()), 2))", "| tinggi badan di atas cakar\", round(float(geser[SENTUH - 1][2]), 2))"),
    # ekor menekan ke bawah saat mengerem, lalu terangkat sebelum menyentuh atap
    ("+ 30 * ss(f, 156, 172) * (1 - ss(f, 200, 216)) + 6 * ss(f, 206, 226)", "+ 24 * ss(f, 156, 170) * (1 - ss(f, 176, 194)) - 16 * ss(f, 180, 196) * (1 - ss(f, 200, 216)) + 6 * ss(f, 206, 226)"),
    ("FPS * 1.15, 6), -38, 38)", "FPS * .75, 6), -26, 26)"),
    ("31 * b - 50 * lipat(210, 232)", "31 * b - 36 * lipat(210, 232)"),
    ("* 26 * (k(\"tips\", \"kipas\") - .55)", "* 34 * (k(\"tips\", \"kipas\") - .55)"),
    ("38 * ss(f, 214, 219) - 64 * ss(f, 229, 234)", "36 * ss(f, 213, 220) - 60 * ss(f, 228, 235)"),
    ("        a = math.radians(1) * 0 + g[i] * (1 -", "        a = g[i] * (1 -"),
    ("    v = v * (1 - ss(f, 158, SENTUH + 1)) ** 1.0\n", "    v = v * (1 - ss(f, 158, SENTUH + 1))\n"),
    (" - 6 * ss(f, 214, 220) + 0 * f\n", " - 6 * ss(f, 214, 220)\n"),
    ("(22 + 0 * f) * buka", "22 * buka"),
]
for a, b in L:
    assert t.count(a) == 1, (t.count(a), a[:90])
    t = t.replace(a, b)
open(F, "w", encoding="utf8", newline="\n").write(t)
G = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/uji/cek_terbang.py"
t = open(G, encoding="utf8").read()
a = t.index("rd = min(")
b = t.index("up = A(")
t = t[:a] + '''rd = [(round(p[k][2] - 22, 2), f + 1, n) for f, x in enumerate(X) for n, p in x.items() for k in (0, 1) if abs(p[k][0]) < 45 and abs(p[k][1]) < 35 and "Talon" not in n]
print("TERENDAH di atas atap (selain cakar)", min(rd), "| tinggi badan frame 150-200", [round(X[f - 1]["Pelvis"][0][2] - 22, 1) for f in range(150, 201, 10)])
e = lambda f: round(np.linalg.norm(np.array(X[f - 1]["Tail_0"][1]) - np.array(X[f - 1]["Tail_4"][1])), 1)
print("LEBAR EKOR terbang", e(40), "menukik", e(125), "mengerem", e(180), "diam", e(240))
''' + t[b:]
open(G, "w", encoding="utf8").write(t)
print("DIUBAH")
