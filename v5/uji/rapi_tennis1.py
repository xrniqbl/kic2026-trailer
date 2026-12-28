"""Atap bawah stadion tidak lagi tertutup dinding dalam; parapet menutup celah di tepinya. Pemeriksa ditambah uji sinar dari atas."""
R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/"
U = {
"scripts/v5l/sumber/kic_tennis_indoor.py": [
    ("    j.lapis([bulat(A - d, B_ - d, r - d, z) for z in (z0 - .2, zt - .1)], 0, (True, True))\n",
     "    z_tepi = tinggi(A - .3 * r, B_ - .3 * r) - .15                    # titik atap terendah, di sudut; dinding berhenti di bawahnya\n"
     "    j.lapis([bulat(A - d, B_ - d, r - d, z) for z in (z0 - .2, z_tepi)], 0, (True, False))\n"),
    ("((-.70, zt - 1.2), (.34, zt - .35),", "((-.70, z_tepi - .2), (-.45, z_tepi - .2), (-.45, zt - .35), (.34, zt - .35),"),
],
"uji/cek_tennis.py": [
    ("f = bpy.data.objects[\"Tennis fasad bilah\"]\n", '''tutup = {}
for x in np.arange(-43, 43.1, 1.7):
    for y in np.arange(-33, 33.1, 1.7):
        ok, p, _, _, o, _ = s.ray_cast(dg, V((x, y, 60)), V((0, 0, -1)))
        n_ = o.name.split(".")[0] if ok else "kosong"
        tutup[n_] = tutup.get(n_, 0) + 1
print("DARI ATAS terlihat", tutup)
f = bpy.data.objects["Tennis fasad bilah"]
'''),
],
}
T = {}
for f, L in U.items():
    t = open(R + f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:90])
        t = t.replace(a, b)
    T[f] = t
for f, t in T.items():
    open(R + f, "w", encoding="utf8", newline="\n").write(t)
print("DIUBAH", list(T))
