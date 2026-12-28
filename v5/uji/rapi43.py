"""Garuda sinematik: bulu tak seragam dan terbelah, logam perunggu-emas yang kena cahaya, kepakan berat, dan pengaturan untuk dua adegan."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


p = "v5/scripts/garuda.py"
s = open(p, encoding="utf8").read()
i, j = s.index("def bahan(o):"), s.index("# ------------------------------------------------------------------ jalur terbang")
BAHAN = '''def bahan(o):
    """Bulu perunggu-emas yang bereaksi pada cahaya: serat halus, tepi terbelah, rona berbeda tiap helai, dan bara di batang serta ujungnya."""
    from jakarta import Simpul
    out = []

    def buat(nama, bulu_=True, dasar=((.030, .012, .004), (.21, .088, .020), (.80, .47, .13)), nyala=1., dingin=0., kasar=.40):
        s = Simpul(nama)
        s.m.use_backface_culling = False
        uv = s.buat("SeparateXYZ", s.buat("UVMap", uv_map="uv").outputs[0])
        at = s.buat("Attribute", attribute_name="sifat")
        c = s.buat("SeparateColor", at.outputs["Color"])
        nada, acak, rentang, panjang = c.outputs[0], c.outputs[1], c.outputs[2], at.outputs["Alpha"]
        u, vv = uv.outputs[0], uv.outputs[1]
        w = s.h("ABSOLUTE", s.h("MULTIPLY_ADD", u, 2., -1.))
        waktu, kuat = s.buat("Value"), s.buat("Value")
        waktu.name, kuat.name = "waktu", "kuat"
        kuat.outputs[0].default_value = 1.
        lw = s.buat("LayerWeight")
        lw.inputs["Blend"].default_value = .30
        siluet = s.h("POWER", lw.outputs["Facing"], 3.)
        gb = s.h("FRACT", s.h("SUBTRACT", rentang, s.h("MULTIPLY", waktu.outputs[0], .42)))      # denyut cahaya dari badan ke ujung sayap
        denyut = s.h("POWER", s.h("SUBTRACT", 1., s.h("MULTIPLY", s.h("ABSOLUTE", s.h("SUBTRACT", gb, .5)), 2.)), 5.)
        if bulu_:
            miring = s.h("SUBTRACT", vv, s.h("MULTIPLY", w, s.h("DIVIDE", .055, s.h("ADD", panjang, .06))))      # sepanjang serat, bukan melintang
            serat = s.h("SINE", s.h("MULTIPLY", miring, s.h("MULTIPLY_ADD", panjang, 620., 150.)))
            sisi = s.h("GREATER_THAN", u, .5)
            n = s.buat("TexNoise")
            kx = s.buat("CombineXYZ", s.h("MULTIPLY", miring, s.h("MULTIPLY_ADD", panjang, 26., 7.)), s.h("MULTIPLY", acak, 173.), s.h("MULTIPLY", sisi, 9.))
            s.l.new(kx.outputs[0], n.inputs["Vector"])
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1., 3
            belah = s.halus(n.outputs[0], .60, .70, 0., s.h("ADD", 0., .42) and .42)
            tepi_ = s.h("SUBTRACT", .985, s.h("MULTIPLY", belah, s.halus(vv, .12, .45)))
            s.isi(s.p.inputs["Alpha"], s.h("LESS_THAN", w, tepi_))
            batang = s.h("SUBTRACT", 1., s.halus(w, .012, .060))
            lereng = s.h("MULTIPLY", s.halus(vv, .25, .95), s.halus(w, .10, .85))
            pangkal = s.halus(vv, .0, .42)
            jauh = s.halus(s.jarak(), 3., 16., 1., .15)
            rona = s.h("ADD", s.h("MULTIPLY", nada, .34), s.h("ADD", s.h("MULTIPLY", acak, .26), s.h("MULTIPLY", lereng, .52)))
            rona = s.h("ADD", s.h("MULTIPLY", rona, s.h("MULTIPLY_ADD", pangkal, .80, .20)), s.h("MULTIPLY", serat, s.h("MULTIPLY", jauh, .055)))
            b = s.buat("Bump")
            b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .35, .012
            s.isi(b.inputs["Height"], s.h("ADD", s.h("MULTIPLY", serat, s.h("MULTIPLY", jauh, .30)), s.h("MULTIPLY", batang, 1.4)))
            s.isi(s.p.inputs["Normal"], b.outputs[0])
            ujung = s.h("POWER", s.halus(vv, .55, 1.), 2.)
            isi = s.h("ADD", s.h("MULTIPLY", batang, s.h("MULTIPLY_ADD", vv, .75, .30)), s.h("ADD", s.h("MULTIPLY", ujung, .34), s.h("MULTIPLY", lereng, .10)))
            isi = s.h("MULTIPLY", isi, s.h("MULTIPLY_ADD", acak, .8, .5))
            isi = s.h("ADD", s.h("MULTIPLY", isi, s.h("MULTIPLY_ADD", denyut, 2.4, .55)), s.h("MULTIPLY", siluet, .16))
        else:
            rona = s.h("MULTIPLY_ADD", nada, .75, .12)
            isi = s.h("ADD", s.h("MULTIPLY", nada, .05), s.h("MULTIPLY", siluet, .22))
        r = s.buat("ValToRGB")
        e = r.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = .05, (*dasar[0], 1), .95, (*dasar[2], 1)
        e.new(.48).color = (*dasar[1], 1)
        s.isi(r.inputs[0], rona)
        warna = r.outputs[0]
        bara = s.campur(vv if bulu_ else .5, (1., .20, .010), (1., .56, .10))
        if dingin:
            bara = s.campur(s.h("MULTIPLY", s.halus(vv, .35, 1.), dingin) if bulu_ else dingin, bara, (.10, .80, 1.))
        s.isi(s.p.inputs["Base Color"], warna)
        s.isi(s.p.inputs["Emission Color"], bara)
        s.isi(s.p.inputs["Emission Strength"], s.h("MULTIPLY", s.h("MULTIPLY", isi, kuat.outputs[0]), nyala))
        s.p.inputs["Metallic"].default_value, s.p.inputs["Roughness"].default_value = .62 if bulu_ else .30, kasar
        s.p.inputs["Sheen Weight"].default_value = .25 if bulu_ else 0.
        o.data.materials.append(s.m)
        out.append((waktu, kuat))
    buat("bulu garuda")
    buat("kulit garuda", False, ((.010, .004, .002), (.040, .016, .005), (.09, .04, .012)), .5, kasar=.7)
    buat("paruh garuda", False, ((.10, .045, .010), (.36, .19, .045), (.78, .52, .16)), .5, kasar=.22)
    buat("mata garuda", False, ((.02, .05, .06), (.02, .08, .10), (.05, .20, .25)), 26., .85, .08)
    buat("mata bulu", True, nyala=1.3, dingin=.75)
    return out


'''.replace("s.halus(n.outputs[0], .60, .70, 0., s.h(\"ADD\", 0., .42) and .42)", "s.halus(n.outputs[0], .60, .70, 0., .42)")
s = s[:i] + BAHAN + s[j:]
open(p, "w", encoding="utf8", newline="\n").write(s)

edit(p, [
    # dua adegan memakai burung yang sama dengan jalur, ukuran, dan irama berbeda
    ("DURASI, TIBA = 13.5, 9.0                # panjang adegan; saat burung berhenti di atas stage\n",
     "DURASI, TIBA = 13.5, 9.0                # panjang adegan; saat burung berhenti di atas stage\n"
     "LAHIR, GRAV, IRAMA = True, 9.8, 1.      # muncul dari piala; tarikan untuk kemiringan saat belok; pengali laju kepak\n"
     "LUNCUR = ((2.3, 4.5), (5.7, 7.2))       # rentang detik saat burung melayang tanpa mengepak\n"),
    ("def kurva(P):\n", '''def atur(**kw):
    """Sesuaikan jalur, ukuran, dan irama untuk adegan lain sebelum pasang()."""
    globals().update(kw)
    globals()["DIAM"] = V(JALUR[-1])


def kurva(P):
'''),
    # bulu tidak seragam: berputar, melengkung ke samping, dan panjangnya berbeda
    ("    x = y.cross(z)\n    acak = rnd.random()\n",
     "    q = Matrix.Rotation(rnd.gauss(0, .055 if L > .6 else .17), 3, y)      # tiap helai sedikit terpuntir\n    z = q @ z\n    x = y.cross(z)\n    acak, serong = rnd.random(), rnd.gauss(0, .020 if L > .6 else .075)\n    L *= 1 + rnd.gauss(0, .015 if L > .6 else .08)\n"),
    ("            p = V(pangkal) + y * (L * t) + x * sisi +", "            p = V(pangkal) + y * (L * t) + x * (sisi + serong * L * t * t) +"),
    # jalur: naik dulu dari piala, baru berbelok lebar
    ("JALUR = [(0., .10, 1.55), (.70, -.95, 1.95), (2.20, -.75, 2.50), (3.00, .70, 3.00), (1.80, 2.45, 3.45),", "JALUR = [(0., .0, 2.10), (.35, -1.10, 2.95), (1.90, -1.70, 3.75), (3.40, -.20, 4.05), (2.40, 2.00, 4.05),"),
    ("laju = np.array([.42 + .58 * ss(x, 0, 1.5) for x in t])", "laju = np.array([.42 + .58 * ss(x, 0, 1.5) if LAHIR else 1. for x in t])"),
    ("    laju[t < 0] = 0\n", "    if LAHIR:\n        laju[t < 0] = 0\n"),
    ("naik = V((0, 0, 9.8)) + V(acc[i]) * .95", "naik = V((0, 0, GRAV)) + V(acc[i]) * .95"),
    ("besar = np.array([.05 + .95 * ss(x, 0., 1.9) for x in t]) * SKALA", "besar = np.array([.05 + .95 * ss(x, 0., 1.9) if LAHIR else 1. for x in t]) * SKALA"),
    ("ayun * .085 * np.sin(2 * math.pi * (t - TIBA) / 1.5 - .9)", "ayun * .10 * SKALA * np.sin(2 * math.pi * (t - TIBA) / 1.5 - .9)"),
    # irama kepak: berat, turun kuat dan naik lebih cepat, tidak pernah sama persis
    ("campur(campur(1.45, 1.02, ss(x, .3, 2.)), 1 / 1.5, ss(x, TIBA - .7, TIBA + .8))", "campur(IRAMA * (1.02 + (.30 * (1 - ss(x, .3, 2.)) if LAHIR else 0) + .07 * math.sin(x * 1.3)), 1 / 1.5, ss(x, TIBA - .7, TIBA + .8))"),
    ("luncur = np.array([ss(x, 2.6, 3.3) * (1 - ss(x, 4.3, 5.0)) + .8 * ss(x, 5.9, 6.5) * (1 - ss(x, 6.9, 7.4)) for x in t])", "luncur = np.array([sum(ss(x, a - .4, a + .5) * (1 - ss(x, b - .5, b + .5)) for a, b in LUNCUR) for x in t])"),
    ("amp = np.array([33 + 13 *", "amp = np.array([39 + 3 * math.sin(x * .9) + 11 *"),
    ("(1 - .78 * luncur)", "(1 - .88 * luncur)"),
    ("    ayun = lambda tunda: math.sin(F - tunda)\n    laju = lambda tunda: math.cos(F - tunda)                 # positif = sayap naik\n",
     "    lekuk = lambda x: x + .42 * math.sin(x + 1.1)             # turun lebih lama dan bertenaga, naik lebih ringan\n"
     "    ayun = lambda tunda: math.sin(lekuk(F - tunda))\n    laju = lambda tunda: math.cos(lekuk(F - tunda)) * (1 + .42 * math.cos(F - tunda + 1.1))      # positif = sayap naik\n"),
    ("    lipat = (1 - H) * .55 + .18                              # sayap menekuk saat naik\n", "    lipat = (1 - H) * .85 + .24                              # sayap menekuk saat naik\n"),
    ("A * .52 * ayun(1.05)]", "A * .66 * ayun(1.25)]"),
    ("A * .42 * ayun(.55),", "A * .50 * ayun(.62),"),
    ("(-laju(1.35 + .5 * u) * A * .36", "(-laju(1.35 + .5 * u) * A * .40"),
    ("rot(\"Z\", campur(-2, 5, H) * (u - .55) * 2)", "rot(\"Z\", (campur(-2, 5, H) + 5 * m * max(0, -laju(.6)) - 7 * m * naik(.5)) * (u - .55) * 2)"),
    ("-.028 * m * ayun(.2)", "-.075 * m * ayun(.35)"),
    ("angguk = 2.2 * m * laju(.4)", "angguk = 3.4 * m * laju(.5)"),
    # cahaya dari bahan sekarang secukupnya; bentuk dibaca dari lampu
    ("campur(4.6, 2.3, ss(x, .1, 1.7))", "(campur(4.2, 1.35, ss(x, .1, 1.7)) if LAHIR else 1.35)"),
    ("campur(.85, .42, ss(x, .2, 1.8)) + .30", "(campur(.70, .20, ss(x, .2, 1.8)) if LAHIR else .16) + .24"),
])
s = open(p, encoding="utf8").read()
a = "    # pendar lembut di belakang burung"
assert s.count(a) == 1
s = s.replace(a, '''    # lampu khusus burung: tepi hangat dari belakang, tepi dingin dari samping, dan isi lembut dari depan bawah
    hanya = bpy.data.collections.new("hanya garuda")
    for x in rig.children:
        hanya.objects.link(x)
    for off, warna, daya, lebar in (((2.2, 5.2, 3.8), (1, .66, .30), 1500., 2.6), ((-5.0, 2.6, 2.2), (.40, .64, 1), 820., 2.4), ((1.2, -5.0, -1.6), (1, .80, .60), 330., 3.4), ((-2.4, -3.6, 4.4), (.86, .90, 1), 420., 2.6)):
        L = bpy.data.lights.new("rias garuda", "AREA")
        L.energy, L.color, L.size, L.volume_factor = daya * SKALA ** 2, warna, lebar * SKALA, 0
        o = bpy.data.objects.new("rias garuda", L)
        bpy.context.collection.objects.link(o)
        kunci(o, "location", F + geser, g["P"] + np.array(off) * SKALA)
        o.rotation_euler = (-V(off)).to_track_quat("-Z", "Y").to_euler()
        o.light_linking.receiver_collection = hanya
''' + a)
s = s.replace("    o.visible_shadow = False\n    print(\"GARUDA titik\"", "    print(\"GARUDA titik\"")
open(p, "w", encoding="utf8", newline="\n").write(s)
print("rapi43 ok")
