R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/"
U = {
"kic_look_garuda.py": [
    ("LANGIT = 0.20\n", "LANGIT = 0.30\n"),
    ("BARA = 260  ", "BARA = 90   "),
    ("d.energy, d.color = FILL * 5.5 * jauh * jauh", "d.energy, d.color = FILL * 24.0 * jauh * jauh"),
    ("tinggi * r.uniform(.0022, .0075, n) * (1 + 1.2 * (r.random(n) > .92))", "tinggi * r.uniform(.0016, .0048, n) * (1 + .8 * (r.random(n) > .94))"),
    ("{0: c.outputs[0], 1: 9.0}", "{0: c.outputs[0], 1: 4.5}"),
    (".0, (.018, .0095, .0055, 1)          # cokelat hampir hitam", ".0, (.046, .024, .0125, 1)           # cokelat tua"),
    ("(.070, .034, .0150, 1)                        # perunggu gelap", "(.135, .066, .0270, 1)                        # perunggu gelap"),
    ("(.310, .150, .045, 1)                         # tembaga", "(.400, .205, .065, 1)                         # tembaga"),
    ('"Emission_Strength=p.h("MULTIPLY", iris, .4)', '"Emission_Strength=p.h("MULTIPLY", iris, .4)') if False else ("math.radians(56)", "math.radians(62)"),
],
"rakit.py": [
    ("W = KO.gerak()\n", '''

def tatap(awal, lama, tunduk=-20.0, toleh=38.0):
    """Setelah mendarat, kepala menunduk dan menoleh ke kamera shot stadion supaya wajahnya terlihat dari bawah. Leher ikut melengkung bertahap."""
    rig = bpy.data.objects["Garuda_Rig"]
    F = range(awal, s.frame_end + 1)
    nama = ("leher1", "leher2", "kepala", "jambul")
    asal = {n: rig.data.bones[n].head_local.copy() for n in nama}
    di = lambda p, q: Matrix.Translation(p) @ q @ Matrix.Translation(-p)
    X = {n: [] for n in nama}
    for f in F:
        s.frame_set(f)
        u = min(1.0, max(0.0, (f - awal) / lama))
        u = u * u * (3 - 2 * u)
        M = {n: Matrix.Translation(asal[n]) @ rig.pose.bones[n].matrix_basis @ Matrix.Translation(-asal[n]) for n in nama}
        d = M["kepala"].to_quaternion() @ V((0, 1, 0))
        naik, arah = math.degrees(math.asin(max(-1, min(1, d.z)))), math.degrees(math.atan2(-d.x, d.y))      # + = menoleh ke kiri burung
        a, b = (tunduk - naik) * u, (toleh - arah) * u
        C = Matrix.Identity(4)
        for n, k in (("leher1", .22), ("leher2", .33), ("kepala", .45)):
            p = C @ (M[n] @ asal[n])
            C = di(p, Matrix.Rotation(math.radians(b * k), 4, "Z") @ Matrix.Rotation(math.radians(a * k), 4, "X")) @ C
            X[n].append(C @ M[n])
        X["jambul"].append(C @ M["jambul"])
    for n in nama:
        pb, lalu = rig.pose.bones[n], None
        for f, m in zip(F, X[n]):
            b = Matrix.Translation(-asal[n]) @ m @ Matrix.Translation(asal[n])
            q = b.to_quaternion()
            if lalu and lalu.dot(q) < 0:
                q.negate()
            lalu = q
            pb.location, pb.rotation_quaternion = b.translation, q
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
    s.frame_set(1)


W = KO.gerak()
tatap(W["L"] - 4, 34)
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
