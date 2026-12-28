F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/tangkap.py"
t = open(F, encoding="utf8").read()
L = [
('''        A[belakang] += V((0, langkah * k, .05 * math.sin(math.pi * k)))
        for S in A:
            sk.leg(p, S, A[S])
''', '''        # kaki yang menyusul mendarat rata: pergelangan setinggi pose berdiri dan tumit turun, tidak berjinjit
        rata = V((A[belakang].x, bola + sk.head[belakang + "Foot"].y - sk.head[belakang + "ToeBase"].y, tanah + sk.head[belakang + "Foot"].z - sk.head[belakang + "ToeBase"].z))
        A[belakang] = A[belakang].lerp(rata, k) + V((0, 0, .05 * math.sin(math.pi * k)))
        for S in A:
            sk.leg(p, S, A[S])
        for n in (belakang + "Foot", belakang + "ToeBase"):
            W = sk.fk(p)[0]
            a, b = W[n].to_quaternion(), sk.rest[n].to_quaternion()
            sk.set(p, W, n, a.slerp(b if a.dot(b) >= 0 else -b, k).to_matrix())
'''),
('''    pindah = (h[depan + "Foot"].y''', '''    bola, tanah = h[depan + "ToeBase"].y + .10, min(x[S + "ToeBase"].z for x in HS for S in ("Left", "Right"))
    pindah = (h[depan + "Foot"].y'''),
]
for a, b in L:
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, b)
open(F, "w", encoding="utf8").write(t)
print("DIUBAH")
