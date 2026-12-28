"""Ubah film.py versi 2 (tools/film_v2.py) menjadi versi 3: semua adegan video diganti render 3D sendiri."""
s = open("tools/film_v2.py", encoding="utf8").read()


def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:90])
    s = s.replace(a, b)


def block(a, b, new):
    global s
    i = s.index(a)
    j = s.index(b, i)
    s = s[:i] + new + s[j:]


# --- bahan: tidak ada lagi frame dari klip lagu atau sinematik
block('_c = cv2.VideoCapture("sources/song/mv.mkv")', "GOLD = ", '''V3 = "renders/v3"
STAGE = load(f"{V3}/stage/0000.jpg")
TRACK = {}
for _f in glob.glob(f"{V3}/intro/track_*.json"):
    TRACK.update({int(k): v for k, v in json.load(open(_f)).items()})
''')
block("# bagian gambar yang dipakai", "def cup(", '''def scene3d(name, q, n, zoom=1., g=1., x=0., y=0.):
    """Satu frame render 3D per frame film."""
    i = min(n - 1, max(0, int(q * FPS + 1e-3)))
    card(frame((name, i), f"{V3}/{name}/{i:04d}.jpg"), (x, y, 0), H * zoom, tint=(g, g, g), screen=True)


VIEWS = ("front", "side", "other")   # sudut kamera hero untuk tiap bab kenangan


def walker(t, side):
    """Hero 3D berjalan di lorong; langkahnya terus menyambung antar bab."""
    c = min(2, int((t - T_TUN + 1e-6) / CH))
    q = t - T_TUN - c * CH
    i = min(251, max(0, int(q * FPS + 1e-3)))
    a = (ss(q, 0, .35) if c else 1) * (1 - ss(q, CH - .25, CH) if c < 2 else 1)
    warm = 1 + .30 * kick(t)
    card(frame(("walker", c, i), f"{V3}/walker/{VIEWS[c]}/{i:04d}.png"), (0, -.12, -4.6), 3.75, a=a, tint=(1.12 * warm, 1.06 * warm, 1.04 * warm))


''')
block("def shot(name", "FIREFLY = ", "")
block("def s_walk_a(t):", "def step(t):", '''def s_walk_a(t):
    scene3d("intro", t, 367, 1.0)
    embers(t, 80, FIREFLY, wind=.6)


def s_walk_b(t):
    q = t - T_WALK
    scene3d("intro", t, 367, 1.0)
    embers(t, 80, FIREFLY, wind=.6)
    a = ss(q, .3, .7) * (1 - ss(q, 2.6, 2.95))
    label("unfinished", 0, -360, 78, a, reveal=out((q - .25) / 1.0), sweep=-.3 + 1.6 * ss(q, .8, 2.3))


def s_face(t):
    scene3d("intro", t, 367, 1.0)
    embers(t, 60, FIREFLY, wind=.8)


''')
block("def box_zoom(t):", "    if t > T_OPEN:\n        k = ", '''def s_box(t):
    scene3d("intro", t, 367, 1.0)
    cx, cy = center(t)
    k = kick(t, 5) * ss(t, T_BOX + 2.5, T_OPEN)
    card(PLATE, ((cx - .5) * W, (.5 - cy) * H, 0), 560, a=.10 * k + .30 * ss(t, T_OPEN, T_OPEN + .4), tint=(.75, .50, .95) if t > T_OPEN else (1., .62, .22),
         add=1., w=820, screen=True, soft=(.5, .5))
    embers(t, 100, FIREFLY)
''')
block("def center(t):", "KIS = ", '''def center(t):
    """Letak kotak di layar, dari kamera 3D."""
    f = min(366, max(0, int(t * FPS + 1e-3)))
    return TRACK.get(f) or TRACK[min(TRACK, key=lambda k: abs(k - f))]


''')

# --- lorong foto dengan hero 3D di tengah
r('''    name, q = tunnel_shot(t)
    if name:
        cine(name, q, 1.02 + .02 * q)
    else:
        full(TUN, t=t, k=k, travel=tr * .16)
''', '''    full(TUN, t=t, k=k, travel=tr * .16)
    side, drawn = step(t)[1], False
''')
r('''        if name:  # tengah layar milik hero: foto lewat di sisi
            pos = (pos[0] + math.copysign(.55 + .20 * -z, pos[0]), pos[1], pos[2])
''', '''        if z > -4.6 and not drawn:
            walker(t, side)
            drawn = True
        pos = (pos[0] + math.copysign(.35 + .05 * -z, pos[0]), pos[1], pos[2])
''')
r("    embers(t * 1.0, 320, (1.5, .8, .35), speed=2.4, wind=0)\n", "    if not drawn:\n        walker(t, side)\n    embers(t * 1.0, 320, (1.5, .8, .35), speed=2.4, wind=0)\n")

# --- gedung 3D
block("_ven = {}", "def stage_bg(", '''def s_venue(t):
    q = t - T_VEN
    k = kick(t, 5)
    scene3d("hall", q, 144, 1.01, 1.25 + .20 * k)
    card(PLATE, (0, -520, 0), 620, a=.80, tint=(.004, .003, .016), screen=True, w=W, soft=(0, .5))
    embers(t, 140, (.55, .75, 1.8), speed=1.5, zr=(-9, -3))
    x = -860 + 14 * q
    left("venue", x, -330, 130, a=ss(q, .55, .7), reveal=out((q - .5) / .7), sweep=-.3 + 1.6 * ss(q, 1.5, 3.2))
    left("venue2", x + 4, -440, 42, a=ss(q, 1.2, 1.6))


''')
r("R2 = np.random.default_rng(5).random((40, 4))\n", "R2 = np.random.default_rng(5).random((40, 4))\n\n\n")

# --- 16 tim, hadiah, piala, panggung
block("def bokeh(", "def headline(", '''def bokeh(t, side, g):
    """Panggung 3D yang sama, dikaburkan sebagai latar."""
    card(STAGE, (0, 0, 0), H * 1.25, tint=(g, g, g), screen=True, lod=3.0, crop=(.54, .12, .44, .44), w=W * 1.25)
    full(BEAM, t=t, k=.12 + .30 * kick(t, 5), horizon=.62)
    card(PLATE, (0, -560, 0), 620, a=.85, tint=(.006, .004, .03), screen=True, w=W, soft=(0, .5))


''')
block("def s_heroes(t):", "def s_cup(t):", '''def s_desk(t):
    q = t - T_DYA
    scene3d("desk", q, 108, 1.01, 1.15)
    card(PLATE, (0, -470, 0), 760, a=.85, tint=(.004, .006, .03), screen=True, w=W, soft=(0, .5))
    embers(t, 200, (.6, .8, 1.8), speed=1.6, zr=(-9, -2.5))
    headline("teams", q, 0, -300, 210)


def s_prize(t):
    q = t - T_YAR
    scene3d("prize", q, 108, 1.01, 1.15)
    card(PLATE, (430, 0, 0), H * 1.1, a=.55, tint=(.004, .006, .03), screen=True, w=1200, soft=(.4, 0))
    embers(t, 200, (1.6, .85, .3), speed=1.6, zr=(-9, -2.5))
    headline("prize", q, 400, 0, 150)


''')
block("def s_stage(t):", "def s_cta(t):", '''def s_stage(t):
    q = t - T_STAGE
    scene3d("stage", q, 180, 1.01, 1.12 + .14 * kick(t, 5))
    embers(t, 260, (1.6, .8, .3), speed=2.0, zr=(-9, -2.5))
    card(PLATE, (0, -480, 0), 560, a=.70 * ss(q, 2.8, 3.2), tint=(.006, .003, .02), screen=True, w=W, soft=(0, .5))
    z = 1 + .35 * (1 - out((q - 3.0) / .45))
    label("ours", 0, -400, 180 * z, ss(q, 3.0, 3.1), sweep=-.3 + 1.6 * ss(q, 3.6, 5.2))


''')
r("crop=(.60, .14, .38, .56), w=W * 1.15)", "crop=(.54, .12, .44, .44), w=W * 1.15)")
block("def stage_bg(", "def bokeh(", "")
r("(T_DYA, s_heroes), (T_YAR, s_smile)", "(T_DYA, s_desk), (T_YAR, s_prize)")
for bad in ("sources/song/mv", "renders/cine", "renders/intro/", "renders/venue", "renders/altar", "STAGE = upload"):
    assert bad not in s, bad
open("tools/film.py", "w", encoding="utf8").write(s)
print("film.py versi 3 ditulis; tidak ada rekaman pihak lain")
