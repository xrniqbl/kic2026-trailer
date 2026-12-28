"""Film 48 gambar per detik: tiap adegan bisa dirender di setengah frame, kamera dan benda yang digerakkan skrip ikut mendapat blur gerak."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/kertas.py", [("def gpu(s, samples):\n", '''GESER = float(os.environ.get("GESER", "0"))      # .5 = gambar di antara dua frame, untuk film 48 gambar per detik


def ke(s, x):
    """Pindah ke waktu x; boleh pecahan."""
    s.frame_set(math.floor(x), subframe=x - math.floor(x))


def buram(s, frame, f, waktu, benda=(), potong=()):
    """Jalankan frame(f) dengan kunci sesaat di sekitarnya, supaya kamera dan benda yang digerakkan skrip mendapat blur gerak.
    potong = awal tiap potongan kamera; blur tidak pernah melintasi potongan."""
    cam = s.camera
    for o in (cam, cam.data, *benda):
        o.animation_data_clear()
    a = max([c for c in potong if c <= f], default=-1e9)
    b = min([c for c in potong if c > f], default=1e9)
    for d in (-.25, .25, 0):
        if not a <= f + d < b:
            continue
        frame(f + d)
        for o in (cam, *benda):
            o.keyframe_insert("location", frame=waktu + d)
            o.keyframe_insert("rotation_quaternion" if o.rotation_mode == "QUATERNION" else "rotation_euler", frame=waktu + d)
        cam.data.keyframe_insert("lens", frame=waktu + d)
        cam.data.dof.keyframe_insert("focus_distance", frame=waktu + d)


def gpu(s, samples):
''')])

edit("v5/scripts/intro.py", [("            s.frame_set(q + 10)\n", "            K.ke(s, q + 10 + K.GESER)\n")])
s = open("v5/scripts/kenangan.py", encoding="utf8").read()
i = s.rindex("            s.frame_set(F0 + q)\n")
s = s[:i] + s[i:].replace("            s.frame_set(F0 + q)\n", "            K.ke(s, F0 + q + K.GESER)\n")
open("v5/scripts/kenangan.py", "w", encoding="utf8", newline="\n").write(s)
s = open("v5/scripts/tangkap.py", encoding="utf8").read()
i = s.rindex("            s.frame_set(F0 + q)\n")
s = s[:i] + s[i:].replace("            s.frame_set(F0 + q)\n", "            K.ke(s, F0 + q + K.GESER)\n")
open("v5/scripts/tangkap.py", "w", encoding="utf8", newline="\n").write(s)

edit("v5/scripts/kotak.py", [
    ("def main():\n", '''class Alur:
    """Deret per frame yang bisa dibaca di antara dua frame."""

    def __init__(self, a):
        self.a = a

    def __getitem__(self, g):
        g = min(max(g, 0), len(self.a) - 1)
        i = int(g)
        w = g - i
        p, q = self.a[i], self.a[min(i + 1, len(self.a) - 1)]
        return tuple(x * (1 - w) + y * w for x, y in zip(p, q))


def main():
'''),
    ("    I3.follow(rig)\n", "    I3.follow(rig)\n    for n in list(I3.SMOOTH):\n        I3.SMOOTH[n] = Alur(I3.SMOOTH[n])\n"),
    ("    bpy.data.objects[\"c_glow\"].data.materials[0].node_tree.animation_data_clear()", "    glow = Alur(glow)\n    bpy.data.objects[\"c_glow\"].data.materials[0].node_tree.animation_data_clear()"),
    ("    def frame(g):\n        s.frame_set(I3.PRE + 1 + g)\n", "    def frame(g):\n        K.ke(s, I3.PRE + 1 + g)\n"),
    ("            frame(g)\n            bpy.ops.render", "            K.buram(s, frame, g + K.GESER, I3.PRE + 1 + g + K.GESER, (cup,), I3.CUTS)\n            bpy.ops.render"),
])
for f, benda in (("lorong", ""), ("akhir", "card, ")):
    edit(f"v5/scripts/{f}.py", [("        s.frame_set(f + 1)\n        frame(f)\n",
         f'        x = f + kertas.GESER\n        kertas.ke(s, x + 1)\n        kertas.buram(s, frame, x, x + 1, ({benda}*(o for o in bpy.data.objects if o.name.startswith("trophy3d")),))\n')])
edit("v5/scripts/panggung.py", [("        s.frame_set(f % LONG + 1)\n        frame(f)\n",
     '        x = f + K.GESER\n        K.ke(s, x % LONG + 1)\n        K.buram(s, frame, x, x % LONG + 1, tuple(o for o in bpy.data.objects if o.name.startswith("trophy3d")))\n')])
edit("v5/scripts/arena.py", [("        s.frame_set(f + 1)\n        frame(f)\n",
     '        x = f + kertas.GESER\n        kertas.ke(s, x + 1)\n        kertas.buram(s, frame, x, x + 1, tuple(o for o in bpy.data.objects if o.name.startswith("pengunjung")))\n')])

# penggabung: 48 gambar per detik, bisa berjalan di GPU Colab, tanpa gambar versi 4
s = open("v5/scripts/film5.py", encoding="utf8").read()


def g(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:90])
    s = s.replace(a, b)


g("W, H, FPS = 1920, 1080, 24\n", "W, H, FPS = 1920, 1080, 48          # adegan 3D punya gambar utuh dan gambar setengah frame\n")
g("ctx = moderngl.create_standalone_context()\n", 'ctx = moderngl.create_standalone_context(**({"backend": "egl"} if os.environ.get("EGL") else {}))\nprint("GPU PENGGABUNG", ctx.info["GL_RENDERER"], flush=True)\n')
g("    return int((t - t0) * FPS + 1e-3)\n", '    """Nomor frame adegan (24 per detik) dalam kelipatan setengah."""\n    return int((t - t0) * 48 + 1e-3) / 2\n')
g("    i = min(n - 1, max(0, i))\n    f = next((x for x in (f\"{V5}/{name}/{i:04d}.jpg\", f\"v5/hasil/{name}/{i:04d}.jpg\") if os.path.exists(x)), None)\n    if not f:\n",
  "    i = min(n - .5, max(0, i))\n    f = f\"{V5}/{name}{'' if i == int(i) else '_h'}/{int(i):04d}.jpg\"\n    if not os.path.exists(f):\n")
g('        x, y = TRACK["kotak"][min(366, max(0, at(t)))]\n', '        x, y = jejak("kotak", min(366, max(0, at(t))))\n')
g('        x, y = TRACK["tangkap"][min(185, max(0, 30 + at(t, T_WALL)))]\n', '        x, y = jejak("tangkap", min(185, max(0, 30 + at(t, T_WALL))))\n')
g("def center(t):\n", '''def jejak(n, i):
    a, b, w = TRACK[n][int(i)], TRACK[n].get(int(i) + 1, TRACK[n][int(i)]), i % 1
    return a[0] * (1 - w) + b[0] * w, a[1] * (1 - w) + b[1] * w


def center(t):
''')
g('    scene3d("prize", q, 108, 1., .80)\n', '    scene5("hadiah", at(q), 108, .92)\n')
i, j = s.index("    bokeh(t, 1, .55 + .25 * k)\n"), s.index("    embers(t, 340, (1.7, .85, .25)")
s = s[:i] + '    scene5("piala", at(q), 108, .95 + .06 * k)\n    card(PLATE, (-460, 0, 0), H * 1.1, a=.45, tint=(.004, .006, .03), screen=True, w=1200, soft=(.4, 0))\n' + s[j:]
i, j = s.index("def bokeh("), s.index("def headline(")
s = s[:i] + s[j:]
i, j = s.index("def scene3d("), s.index("FIREFLY = ")
s = s[:i] + s[j:]
g('V3 = "renders/v3"\nSTAGE = load(f"{V3}/stage/0000.jpg")\n', "")
open("v5/scripts/film5.py", "w", encoding="utf8", newline="\n").write(s)
print("rapi20 ok")
