"""Garuda di stage: emas pekat (tidak disorot lampunya sendiri), melayang di atas logo, jejak selembut kain, waktu film 115,95 detik."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/garuda.py", [
    # jalur: lahir dari piala, satu putaran penuh, lalu naik dan berhenti di atas logo
    ("(3.90, 5.35, 4.95), (1.25, 4.75, 5.00), (.18, 2.75, 5.25), (.0, 1.05, 5.70), (.0, .20, 6.00)]", "(4.10, 5.30, 4.80), (1.70, 4.70, 4.55), (.45, 3.00, 4.70), (.06, 1.40, 5.60), (.0, .35, 6.95), (.0, .0, 7.75)]"),
    ("SKALA = .92\n", "SKALA = 1.06\n"),
    ("pj, ruas = 2.75 - .30 * abs(t), 9", "pj, ruas = 2.05 - .20 * abs(t), 9"),
    # batang bulu kecil lebih halus, supaya lapisan bulu tidak tampak seperti rajutan
    ('hitung("MULTIPLY", batang, 1.9)', 'hitung("MULTIPLY", batang, hitung("MULTIPLY_ADD", halus(panjang, .04, .40), 1.35, .50))'),
    ('hitung("MULTIPLY", tepi, .95)', 'hitung("MULTIPLY", tepi, .70)'),
    ("(1, .085, .004, 1), 1, (1, .60, .17, 1)", "(1, .055, .002, 1), 1, (1, .52, .10, 1)"),
    ("= (1, .19, .012, 1)", "= (1, .14, .006, 1)"),
    ("= (1, .36, .045, 1)", "= (1, .30, .025, 1)"),
    # jejak: selendang cahaya lebar yang hanya muncul saat melayang
    ("((.16, 1.7, .55, (1, .34, .05)), (.10, 1.3, .30, (1, .22, .02)), (.07, 1.0, .18, (1, .16, .01))) * 2 + ((.42, 1.25, .16, (1, .26, .03)),)",
     "((.34, 1.5, .26, (1, .28, .03)), (.26, 1.2, .14, (1, .18, .015)), (.20, .9, .09, (1, .12, .008))) * 2 + ((.60, 1.35, .20, (1, .22, .02)),)"),
    ('np.clip(1.25 - g["amp"] / 30, .12 if j < 6 else .8, 1)', 'np.clip(1.3 - g["amp"] / 24, 0 if j < 6 else .7, 1)'),
    ("        T = lembut(T, 5)\n", "        T = lembut(T, 9)\n"),
    # lampu burung menerangi stage dan penonton, bukan burungnya sendiri
    ("L.color, L.shadow_soft_size, L.use_shadow, L.volume_factor = (1, .58, .20), .9, False, .55", "L.color, L.shadow_soft_size, L.use_shadow, L.volume_factor = (1, .50, .14), .9, False, .16"),
    ("        kunci(L, \"energy\", F + geser, E)\n", "        kunci(L, \"energy\", F + geser, E)\n        o.light_linking.receiver_collection = kecuali\n"),
    ("    for n, off, kuat in ((\"cahaya garuda\", (0, 0, -.35), 520.)", "    kecuali = bpy.data.collections.new(\"bukan garuda\")\n    for x in rig.children:\n        kecuali.objects.link(x)\n    for c in kecuali.collection_objects:\n        c.light_linking.link_state = \"EXCLUDE\"\n    for n, off, kuat in ((\"cahaya garuda\", (0, 0, -.35), 520.)"),
])
edit("v5/scripts/panggung.py", [
    ("y = -17.6 + 7.4 * e\n", "y = -17.6 + 5.9 * e\n"),
    ("0, 1.75 + 2.05 * ss(u, .05, .45)))", "0, 1.75 + 1.25 * ss(u, .05, .40) + 1.35 * ss(u, .52, .72)))"),
    ("    *_, papan = GA.pasang(1)\n", "    lampu = [o for o in bpy.data.objects if o.type == \"LIGHT\"]\n    _, burung, _, papan = GA.pasang(1)\n    lain = bpy.data.collections.new(\"selain garuda\")      # warna burung datang dari cahayanya sendiri, bukan dari sorot lampu stage\n    lain.objects.link(burung)\n    for c in lain.collection_objects:\n        c.light_linking.link_state = \"EXCLUDE\"\n    for o in lampu:\n        if not o.light_linking.receiver_collection and o.data.type == \"AREA\":\n            o.light_linking.receiver_collection = lain\n"),
])
edit("v5/scripts/film5.py", [
    ("T_STAGE, T_CTA, T_HIT, T_END = 46.79, 52.79, 58.79, 70.79, 75.29, 79.79, 84.29, 91.79, 108.29, 109.95 ", "T_STAGE, T_CTA, T_HIT, T_END = 46.79, 52.79, 58.79, 70.79, 75.29, 79.79, 84.29, 97.79, 114.29, 115.95 "),
    ("dinding foto 6 detik, arena 12 detik\n", "dinding foto 6 detik, arena 12 detik, stage dengan Garuda 13,5 detik\n"),
    ('scene5("panggung", at(q), 180, 1.04 + .10 * kick(t, 5))\n    card(PLATE, (0, -480, 0), 560, a=.70 * ss(q, 2.8, 3.2), tint=(.006, .003, .02), screen=True, w=W, soft=(0, .5))\n    z = 1 + .35 * (1 - out((q - 3.0) / .45))\n    label("ours", 0, -400, 180 * z, ss(q, 3.0, 3.1), sweep=-.3 + 1.6 * ss(q, 3.6, 5.2))\n',
     'scene5("panggung", at(q), 324, 1.04 + .06 * kick(t, 5))\n    card(PLATE, (0, -500, 0), 480, a=.72 * ss(q, 8.8, 9.2), tint=(.006, .003, .02), screen=True, w=W, soft=(0, .5))\n    z = 1 + .30 * (1 - out((q - 9.0) / .5))           # teks datang bersama Garuda yang berhenti\n    label("ours", 0, -425, 150 * z, ss(q, 9.0, 9.1), sweep=-.3 + 1.6 * ss(q, 9.7, 11.5))\n'),
    ("(T_STAGE + 2.9, T_STAGE + 3.8)", "(T_STAGE + 8.9, T_STAGE + 9.8)"),
    ("T_STAGE, T_STAGE + 3, T_CTA, T_HIT)", "T_STAGE, T_CTA, T_HIT)"),
])
edit("v5/scripts/musik.py", [
    ("12.29, 109.95 ", "12.29, 115.95 "),
    ("ULANG = ((22.79, 16.79), (57.54, 51.54))      # lagu mundur 4 bar di dua tempat yang bunyinya paling mirip, untuk dinding foto dan arena\n",
     "ULANG = ((22.79, 16.79), (57.54, 51.54), (70.79, 64.79))      # lagu mundur 4 bar di tiga tempat yang bunyinya paling mirip, untuk dinding foto, arena, dan Garuda\n"),
    ('(("film_v5c", F)', '(("film_v5d", F)'), ("audio/film_v5c.wav dan", "audio/film_v5d.wav dan"),
])
print("rapi40 ok")
