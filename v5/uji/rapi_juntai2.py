"""Bulu juntai menyusul putaran badan dengan jeda yang membesar ke ujung, ditambah gelombang angin. Simulasi rantai lama melipat balik karena tidak punya kekakuan."""
for F in ("v5/scripts/garuda.py", "v5/cycles_v5k/garuda.py"):
    P = "C:/Users/Iqbal/Documents/kic2026-trailer/" + F
    t = open(P, encoding="utf8").read()
    a = t.index("    # juntai: titik hasil simulasi di dunia dikembalikan ke ruang burung")
    b = t.index("    return D\n", a)
    t = t[:a] + '''    # juntai: tiap ruas menyusul putaran badan dengan jeda yang membesar ke ujung, ditambah gelombang angin
    qb, kini = dasar.to_quaternion(), Quaternion(R[i])
    for j, (nama, N, _) in enumerate(d["juntai"]):
        sendi, gz, gx = dasar @ V(N[0]), 0., 0.
        for k, n in enumerate(nama):
            u = (k + 1) / len(nama)
            x = max(0., i - .31 * u * HZ)
            x0 = int(x)
            dulu = Quaternion(R[x0]).slerp(Quaternion(R[min(len(t) - 1, x0 + 1)]), x - x0)
            susul = Quaternion().slerp(kini.inverted() @ dulu, .55)
            kuat = campur(1., .62, H) * (.35 + u)
            gz += 1.8 * kuat * math.sin(4.2 * t[i] - k * .66 + j * 1.3)
            gx += 1.8 * kuat * math.sin(4.9 * t[i] - k * .60 + j * .8) + 2.2 * m * laju(1.6 + 1.1 * u) * (1 - H)
            Rk = susul @ qb @ rot("Z", gz).to_quaternion() @ rot("X", gx).to_quaternion()
            D[n] = Matrix.Translation(sendi) @ Rk.to_matrix().to_4x4() @ Matrix.Translation(-V(N[k]))
            sendi = D[n] @ V(N[k + 1])
''' + t[b:]
    compile(t, F, "exec")
    open(P, "w", encoding="utf8", newline="\n").write(t)
    print("DIUBAH", F)
