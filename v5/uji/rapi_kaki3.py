R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/"
U = {
"tangkap.py": [
('''    P, x = [], float(F0)
    frames = []
    for q in range(N + 6):
        frames.append(x)
        x += 1 - .93 * ss(q, CATCH - 30, CATCH + 8)
''', '''    import kaki
    import numpy as np
    P, x = [], float(F0)
    frames = []
    # berhenti tepat saat kedua kaki menapak, bukan di tengah ayunan
    pijak = np.zeros((2, total))
    HS = [sk.fk(p)[1] for p in src]
    for i, S in enumerate(("Left", "Right")):
        for a, b in kaki.tapakan(np.array([h[S + "ToeBase"][:] for h in HS])):
            pijak[i, a:b + 1] = 1
    mulai = CATCH - 30
    dua = [i for i in range(F0 + mulai + 12, total - 2) if pijak[:, i - 1].all()]
    henti = min(dua, key=lambda i: abs(i - (F0 + mulai + 19)))      # frame rekaman tempat ia berhenti
    selesai = mulai + 2 * (henti - F0 - mulai)
    for q in range(N + 6):
        frames.append(x)
        x += 1 - ss(q, mulai, selesai)
'''),
('''    H = [sk.fk(p)[1] for p in P]
    rest = [''', '''    # kaki belakang menyusul ke samping kaki depan, badan pindah ke atas keduanya, lalu bernapas dan berpindah berat pelan
    h = sk.fk(P[int(selesai) + 1])[1]
    depan, belakang = sorted(("Left", "Right"), key=lambda S: h[S + "ToeBase"].y)
    langkah = (h[depan + "ToeBase"].y + .10 - h[belakang + "ToeBase"].y)
    pindah = (h[depan + "Foot"].y + .05 - .07) - h["Hips"].y
    RI, s0 = sk.rest["Hips"].inverted(), int(selesai) - 5
    for q, p in enumerate(P):
        k, m = ss(q, s0, s0 + 17), ss(q, s0 - 5, s0 + 22)
        if m <= 0:
            continue
        A = sk.fk(p)[1]
        A = {S: A[S + "Foot"].copy() for S in ("Left", "Right")}
        hidup = ss(q, s0 + 16, s0 + 44)
        P[q] = p = (p[0], p[1] + RI @ V((.007 * math.sin(q * .052) * hidup, pindah * m, -.012 * m + .002 * math.sin(q * .10) * hidup)))
        A[belakang] += V((0, langkah * k, .05 * math.sin(math.pi * k)))
        for S in A:
            sk.leg(p, S, A[S])
        sk.fk(p, {"Spine1": MO.rot("X", -1.1 * math.sin(q * .10) * hidup)})
    H = [sk.fk(p)[1] for p in P]
    rest = ['''),
("    MO.lock_feet(sk, P)\n    rig.animation_data_clear()\n", "    MO.lock_feet(sk, P)\n    kaki.lurus(sk, P, .005)\n    print(\"BERHENTI di\", selesai, \"kaki belakang\", belakang, \"menyusul cm\", round(100 * langkah), flush=True)\n    rig.animation_data_clear()\n"),
],
"gerak.py": [
("        MO.lock_feet(sk, P)\n        M.lift(sk, P)\n        MO.write(rig, P)\n",
 "        MO.lock_feet(sk, P)\n        import kaki\n        kaki.lurus(sk, P, -.034, naik=lambda f: 1 - MO.ss(f - I.PRE, I.STOP - 12, I.REACH - 14))      # sesudah berhenti tinggi badan tidak diubah: tangan harus tetap di tutup peti\n        MO.write(rig, P)\n"),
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
    open(R + f, "w", encoding="utf8").write(t)
print("DIUBAH")
