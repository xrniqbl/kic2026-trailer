"""Bulu juntai: arah tiap ruas diteruskan dari ruas sebelumnya dengan putaran terpendek, jadi tidak terbalik saat menggantung tegak."""
for F in ("v5/scripts/garuda.py", "v5/cycles_v5k/garuda.py"):
    t = open("C:/Users/Iqbal/Documents/kic2026-trailer/" + F, encoding="utf8").read()
    a = t.index("        atas = V((0, 0, 1))\n        for k, n in enumerate(nama):")
    b = t.index("            D[n] = Matrix.Translation(Qw[k]) @ Rk.to_4x4()", a)
    t = t[:a] + '''        acuan = D["badan"].to_quaternion()
        for k, n in enumerate(nama):
            d0 = N[k + 1] - N[k]
            acuan = (acuan @ d0).rotation_difference(Qw[k + 1] - Qw[k]) @ acuan
            Rk = acuan.to_matrix()
''' + t[b:]
    compile(t, F, "exec")
    open("C:/Users/Iqbal/Documents/kic2026-trailer/" + F, "w", encoding="utf8", newline="\n").write(t)
    print("DIUBAH", F)
