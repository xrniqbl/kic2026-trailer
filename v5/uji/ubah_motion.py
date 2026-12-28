"""Motion: pusaran sedot, partikel, kain ikut tertarik, dan foto kenangan yang bergerak mengikuti ketukan."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


def cut(p, a, b, new):
    s = open(p, encoding="utf8").read()
    assert s.count(a) == 1, (p, s.count(a), a[:80])
    i = s.index(a)
    j = s.index(b, i)
    open(p, "w", encoding="utf8", newline="\n").write(s[:i] + new + s[j:])


# ---- mantel dan rambut tertarik ke kotak ----
edit("v5/scripts/kain.py", [
    ("def ayun(rig, sk, P, wind=(-.55, .75, .10), start=1):", "def ayun(rig, sk, P, wind=(-.55, .75, .10), start=1, tarik=None):"),
    ("+ V((0, 0, .5 * g * math.sin(f * .23 + j)))).normalized()", "+ V((0, 0, .5 * g * math.sin(f * .23 + j))) + (tarik(f, j) if tarik else V())).normalized()"),
])
edit("v5/scripts/gerak.py", [
    ("        kain.ayun(rig, sk, P)\n        print(", '''        import intro3d as I

        def tarik(f, j):
            """Setelah kotak terbuka, kain tersedot ke arah kotak dan bergetar."""
            g = f - I.PRE
            k = MO.ss(g, I.OPEN + 4, I.OPEN + 50)
            return V((-.62, -.72, .22)) * k * (.75 + .30 * j) * (1 + .22 * math.sin(f * .9 + j * 1.4))
        kain.ayun(rig, sk, P, tarik=tarik)
        print('''),
])

# ---- kotak: kamera tertarik, pusarannya dibuat di film5.py ----
cut("v5/scripts/kotak.py", "        e = q ** 2.3 ", "        core.default_value *= dim\n        lamp.data.energy *= dim\n", '''        e = .62 * q ** 2.3                             # pelan, lalu makin kencang
        p = p.lerp(goal.location + V((0, 0, .44)), e) + V((0, 0, .45 * math.sin(e * math.pi)))
        t = V(t).lerp(goal.location + V((0, 0, .12)), .85 * I3.ss(q, 0, .7))
        r = (t - p).to_track_quat("-Z", "Y")
        dim = 1 + 1.6 * I3.ss(q, .1, .8)
''')
edit("v5/scripts/kotak.py", [
    ("    goal.location = box + V((0, 0, .235))\n", "    goal.location, goal.hide_render = box + V((0, 0, .235)), True      # hanya titik tujuan kamera\n"),
    ("    k = time.time()\n    for g in range(q0, q1, step):\n", '''    if os.environ.get("LACAK"):                      # letak kotak di layar untuk pusaran di film5.py
        import json
        from bpy_extras.object_utils import world_to_camera_view
        T = {}
        for g in range(N):
            frame(g)
            bpy.context.view_layer.update()
            c = world_to_camera_view(s, cam, box + V((0, 0, .42)))
            T[g] = (c.x, 1 - c.y)
        json.dump(T, open(dst + "/../lacak_kotak.json", "w"))
        return print("LACAK", T[0], T[I3.OPEN], T[N - 1])
    k = time.time()
    for g in range(q0, q1, step):
'''),
])

# ---- kenangan: foto masuk tiap bar, melesat melewati kamera, arus foto terdorong tiap ketukan ----
Q = "v5/scripts/kenangan.py"
cut(Q, "SIDE = (", "def ss(x", '''

def out(x):
    x = min(1., max(0., x))
    return 1 - (1 - x) ** 4


''')
cut(Q, "def look(ch, q):", "def camera(ch, q, h):", '''def flow(q):
    """Arus foto (meter): mengalir terus, ditambah dorongan di setiap ketukan."""
    b = q / 9
    n = math.floor(b)
    return q * .095 + .62 * (n + out(b - n))


def cam_matrix(ch, q, h):
    p, t, roll = camera(ch, q, h)
    return Matrix.LocRotScale(p, (t - p).to_track_quat("-Z", "Y") @ Matrix.Rotation(roll, 3, "Z").to_quaternion(), None)


def hero_photo(ch, i, q, h):
    """Letak foto utama ke-i di dunia, putarannya, dan ukurannya; satu foto per bar lagu."""
    k = q / BAR - i
    if not -.75 < k < 2.:
        return None
    sx = -1 if (i + ch) % 2 == 0 else 1
    inn, go = out((k + .45) / .62), ss(k, .84, 1.40) ** 1.5
    if ch == 0:                                    # datang dari jauh, lalu melesat melewati kamera
        dep = 3.45 + 13 * (1 - inn) - 2.75 * go
        x, y = sx * (1.42 + .4 * (1 - inn) + 1.1 * go), .02 + .5 * (1 - inn) + .15 * go
        size = min(1, inn * 1.8) * (1 - ss(k, 1.34, 1.42))
    else:                                          # menyapu dari samping, lalu terbang menjauh ke langit
        dep = 3.45 - 1.2 * (1 - inn) + 9.5 * go
        x, y = sx * (1.42 + 2.6 * (1 - inn) + 2.6 * go), .02 + .1 * (1 - inn) + 1.9 * go
        size = min(1, inn * 1.8) * (1 - .9 * ss(k, 1.4, 1.9))
    m = cam_matrix(ch, q, h)
    c = m @ V((x, y + .02 * math.sin(q * .08), -dep + .06 * max(0, k)))
    d = m.translation - c
    r = Matrix.Rotation(math.atan2(d.y, d.x) + math.pi / 2 + sx * (.16 + 1.5 * (1 - inn) - .5 * go), 3, "Z") @ Matrix.Rotation(sx * .018, 3, "Y") @ Matrix.Rotation(.03 * math.sin(q * .07), 3, "X")
    return c, r, max(.001, size), k


def look(ch, q):
    """Arah pandang hero (derajat): melirik foto yang baru datang; dihaluskan supaya kepala tidak meloncat."""
    a = b = t = 0.
    for d in range(-12, 13, 2):
        g = math.exp(-.5 * (d / 6) ** 2)
        yaw = 0.
        f = q + d - 5                              # manusia menoleh sedikit setelah fotonya datang
        i = int(math.floor(f / BAR + .1))
        P = hero_photo(ch, i, f, V()) if 0 <= i < 7 else None
        if P:
            c, _, _, k = P
            w = ss(k, -.05, .15) * (1 - ss(k, .72, .95)) * (1., .7, .95, .55, 1., .75, .9)[i]
            yaw = w * max(-46, min(46, math.degrees(math.atan2(c.x, -c.y))))
        a, b, t = a + g * yaw, b + g * abs(yaw), t + g
    return a / t, 4 - .06 * b / t


''')
cut(Q, "    feat = [photo(files[n]", "    cam = K.link(", '''    feat = [photo(files[n], .92, f"foto{i}") for i, n in enumerate(FEAT[ch])]
    names = [n for n in files if n.startswith(POOL[ch]) and n not in FEAT[ch]]
    fly = []
    for i in range(44):
        sx = 1 if i % 2 else -1
        fly.append((photo(files[names[i * 7 % len(names)]], rnd.uniform(.34, .72), f"arus{i}"), sx * rnd.uniform(2.0 if ch < 2 else 2.4, 4.7), -38 + i / 44 * 72 + rnd.uniform(-.6, .6),
                    rnd.uniform(.7, 4.2), rnd.uniform(-.5, .5), rnd.uniform(-.25, .25), rnd.random() * 6))
''')
cut(Q, "        for i, o in enumerate(feat):               #", "    k = time.time()", '''        for i, o in enumerate(feat):
            P = hero_photo(ch, i, q, h)
            c, r, size, _ = P or (V((0, 0, -9)), Matrix.Identity(3), .001, 0)
            TK.key(o, f, c, r)
            o.scale = (size,) * 3
            o.keyframe_insert("scale", frame=f)
        m = cam_matrix(ch, q, h).inverted()
        for o, x, y, zz, yaw, tilt, ph in fly:
            c = V((h.x + x, h.y + y + flow(q), zz + .10 * math.sin(q * .05 + ph)))
            d, local = p - c, m @ c
            near = -local.z
            size = ss(near, .9, 1.7) if near > 0 else 0
            if 0 < near < (h - p).length + .4 and abs(local.x) < .32 * near + .3:
                size = 0                           # jangan menutupi hero
            turn = math.atan2(d.y, d.x) + math.pi / 2 + yaw + .20 * math.sin(q * .035 + ph)
            TK.key(o, f, c, Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(tilt, 3, "Y") @ Matrix.Rotation(.12 * math.sin(q * .04 + ph), 3, "X"))
            o.scale = (max(.001, size),) * 3
            o.keyframe_insert("scale", frame=f)
''')
edit(Q, [("        a, d, z = math.radians(-12 + 24 * e), 3.9 + .2 * math.sin(math.pi * u), .15 - .25 * e\n",
          "        a, d, z = math.radians(-26 + 50 * e), 3.9 + .2 * math.sin(math.pi * u), .15 - .28 * e\n")])

# ---- tangkap: letak foto di layar untuk pusaran kedua ----
edit("v5/scripts/tangkap.py", [
    ("    if os.environ.get(\"DEKAT\"):                      # uji tangan dari dekat\n        cam.animation_data_clear()", '''    if os.environ.get("LACAK"):                      # letak foto di layar untuk pusaran di film5.py
        import json
        from bpy_extras.object_utils import world_to_camera_view
        T = {}
        for q in range(N):
            s.frame_set(F0 + q)
            c = world_to_camera_view(s, cam, main_sheet.matrix_world.translation)
            T[q] = (c.x, 1 - c.y)
        json.dump(T, open(dst + "/../lacak_tangkap.json", "w"))
        return print("LACAK", T[0], T[N - 1])
    if os.environ.get("DEKAT"):                      # uji tangan dari dekat
        cam.animation_data_clear()'''),
])

# ---- film5: pusaran, partikel, dan dorongan di ketukan ----
F = "v5/scripts/film5.py"
cut(F, "TRACK = {}\n", "GOLD = (", '''V5 = os.environ.get("HASIL", "v5/hasil")      # folder gambar adegan; pratinjau memakai folder lain
TRACK = {n: {int(k): v for k, v in json.load(open(f"v5/hasil/lacak_{n}.json")).items()} for n in ("kotak", "tangkap")}
''')
cut(F, "DRAFT = dict(", "def at(t, t0=0.):", '''

def scene5(name, i, n, g=1., zoom=1.):
    """Satu gambar adegan versi 5; adegan yang tidak dirender ulang diambil dari v5/hasil."""
    i = min(n - 1, max(0, i))
    f = next((x for x in (f"{V5}/{name}/{i:04d}.jpg", f"v5/hasil/{name}/{i:04d}.jpg") if os.path.exists(x)), None)
    if not f:
        raise SystemExit(f"GAMBAR BELUM ADA {name} {i}")
    card(frame((name, i), f), (0, 0, 0), H * zoom, tint=(g, g, g), screen=True)


def swirl(t, t0, t1, n, a, b, wide=1500):
    """Partikel berputar masuk ke pusat sedot, makin cepat menjelang akhir."""
    k = min(1, max(0, (t - t0) / (t1 - t0)))
    cx, cy = center(t)
    e = E[:n]
    life = (e[:, 0] + (t - t0) * (.35 + .8 * e[:, 1]) * (.6 + k)) % 1
    r = (1 - life) ** 1.5 * wide + 6
    an = e[:, 2] * 6.283 + life ** 2 * 5.5
    x, y = (cx - .5) * W + r * np.cos(an), (.5 - cy) * H + r * np.sin(an) * .72
    col = np.array([a]) * e[:, 3:4] + np.array([b]) * (1 - e[:, 3:4])
    al = np.sin(np.pi * np.clip(life, 0, 1)) * min(1, k * 5)
    points(np.stack([x, y, x * 0], 1), np.hstack([col, al[:, None]]), 5 + 20 * e[:, 4] ** 3 + 8 * life, True)


def center(t):
    """Pusat sedot di layar: kotak di babak pertama, foto di tangan pada babak kedua."""
    if t < T_TUN:
        x, y = TRACK["kotak"][min(366, max(0, at(t)))]
    else:
        x, y = TRACK["tangkap"][min(167, max(0, 24 + at(t, T_WALL)))]
    return min(.85, max(.15, x)), min(.85, max(.15, y))


''')
edit(F, [
    ('def s_box(t):\n    scene5("kotak", at(t), 367)\n', '''def s_box(t):
    scene5("kotak", at(t), 367)
    embers(t, 70, FIREFLY)
    cx, cy = center(t)
    k = kick(t, 5) * ss(t, T_BOX + 2.5, T_OPEN)
    card(PLATE, ((cx - .5) * W, (.5 - cy) * H, 0), 560, a=.10 * k + .30 * ss(t, T_OPEN, T_OPEN + .4), tint=(.75, .50, .95) if t > T_OPEN else (1., .62, .22),
         add=1., w=820, screen=True, soft=(.5, .5))
    if t > T_OPEN:
        swirl(t, T_OPEN, T_TUN, 800, (1.7, .75, .22), (.65, .42, 1.9))
'''),
    ('at(q), 252, 1.06 + .06 * kick(t, 5))\n', 'at(q), 252, 1.06 + .08 * kick(t, 5), 1.012 + .014 * kick(t, 7))\n    embers(t, 130, (1.5, .8, .35), speed=1.3, wind=.3, zr=(-9, -2))\n'),
    ('    scene5("tangkap", 24 + at(q), 168)\n', '    scene5("tangkap", 24 + at(q), 168)\n    embers(t, 90, (1.5, .8, .35), speed=1.1, wind=.4)\n    if t > T_VEN - 1.7:\n        swirl(t, T_VEN - 1.7, T_VEN, 800, (1.8, .95, .30), (.45, .70, 1.9), 1300)\n'),
    ("    suck, ctr = 0., (.5, .5)      # kamera 3D sendiri yang tersedot\n", '''    suck, ctr = 0., (.5, .47)
    if T_OPEN < t < T_TUN:
        suck, ctr = 1.55 * ss(t, T_OPEN + .35, T_TUN) ** 1.7, center(t)
    elif T_VEN - 1.35 < t < T_VEN:
        suck, ctr = 1.45 * ss(t, T_VEN - 1.35, T_VEN) ** 1.7, center(t)
'''),
    ("        radial = .004 * kick(t, 9) + .45 * (1 - ss(t, T_TUN, T_TUN + .9))\n", '''        radial = .006 * kick(t, 9) + .45 * (1 - ss(t, T_TUN, T_TUN + .9))
        for c in (1, 2):                          # ganti bab: melesat maju
            a = T_TUN + CH * c
            radial += .30 * (ss(t, a - .22, a) if t < a else 1 - ss(t, a, a + .45)) if a - .22 < t < a + .45 else 0
    elif T_VEN <= t < T_VEN + .8:
        radial = .35 * (1 - ss(t, T_VEN, T_VEN + .8))
'''),
])
print("motion ok")
