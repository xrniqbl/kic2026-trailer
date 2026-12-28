"""Putaran gerak penonton menyatu di 60 gambar per detik, bayangan arena dan stage lebih halus, fase render, dan paket final untuk Colab."""
U = "v5/scripts/"


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit(U + "kertas.py", [
    ("key=lambda j: (j % 5 != 0, j))]      # kerangka dulu, lalu sisanya\n",
     "key=lambda j: (j % 5 != 0, j)) if os.environ.get(\"FASE\") != \"1\" or j % 5 == 0]      # kerangka dulu, lalu sisanya; FASE=1 hanya kerangka\n"),
])
edit(U + "panggung.py", [
    ("def fans(ok, xr, yr, z, gap=.62):\n", '''def sambung(cols):
    """Frame LONG + 1 disamakan dengan frame 1, supaya putaran gerak tidak berhenti sekejap saat berulang."""
    sudah = set()
    for c in cols:
        for o in c.objects:
            a = o.animation_data and o.animation_data.action
            if not a or a.name in sudah:
                continue
            sudah.add(a.name)
            for layer in a.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        G = {}
                        for fc in bag.fcurves:
                            G.setdefault(fc.data_path, []).append(fc)
                        for path, F in G.items():
                            awal, akhir = ([fc.evaluate(x) for fc in F] for x in (1, LONG))
                            tanda = -1 if path.endswith("rotation_quaternion") and sum(p * q for p, q in zip(awal, akhir)) < 0 else 1
                            for fc, x in zip(F, awal):
                                fc.keyframe_points.insert(LONG + 1, tanda * x)
                                fc.update()
    print("PUTARAN disambung", len(sudah), flush=True)


def fans(ok, xr, yr, z, gap=.62):
'''),
    ("    C = list(b.collections)\n", "    C = list(b.collections)\n    sambung(C)\n"),
    ("    s.eevee.volumetric_end = 45\n", "    s.eevee.volumetric_end = 45\n    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 2, 6\n"),
])
edit(U + "arena.py", [("    s.eevee.volumetric_end = 130\n", "    s.eevee.volumetric_end = 130\n    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 2, 6\n")])
edit(U + "film5.py", [
    ("    return int((t - t0) * FPS + 1e-3) * 24 / FPS\n", "    return int((t + GESERAN - t0) * FPS + 1e-3) * 24 / FPS\n"),
    ("def at(t, t0=0.):\n", "GESERAN = 0.      # sampel blur di dalam satu gambar tetap memakai frame adegan yang sama\n\n\ndef at(t, t0=0.):\n"),
    ("def render(t):\n", "def render(t):\n    global GESERAN\n"),
    ("        fn(t + i / n * .5 / FPS)\n", "        GESERAN = -i / n * .5 / FPS\n        fn(t + i / n * .5 / FPS)\n"),
    ("    lb = .055 *", "    GESERAN = 0.\n    lb = .055 *"),
])
edit("v5/colab/kemas_hero.py", [
    ("shutil.rmtree(P", '''F += ["v5/scripts/film5.py", "v5/scripts/piala.py", "v5/hasil/lacak_kotak.json", "v5/hasil/lacak_tangkap.json", "audio/song_long.wav", "assets/bg/smoke.png", "assets/bg/gold.png"]
shutil.rmtree(P'''),
])
print("rapi22 ok")
