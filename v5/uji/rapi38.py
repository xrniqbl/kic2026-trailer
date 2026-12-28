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
    ("(.84, .17, .205, .210), (1.00, .27, .180, .185), (1.15, .35, .176, .180), (1.29, .40, .180, .178),",
     "(.84, .17, .255, .258), (1.00, .27, .215, .218), (1.15, .35, .190, .195), (1.29, .40, .184, .182),"),
    # bulu mengikuti arah permukaan yang sebenarnya, jadi leher depan ikut tertutup
    ("            d = (p1 - p).normalized()\n            if y > 1.40",
     "            d = (p1 - p).normalized()\n            nrm = V((-a * math.sin(q), 0, b * math.cos(q))).cross(d)\n"
     "            nrm = (nrm if nrm.dot(V((math.cos(q), 0, math.sin(q)))) > 0 else -nrm).normalized()\n            if y > 1.40"),
    ("bulu(J, p - nrm * .012, d + nrm * (.16 + rnd.uniform(0, .05)), nrm,", "bulu(J, p - nrm * campur(.010, .002, kecil), d + nrm * (campur(.17, .24, kecil) + rnd.uniform(0, .06)), nrm,"),
    # kepala lebih besar dan leher lebih pendek
    ('    me = bpy.data.meshes.new("garuda")\n    me.from_pydata(J.v, [], J.f)\n', '''    pusat, turun = T["kepala"].copy(), V((0, -.13, -.045))      # kepala elang: lebih besar, leher lebih pendek
    for i, w in enumerate(J.bobot):
        k = sum(b for n, b in w if n in ("kepala", "jambul"))
        l2 = sum(b for n, b in w if n == "leher2")
        if k or l2:
            J.v[i] = tuple(pusat + (V(J.v[i]) - pusat) * (1 + .34 * k + .10 * l2) + turun * (k + .55 * l2))
    T["jambul"] = pusat + (T["jambul"] - pusat) * 1.34 + turun
    T["kepala"], T["leher2"] = pusat + turun, T["leher2"] + turun * .4
    me = bpy.data.meshes.new("garuda")
    me.from_pydata(J.v, [], J.f)
'''),
    ("(0, 1.54, .395), (0, 1.63, .400), (0, 1.72, .385), (0, 1.80, .345), (0, 1.845, .285), (0, 1.850, .225), (0, 1.838, .185)]",
     "(0, 1.50, .400), (0, 1.60, .420), (0, 1.70, .418), (0, 1.79, .390), (0, 1.855, .335), (0, 1.880, .262), (0, 1.868, .195), (0, 1.850, .150)]"),
    ("[(.088, .082), (.076, .074), (.060, .062), (.043, .050), (.027, .036), (.013, .020), (.002, .003)], kep, .9, 14, 2)",
     "[(.100, .098), (.088, .092), (.070, .080), (.052, .066), (.036, .050), (.022, .032), (.010, .015), (.001, .002)], kep, .9, 16, 2)"),
    # warna: emas pekat, terang hanya di batang, tepi, dan ujung
    ('hitung("MULTIPLY", hitung("POWER", gel, 2.2), .42), .10)', 'hitung("MULTIPLY", hitung("POWER", gel, 2.6), .20), .035)'),
    ('hitung("MULTIPLY", batang, 1.15)', 'hitung("MULTIPLY", batang, .85)'),
    ('hitung("MULTIPLY", tepi, .62)', 'hitung("MULTIPLY", tepi, .30)'),
    ('hitung("MULTIPLY", ujung, .50)', 'hitung("MULTIPLY", ujung, .22)'),
    ('isi = hitung("MULTIPLY_ADD", nada, .5, .12)', 'isi = hitung("MULTIPLY_ADD", nada, .30, .05)'),
    ("(1, .13, .012, 1), 1, (1, .80, .42, 1)", "(1, .085, .004, 1), 1, (1, .60, .17, 1)"),
    ("= (1, .30, .035, 1)", "= (1, .19, .012, 1)"),
    ("= (1, .52, .12, 1)", "= (1, .36, .045, 1)"),
    ('hitung("MULTIPLY", lw.outputs["Facing"], .34)', 'hitung("MULTIPLY", lw.outputs["Facing"], .16)'),
    ('hitung("MULTIPLY_ADD", kilau, 1.5, .82)', 'hitung("MULTIPLY_ADD", kilau, 1.7, .85)'),
    ('buat("paruh garuda", False, (.62, .34, .08), 1.5)', 'buat("paruh garuda", False, (.70, .36, .07), .9)'),
    ("(.1, .3, .4), 9., .95)", "(.1, .3, .4), 14., .97)"),
    ("(.05, .20, .24), 1.5, .85)", "(.05, .20, .24), 1.2, .60)"),
    # berhenti: kepala menoleh ke samping seperti garuda, dada ke penonton
    ("toleh = belok * campur(1, 0, H) + H * (13 * math.sin((t[i] - TIBA) * .85) * ss(t[i], TIBA + .6, TIBA + 2.))",
     "toleh = belok * campur(1, 0, H) + ss(t[i], TIBA - .5, TIBA + .9) * (-58 + 7 * math.sin((t[i] - TIBA) * .9))"),
    ("tunduk = campur(-4, -54, H)", "tunduk = campur(-4, -40, H)"),
    ('C = C @ di(T[n], rot("Z", toleh * a) @ rot("X", tunduk * a))', 'C = C @ di(T[n], rot("X", tunduk * a) @ rot("Z", toleh * a))'),
    # juntai: jatuh lebih cepat saat berhenti dan menyebar seperti kipas
    ("a = -v * 3.6 + np.array([0, 0, -3.4]) + angin",
     "sebar = np.zeros((len(B), K, 3))\n            sebar[..., 0] = (np.arange(len(B))[:, None] - 2) * campur(.4, -1.6, H)\n            a = -v * 3.6 + np.array([0, 0, campur(-3.2, -7.5, H)]) + sebar + angin"),
    ("d = V((.10 * t, -1, 0)).normalized()\n        N =", "d = V((.17 * t, -1, 0)).normalized()\n        N ="),
    ("pj, ruas = 2.9 - .32 * abs(t), 9", "pj, ruas = 2.75 - .30 * abs(t), 9"),
    # jejak: lembut, lebar, dan hanya kuat saat melayang
    ("enumerate(((.050, 1.5, 1.7, (1, .50, .12)), (.030, 1.1, .9, (1, .34, .05)), (.022, .8, .6, (1, .25, .03))) * 2):",
     "enumerate(((.16, 1.7, .55, (1, .34, .05)), (.10, 1.3, .30, (1, .22, .02)), (.07, 1.0, .18, (1, .16, .01))) * 2 + ((.42, 1.25, .16, (1, .26, .03)),)):"),
    ("        T = lembut(T, 1.5)\n", '''        T = lembut(T, 5)
        cepat = np.linalg.norm(np.gradient(g["P"], 1 / 60, axis=0), axis=1)
        tebal = np.clip(cepat / 4 - .25, 0, 1) * np.clip(1.25 - g["amp"] / 30, .12 if j < 6 else .8, 1)
        tebal = lembut(tebal[:, None], 10)[:, 0]
'''),
    ("v += [tuple(p + s * lebar * w) for p, w in zip(T, q) for s in (-1, 1)]", "v += [tuple(p + s * lebar * (.25 + .75 * k) * w) for p, w, k in zip(T, q, tebal) for s in (-1, 1)]"),
    ('        m, N, l, e = cahaya_kosong("jejak", warna, 0)\n', '''        me.attributes.new("tebal", "FLOAT", "POINT").data.foreach_set("value", np.tile(np.repeat(tebal, 2), 2).astype("f4"))
        m, N, l, e = cahaya_kosong("jejak", warna, 0)
        tb = N.new("ShaderNodeAttribute")
        tb.attribute_name = "tebal"
'''),
    ('l.new(h("MULTIPLY", h("MULTIPLY", ada, lintang), laju.outputs[0]), e.inputs[1])', 'l.new(h("MULTIPLY", h("MULTIPLY", h("MULTIPLY", ada, lintang), laju.outputs[0]), tb.outputs["Fac"]), e.inputs[1])'),
    ("kuat * campur(1, .28, ss(x, TIBA - .3, TIBA + 1.4))", "kuat"),
    ("def pasang(geser=1):\n", '''def hadap(papan, cam):
    """Pendar dan gelombang cahaya selalu menghadap kamera."""
    for o in papan:
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = cam, "TRACK_Z", "UP_Y"


def pasang(geser=1):
'''),
    ('    dekat = "dekat" in a\n', '    dekat = "dekat" in a\n    hadap(papan, cam)\n'),
    ('        for b in papan:\n            b.rotation_euler = (cam.location - b.location).to_track_quat("Z", "Y").to_euler()\n', ""),
])

edit("v5/scripts/panggung.py", [
    ("N, BEAT, LONG = 180, 9, 144\n", "import garuda as GA\nN, BEAT = 324, 9          # 13,5 detik: Garuda terbang mengitari stage lalu berhenti di atasnya\n"),
    ("    penonton.sambung(C)\n", "    penonton.sambung(C, True)\n"),
    ("    sys.path.insert(0, os.path.join(HERE))\n", "    *_, papan = GA.pasang(1)\n    GA.hadap(papan, cam)\n    sys.path.insert(0, os.path.join(HERE))\n"),
    ("        e = 1 - (1 - u) ** 1.7                    # terbang rendah di antara penonton, lalu naik ke atas stage\n        y = -17.6 + 12.9 * e\n",
     "        e = 1 - (1 - min(1, u / .92)) ** 2.0     # maju di antara penonton, lalu melambat sampai diam\n        y = -17.6 + 7.4 * e\n"),
    ("(path(y) * (1 - ss(u, .3, .6)) - .25 * ss(u, .4, 1), y, .55 + .85 * ss(u, .05, .45) + .25 * ss(u, .5, 1))", "(path(y) + .10 * math.sin(u * 5), y, .55 + .80 * ss(u, .02, .40))"),
    ("t = V((0, 1.5 * (1 - e), 1.75 - .25 * ss(u, .3, 1)))", "t = V((.35 * math.sin(u * 6.2) * (1 - ss(u, .5, .7)), 0, 1.75 + 2.05 * ss(u, .05, .45)))"),
    ("        cam.data.lens = 25 + 5 * e\n", "        cam.data.lens = 24 - 2 * ss(u, .1, .6)\n"),
    ("(cam.location - t).length, 5.6\n", "(cam.location - V((0, 0, 3))).length, 9.\n"),
    ("        K.ke(s, x % LONG + 1)\n        K.buram(s, frame, x, x % LONG + 1,", "        K.ke(s, x + 1)\n        K.buram(s, frame, x, x + 1,"),
])
print("rapi38 ok")
