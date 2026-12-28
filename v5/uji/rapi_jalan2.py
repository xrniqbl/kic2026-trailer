R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/"
U = {
"scripts/kaki.py": [
    ('            b0 = np.array(B(sx * abs(r["yaw0"]), 0)).T\n', '            b0 = np.array(B(r["yaw0"], 0)).T\n'),
],
"scripts/jalan_lurus.py": [
('''    """Arah sepatu dari garis tumit ke ujung pada sol, bukan dari titik terendahnya saja."""
    X = asli(o)
    out = {}
    for S, sx in kaki.SISI:
        sol, wt, _ = X[S]
        q = sol[:, :2]
        depan, belakang = q[q[:, 1] < np.percentile(q[:, 1], 15)].mean(0), q[q[:, 1] > np.percentile(q[:, 1], 85)].mean(0)
        d = depan - belakang
        out[S] = sol, wt, math.degrees(math.atan2(d[0], -d[1]))
    return out
''', '''    """Arah sepatu dari tumit ke ujung seluruh mesh sepatu; titik terendah sol saja tidak cukup untuk sepatu bertapak tipis."""
    X = asli(o)
    nama = {g.index: g.name for g in o.vertex_groups}
    out = {}
    for S, sx in kaki.SISI:
        q = np.array([v.co[:2] for v in o.data.vertices if sum(g.weight for g in v.groups if nama[g.group].startswith(S)) > .5])
        c = q.mean(0)
        d = np.linalg.eigh(np.cov((q - c).T))[1][:, 1]
        d *= np.sign(-d[1])
        t = (q - c) @ d
        d = q[t > np.percentile(t, 88)].mean(0) - q[t < np.percentile(t, 12)].mean(0)
        out[S] = *X[S][:2], math.degrees(math.atan2(d[0], -d[1]))
    return out
'''),
],
"scripts/v5l/minta.py": [
('"""Di WSL: minta A100 berulang sampai dapat, siapkan Blender 4.5.3 di /content, lalu biarkan menyala. Hanya A100.\n',
 '"""Di WSL: minta A100 dulu, lalu L4 bila A100 tidak tersedia (izin pengguna 28 Desember); siapkan Blender 4.5.3 dan biarkan menyala.\n'),
('''        k, o = colab("new", "-s", S, "--gpu", "A100", batas=330)
        if hidup():
            catat("DAPAT A100")
            return alat()
        catat("A100 belum tersedia", n + 1, " ".join(o.split())[40:150])
''', '''        for g in ("A100", "L4"):                             # L4 di Colab hanya punya satu bentuk mesin, yaitu yang RAM-nya besar
            k, o = colab("new", "-s", S, "--gpu", g, batas=330)
            if hidup():
                catat("DAPAT", g)
                return alat()
            catat(g, "belum tersedia", n + 1, " ".join(o.split())[40:150])
'''),
],
}
T = {}
for f, L in U.items():
    t = open(R + f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:80])
        t = t.replace(a, b)
    T[f] = t
for f, t in T.items():
    open(R + f, "w", encoding="utf8", newline="\n").write(t)
print("DIUBAH")
