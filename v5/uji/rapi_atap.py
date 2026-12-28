"""Bulu juntai dihitung sesudah semua tulang lain, dan diangkat secukupnya supaya merebah di atas atap, bukan menembusnya."""
P = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/garuda_final.py"
t = open(P, encoding="utf8").read()
a = t.index("    qb = D[\"badan\"].to_quaternion()\n    kini =")
b = t.index("    for n, j in I.items():\n        m = Matrix.Translation(-V(KEP[j]))")
c = t.index("Bq = searah(Bq)\n", b)
t = t[:a] + "    DASAR.append(D[\"badan\"].copy())\n" + t[b:c] + '''

def juntai(i, angkat):
    """Kelima bulu juntai pada frame ke-i: tiap ruas menyusul badan dengan jeda, ujungnya paling lambat. Mengembalikan matriks tulang dan titik-titiknya."""
    f, D, titik = F[i], {}, []
    w = ss(f, 418, 446)
    laju = 1 - w
    qb = DASAR[i].to_quaternion()
    kini = Quaternion(Hq[i]) @ qb
    for k in range(5):
        ruas = RUAS[k]
        sendi, gz, gx = DASAR[i] @ V(KEP[I[ruas[0]]]), 0., 0.
        for a, n in enumerate(ruas):
            u = (a + 1) / len(ruas)
            x = max(0., i - 7.5 * u)
            x0 = int(x)
            x1 = min(N - 1, x0 + 1)
            dulu = (Quaternion(Hq[x0]) @ Quaternion(BADAN[x0])).slerp(Quaternion(Hq[x1]) @ Quaternion(BADAN[x1]), x - x0)
            susul = Quaternion().slerp(kini.inverted() @ dulu, .55)
            gz += (1.7 * laju + 1.2 * w) * math.sin(FASE[i] - a * .66 + k * 1.3) * (.35 + u)
            gx += (1.9 * laju + .7 * w) * math.sin(FASE[i] * 1.17 - a * .60 + k * .8) * (.35 + u) - angkat
            R = qb @ susul @ rot("Z", gz).to_quaternion() @ rot("X", gx).to_quaternion()
            D[n] = Matrix.Translation(sendi) @ R.to_matrix().to_4x4() @ Matrix.Translation(-V(KEP[I[n]]))
            arah = V(KEP[I[ruas[min(a + 1, len(ruas) - 1)]]]) - V(KEP[I[ruas[min(a, len(ruas) - 2)]]])
            sendi = D[n] @ (V(KEP[I[n]]) + arah)
            titik.append(sendi)
        titik += [sendi + R @ arah.normalized() * x + R @ V((y, 0, 0)) for x in (.25, .55) for y in (-.3, 0, .3)]      # kipas di ujung bulu
    return D, titik


atap = bpy.data.objects["Senayan atap membran"]
Mi = atap.matrix_world.inverted()


def terendah(i, titik):
    """Jarak terkecil titik bulu ke atap dalam satuan scene; besar bila tidak di atas atap."""
    m = Matrix.LocRotScale(V(Hp[i]), Quaternion(Hq[i]), V(Hs[i])) @ RIG[i]
    jarak = 9.
    for p in titik:
        p = m @ p
        ok, q, _, _ = atap.ray_cast(Mi @ (p + V((0, 0, 30))), (Mi.to_3x3() @ V((0, 0, -1))).normalized())
        if ok:
            jarak = min(jarak, p.z - (atap.matrix_world @ q).z)
    return jarak


L = np.zeros(N)
for i, f in enumerate(F):
    if f >= 380:
        while L[i] < 14 and terendah(i, juntai(i, L[i])[1]) < .16:
            L[i] += .5
mentah = L.copy()
L = np.array([L[max(0, i - 7):i + 8].max() for i in range(N)])                 # sudah terangkat sebelum menyentuh
L = halus(L[:, None], 4.)[:, 0]
print("BULU DIANGKAT maks", round(float(mentah.max()), 1), "derajat per ruas, mulai frame", int(F[mentah > 0][0]) if (mentah > 0).any() else None)
for i in range(N):
    D, _ = juntai(i, L[i])
    for n, M in D.items():
        j = I[n]
        m = Matrix.Translation(-V(KEP[j])) @ M @ Matrix.Translation(V(KEP[j]))
        Bp[i, j], Bq[i, j] = m.translation, m.to_quaternion()
''' + t[c:]
t = t.replace('BADAN = Bq[:, I["badan"]].copy()\n', 'BADAN, DASAR = Bq[:, I["badan"]].copy(), []\nRUAS = [sorted((n for n in B if n.startswith(f"juntai{k}_")), key=lambda n: int(n.split("_")[1])) for k in range(5)]\n', 1)
t = t.replace("KAM = [bpy.data.objects", "RIG = []\nKAM = [bpy.data.objects", 1)
x = "    m = hero.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world\n"
assert t.count(x) == 1
t = t.replace(x, x + "    RIG.append(m.inverted() @ rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)\n")
compile(t, P, "exec")
open(P, "w", encoding="utf8", newline="\n").write(t)
print("DIUBAH")
