"""Garuda: kepala dan dada elang, bulu leher, emas lebih pekat, jejak lembut; lalu pasang di stage (13,5 detik)."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/garuda.py", [
    ("(-.52, -.02, .25, .22), (-.18, -.06, .345, .325), (.16, -.05, .385, .365), (.44, .00, .345, .330), (.66, .08, .262, .262),",
     "(-.52, -.02, .27, .24), (-.18, -.06, .385, .355), (.16, -.06, .450, .420), (.44, -.01, .425, .400), (.66, .08, .330, .325),"),
    ("(.84, .17, .205, .210), (1.00, .27, .180, .185), (1.15, .35, .176, .180), (1.29, .40, .180, .178),", "(.84, .17, .255, .258), (1.00, .27, .215, .218), (1.15, .35, .190, .195), (1.29, .40, .184, .182),"),
    # bulu mengikuti arah permukaan yang sebenarnya, jadi leher depan ikut tertutup
    ("            p1 = V((a1 * math.cos(q), y - .05, z1 + b1 * math.sin(q)))\n            d = (p1 - p).normalized()\n",
     "            p1 = V((a1 * math.cos(q), y - .05, z1 + b1 * math.sin(q)))\n            d = (p1 - p).normalized()\n            nrm = V((-a * math.sin(q), 0, b * math.cos(q))).cross(d)\n            nrm = (nrm if nrm.dot(V((math.cos(q), 0, math.sin(q)))) > 0 else -nrm).normalized()\n"),
    ("bulu(J, p - nrm * .012, d + nrm * (.16 + rnd.uniform(0, .05)), nrm,", "bulu(J, p - nrm * campur(.010, .002, kecil), d + nrm * (campur(.17, .24, kecil) + rnd.uniform(0, .06)), nrm,"),
    # kepala lebih besar dan leher lebih pendek
    ('    me = bpy.data.meshes.new("garuda")\n    me.from_pydata(J.v, [], J.f)\n', '''    pusat = T["kepala"].copy()                               # kepala elang: lebih besar, leher lebih pendek
    for i, w in enumerate(J.bobot):
        k = sum(b for n, b in w if n in ("kepala", "jambul"))
        l2 = sum(b for n, b in w if n == "leher2")
        if k or l2:
            p = V(J.v[i])
            J.v[i] = tuple(pusat + (p - pusat) * (1 + .34 * k + .10 * l2) + V((0, -.13, -.045)) * (k + .55 * l2))
    T["jambul"] = pusat + (T["jambul"] - pusat) * 1.34 + V((0, -.13, -.045))
    T["kepala"] = pusat + V((0, -.13, -.045))
    T["leher2"] = T["leher2"] + V((0, -.05, -.02))
    me = bpy.data.meshes.new("garuda")
    me.from_pydata(J.v, [], J.f)
'''),
    ("    tabung(J, [(0, 1.54, .395), (0, 1.63, .400), (0, 1.72, .385), (0, 1.80, .345), (0, 1.845, .285), (0, 1.850, .225), (0, 1.838, .185)],\n           [(.088, .082), (.076, .074), (.060, .062), (.043, .050), (.027, .036), (.013, .020), (.002, .003)], kep, .9, 14, 2)\n",
     "    tabung(J, [(0, 1.50, .400), (0, 1.60, .420), (0, 1.70, .418), (0, 1.79, .390), (0, 1.855, .335), (0, 1.880, .262), (0, 1.868, .195), (0, 1.850, .150)],\n           [(.100, .098), (.088, .092), (.070, .080), (.052, .066), (.036, .050), (.022, .032), (.010, .015), (.001, .002)], kep, .9, 16, 2)\n"),
    # warna: emas pekat, terang hanya di batang, tepi, dan ujung
    ('isi = hitung("ADD", hitung("MULTIPLY", hitung("POWER", gel, 2.2), .42), .10)', 'isi = hitung("ADD", hitung("MULTIPLY", hitung("POWER", gel, 2.6), .20), .035)'),
    ('hitung("MULTIPLY", batang, 1.15)', 'hitung("MULTIPLY", batang, .85)'), ('hitung("MULTIPLY", tepi, .62)', 'hitung("MULTIPLY", tepi, .30)'), ('hitung("MULTIPLY", ujung, .50)', 'hitung("MULTIPLY", ujung, .22)'),
    ('isi = hitung("MULTIPLY_ADD", nada, .5, .12)', 'isi = hitung("MULTIPLY_ADD", nada, .30, .05)'),
    ("(1, .13, .012, 1), 1, (1, .80, .42, 1)", "(1, .085, .004, 1), 1, (1, .60, .17, 1)"), ("= (1, .30, .035, 1)", "= (1, .19, .012, 1)"), ("= (1, .52, .12, 1)", "= (1, .36, .045, 1)"),
    ('hitung("MULTIPLY", lw.outputs["Facing"], .34)', 'hitung("MULTIPLY", lw.outputs["Facing"], .16)'), ('hitung("MULTIPLY_ADD", kilau, 1.5, .82)', 'hitung("MULTIPLY_ADD", kilau, 1.7, .85)'),
    ('buat("paruh garuda", False, (.62, .34, .08), 1.5)', 'buat("paruh garuda", False, (.70, .36, .07), .9)'), ("(.1, .3, .4), 9., .95)", "(.1, .3, .4), 14., .97)"), ("(.05, .20, .24), 1.5, .85)", "(.05, .20, .24), 1.2, .60)"),
    # berhenti: kepala menoleh ke samping seperti garuda, dada ke penonton
    ("toleh = belok * campur(1, 0, H) + H * (13 * math.sin((t[i] - TIBA) * .85) * ss(t[i], TIBA + .6, TIBA + 2.))", "toleh = belok * campur(1, 0, H) + ss(t[i], TIBA - .5, TIBA + .9) * (-58 + 7 * math.sin((t[i] - TIBA) * .9))"),
    ("tunduk = campur(-4, -54, H)", "tunduk = campur(-4, -40, H)"),
    ('C = C @ di(T[n], rot("Z", toleh * a) @ rot("X", tunduk * a))', 'C = C @ di(T[n], rot("X", tunduk * a) @ rot("Z", toleh * a))'),
    # juntai: jatuh lebih cepat saat berhenti dan menyebar seperti kipas
    ("np.array([0, 0, -3.4]) + angin", "np.array([0, 0, campur(-3.2, -7.5, H)]) + np.stack([(np.arange(len(B))[:, None] - 2) * campur(.5, 1.5, H) * np.ones((1, K)) * np.sign(-1 if H > .5 else 1), np.zeros((len(B), K)), np.zeros((len(B), K))], 2) + angin"),
    ("d = V((.10 * t, -1, 0)).normalized()\n        N =", "d = V((.17 * t, -1, 0)).normalized()\n        N ="),
    ("pj, ruas = 2.9 - .32 * abs(t), 9", "pj, ruas = 2.75 - .30 * abs(t), 9"),
    # jejak: lembut, lebar, dan hanya kuat saat melayang
    ("(((.050, 1.5, 1.7, (1, .50, .12)), (.030, 1.1, .9, (1, .34, .05)), (.022, .8, .6, (1, .25, .03))) * 2)", "(((.16, 1.7, .55, (1, .34, .05)), (.10, 1.3, .30, (1, .22, .02)), (.07, 1.0, .18, (1, .16, .01))) * 2 + ((.42, 1.25, .16, (1, .26, .03)),))"),
    ("        T = lembut(T, 1.5)\n", "        T = lembut(T, 5)\n        cepat = np.linalg.norm(np.gradient(g[\"P\"], 1 / 60, axis=0), axis=1)\n        tebal = np.clip(cepat / 4 - .25, 0, 1) * np.clip(1.25 - g[\"amp\"] / 30, .12 if j < 6 else .8, 1)\n        tebal = lembut(tebal[:, None], 10)[:, 0]\n"),
    ("v += [tuple(p + s * lebar * w) for p, w in zip(T, q) for s in (-1, 1)]", "v += [tuple(p + s * lebar * (.25 + .75 * h_) * w) for p, w, h_ in zip(T, q, tebal) for s in (-1, 1)]"),
    ('        m, N, l, e = cahaya_kosong("jejak", warna, 0)\n', '        me.attributes.new("tebal", "FLOAT", "POINT").data.foreach_set("value", np.tile(np.repeat(tebal, 2), 2).astype("f4"))\n        m, N, l, e = cahaya_kosong("jejak", warna, 0)\n        tb = N.new("ShaderNodeAttribute")\n        tb.attribute_name = "tebal"\n'),
    ('l.new(h("MULTIPLY", h("MULTIPLY", ada, lintang), laju.outputs[0]), e.inputs[1])', 'l.new(h("MULTIPLY", h("MULTIPLY", h("MULTIPLY", ada, lintang), laju.outputs[0]), tb.outputs["Fac"]), e.inputs[1])'),
    ("campur(1, .28, ss(x, TIBA - .3, TIBA + 1.4))", "1."),
    ("def pasang(geser=1):\n", "def hadap(papan, cam):\n    \"\"\"Pendar dan gelombang cahaya selalu menghadap kamera.\"\"\"\n    for o in papan:\n        c = o.constraints.new(\"TRACK_TO\")\n        c.target, c.track_axis, c.up_axis = cam, \"TRACK_Z\", \"UP_Y\"\n\n\ndef pasang(geser=1):\n"),
    ("    dekat = \"dekat\" in a\n", "    dekat = \"dekat\" in a\n    hadap(papan, cam)\n"),
    ("        for b in papan:\n            b.rotation_euler = (cam.location - b.location).to_track_quat(\"Z\", \"Y\").to_euler()\n", ""),
])

edit("v5/scripts/panggung.py", [
    ("N, BEAT, LONG = 180, 9, 144\n", "import garuda as GA\nN, BEAT = 324, 9          # 13,5 detik: Garuda terbang mengitari stage lalu berhenti di atasnya\n"),
    ("    penonton.sambung(C)\n", "    penonton.sambung(C, True)\n"),
    ("    sys.path.insert(0, os.path.join(HERE))\n", "    *_, papan = GA.pasang(1)\n    GA.hadap(papan, cam)\n    sys.path.insert(0, os.path.join(HERE))\n"),
    ("        u = f / N\n        e = 1 - (1 - u) ** 1.7                    # terbang rendah di antara penonton, lalu naik ke atas stage\n        y = -17.6 + 12.9 * e\n",
     "        u = f / N\n        e = 1 - (1 - min(1, u / .92)) ** 2.0     # maju di antara penonton, lalu melambat sampai diam\n        y = -17.6 + 7.4 * e\n"),
    ("cam.location = (path(y) * (1 - ss(u, .3, .6)) - .25 * ss(u, .
