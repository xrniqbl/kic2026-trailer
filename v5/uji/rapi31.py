"""Arena 12 detik: kamera setenang orang berjalan, tanpa hentakan ketukan; adegan sesudahnya mundur 4 bar (6 detik)."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/pisah.py", [("pegang=None, putaran=7, step=2):", "pegang=None, putaran=11, step=2):")])
edit("v5/scripts/jalan.py", [("REPEAT = 8 ", "REPEAT = 14 ")])
edit("v5/scripts/arena.py", [
    ("N, BEAT = 144, 9\n", "N, BEAT = 288, 9\n"),
    ("while len(want) < 74 and tries < 9000:", "while len(want) < 125 and tries < 14000:"),
    ("rnd.uniform(-46, -17.5))", "rnd.uniform(-60, -16.5))"),
    ('''    lanes = {}
    for x, y in want:
        c = rnd.choice([k for k in C if k is not last])
        last = c
''', '''    tempat = lambda x, y, s, f: (x * (1 - .30 * ss(y + s * f, -26, -17)), y + s * f)

    def bebas(x, y, s):
        """Tidak menabrak pengunjung lain atau kamera, dan tidak sampai ke dinding belakang lobi, sepanjang adegan."""
        if y + s * N > FRONT + 10:
            return False
        for f in range(0, N + 1, 6):
            a, b = tempat(x, y, s, f)
            kx, ky = kamera(f)[:2]
            if (a - kx) ** 2 + (b - ky) ** 2 < .62 ** 2 or any((a - p) ** 2 + ((b - q) * .85) ** 2 < .50 ** 2 for p, q in (tempat(*w, f) for w in jalur)):
                return False
        return True
    jalur = []
    for x, y in want:
        pilih = [k for k in C if k is not last]
        rnd.shuffle(pilih)
        c = next((k for k in pilih if bebas(x, y, k["laju"])), None)
        if c is None:
            continue
        last = c
        jalur.append((x, y, c["laju"]))
'''),
    ("        k = rnd.uniform(.95, 1.05)\n        o.scale, o.rotation_euler.z = (k,) * 3, math.pi + rnd.uniform(-.05, .05)\n        P.append((o, x, y, c[\"laju\"] * k))\n",
     "        k = rnd.uniform(.97, 1.03)\n        o.scale, o.rotation_euler.z = (k,) * 3, math.pi + rnd.uniform(-.05, .05)\n        P.append((o, x, y, c[\"laju\"]))\n"),
    ("def visitors():\n", '''def kamera(f):
    """Letak kamera: mulai jauh supaya gedung terlihat utuh, lalu maju setenang orang berjalan dan berhenti di depan gerbang."""
    u = f / (N - 1)
    e = .30 * u + .70 * ss(u)
    return .30 * math.sin(u * 2.2) * (1 - e), -44. + 23.5 * e, 1.95 - .25 * ss(u, .2, .95)


def visitors():
'''),
])
s = open("v5/scripts/arena.py", encoding="utf8").read()
i, j = s.index("        u = f / (N - 1)\n        e = u * u * (1.6"), s.index("        cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = max(3")
s = s[:i] + '''        for o, dasar, ph in fasad:                    # lampu gedung bernapas pelan, tidak berkedip mengikuti ketukan
            o.data.energy = dasar * (1 + .10 * math.sin(f * .035 + ph))
        u = f / (N - 1)
        cam.location = kamera(f)
        hi = V((0, FRONT, 6.4)).lerp(V((0, FRONT + 8, 2.0)), ss(u, .22, .92))
        cam.rotation_euler = (hi - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 24 + 2 * ss(u, .3, 1)
''' + s[j:]
a = "    def frame(f):\n        old(f)\n"
assert s.count(a) == 1
s = s.replace(a, '''    fasad = []
    old(0)
    lampu = [o for o in bpy.data.objects if o.type == "LIGHT"]
    e0 = {o: o.data.energy for o in lampu}
    old(3)
    for i, o in enumerate(lampu):                     # yang berubah antara dua saat ini adalah lampu ketukan
        if abs(o.data.energy - e0[o]) > 1e-3:
            fasad.append((o, 8800., i * .9))
    print("LAMPU GEDUNG", len(fasad), flush=True)

    def frame(f):
        old(f)
''')
open("v5/scripts/arena.py", "w", encoding="utf8", newline="\n").write(s)

edit("v5/scripts/film5.py", [
    ("= 46.79, 52.79, 58.79, 63.29, 67.79, 72.29, 79.79, 96.29, 97.95\n", "= 46.79, 52.79, 64.79, 69.29, 73.79, 78.29, 85.79, 102.29, 103.95      # arena 12 detik\n"),
    ('''    k = kick(t, 5)
    scene5("arena", at(q), 144, 1.10 + .12 * k, 1 + .012 * k)
''', '''    scene5("arena", at(q), 288, 1.12)                # tenang: tanpa zoom dan kilat mengikuti ketukan
'''),
    ("    x = -860 + 14 * q\n", "    x = -860 + 7 * q\n"),
    ('a=ss(q, .55, .7), reveal=out((q - .5) / .7), sweep=-.3 + 1.6 * ss(q, 1.5, 3.2))', 'a=ss(q, 1.35, 1.6), reveal=out((q - 1.3) / 1.0), sweep=-.3 + 1.6 * ss(q, 2.6, 4.8))'),
    ("a=ss(q, 1.2, 1.6))\n", "a=ss(q, 2.2, 2.8))\n"),
    ("    fade = ss(t, 0, .5)", "    if T_VEN <= t < T_DYA:                            # arena tidak bergetar\n        hit = 0.\n    fade = ss(t, 0, .5)"),
    ("        radial = .35 * (1 - ss(t, T_VEN, T_VEN + .8))\n", "        radial = .16 * (1 - ss(t, T_VEN, T_VEN + .8))\n"),
])
print("rapi31 ok")
