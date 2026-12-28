"""Film 60 gambar per detik: gambar ke-j berada di frame 24fps ke j x 0,4. Dipakai bila FILM60 diisi; tanpa itu perilaku lama tetap."""
import re

U = "v5/scripts/"


def baca(f):
    return open(U + f, encoding="utf8").read()


def tulis(f, s):
    open(U + f, "w", encoding="utf8", newline="\n").write(s)


def ganti(s, a, b, f=""):
    assert s.count(a) == 1, (f, s.count(a), a[:90])
    return s.replace(a, b)


s = baca("kertas.py")
s = ganti(s, "def buram(s, frame, f, waktu,", '''def urut(s, dst, q0, q1, step):
    """Gambar yang harus dirender: (berkas, waktu dalam frame 24fps). Yang sudah ada atau sudah terunduh dilewati."""
    if not os.environ.get("FILM60"):
        J = [(f"{dst}/{f:04d}.jpg", f + GESER) for f in range(q0, q1, step)]
    else:
        s.render.motion_blur_shutter = .22           # setengah lama tampil satu gambar di 60 gambar per detik
        a, b = (math.ceil(q * 2.5 - 1e-6) for q in (q0, q1))
        J = [(f"{dst}/{j:05d}.jpg", round(j * .4, 4)) for j in sorted(range(a, b, step), key=lambda j: (j % 5 != 0, j))]      # kerangka dulu, lalu sisanya
    sudah = set()
    if os.environ.get("SUDAH") and os.path.exists(os.environ["SUDAH"]):
        sudah = set(open(os.environ["SUDAH"]).read().split())
    n = os.path.basename(os.path.normpath(dst))
    for p, x in J:
        if f"{n}/{os.path.basename(p)}" not in sudah and not os.path.exists(p):
            s.render.filepath = p
            yield x


def buram(s, frame, f, waktu,''')
tulis("kertas.py", s)

for f, k in (("intro.py", "10"), ("kenangan.py", "F0"), ("tangkap.py", "F0")):
    s = baca(f)
    i = s.rindex("    for q in range(q0, q1, step):\n")
    t = s[i:]
    t = ganti(t, "    for q in range(q0, q1, step):\n        s.render.filepath = f\"{dst}/{q:04d}.jpg\"\n        if not os.path.exists(s.render.filepath):\n",
              "    for q in K.urut(s, dst, q0, q1, step):\n        if True:\n", f)
    t = re.sub(r"K\.ke\(s, (.+?) \+ K\.GESER\)", r"K.ke(s, \1)", t)
    t = t.replace('H[q]["jepit"]', 'H[int(q)]["jepit"]')
    t = t.replace("        if True:\n            ", "        ").replace("\n            ", "\n        ")
    tulis(f, s[:i] + t)

s = baca("kotak.py")
s = ganti(s, '''    for g in range(q0, q1, step):
        s.render.filepath = f"{dst}/{g:04d}.jpg"
        if not os.path.exists(s.render.filepath):
            K.buram(s, frame, g + K.GESER, I3.PRE + 1 + g + K.GESER, (cup,), I3.CUTS)
            bpy.ops.render''', '''    for g in K.urut(s, dst, q0, q1, step):
        K.buram(s, frame, g, I3.PRE + 1 + g, (cup,), I3.CUTS)
        bpy.ops.render''')
tulis("kotak.py", s)

for f, m in (("lorong.py", "kertas"), ("akhir.py", "kertas"), ("arena.py", "kertas"), ("piala.py", "kertas"), ("panggung.py", "K")):
    s = baca(f)
    s = ganti(s, f'''    for f in range(q0, q1, step):
        s.render.filepath = f"{{dst}}/{{f:04d}}.jpg"
        if os.path.exists(s.render.filepath):
            continue
        x = f + {m}.GESER
''', f"    for x in {m}.urut(s, dst, q0, q1, step):\n", f)
    tulis(f, s)

s = baca("film5.py")
s = ganti(s, "W, H, FPS = 1920, 1080, 48          # adegan 3D punya gambar utuh dan gambar setengah frame\n", "W, H, FPS = 1920, 1080, 60          # gambar adegan ke-j = frame 24fps ke j x 0,4\n")
s = ganti(s, '    """Nomor frame adegan (24 per detik) dalam kelipatan setengah."""\n    return int((t - t0) * 48 + 1e-3) / 2\n', '    """Frame adegan dalam hitungan 24 per detik; kelipatan 0,4."""\n    return int((t - t0) * FPS + 1e-3) * 24 / FPS\n')
i, j = s.index("    i = min(n - .5, max(0, i))\n"), s.index("    if not os.path.exists(f):\n")
s = s[:i] + '    j = min(math.ceil(n * 2.5) - 1, max(0, round(i * 2.5)))\n    f = f"{V5}/{name}/{j:05d}.jpg"\n' + s[j:]
s = ganti(s, "    card(frame((name, i), f), (0, 0, 0), H * zoom", "    card(frame((name, j), f), (0, 0, 0), H * zoom")
s = ganti(s, '"-preset", "slow", "-crf", "16"', '"-preset", "medium", "-crf", "14"')
tulis("film5.py", s)
print("rapi21 ok")
