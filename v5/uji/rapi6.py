"""Badan baju di bawah ketiak tidak ikut lengan: dipisah menurut sambungan mesh, lalu bobotnya dihaluskan di ketiak."""
p = "v5/scripts/musashi.py"
s = open(p, encoding="utf8").read()


def g(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a)
    s = s.replace(a, b)


g("def build():\n", '''def w_baju(o, ids, ketiak=1.28):
    """Bobot baju dan celana per titik. Di bawah ketiak, badan baju dan lengan baju adalah potongan terpisah: hanya lengan baju yang ikut lengan."""
    P, satu, key = [v.co for v in o.data.vertices], {}, {}
    for i in ids:
        satu[i] = key.setdefault(tuple(round(x, 4) for x in P[i]), i)
    muka = [[satu[i] for i in f.vertices] for f in o.data.polygons if f.vertices[0] in satu]
    induk, dekat = {}, {}

    def root(i):
        while induk.setdefault(i, i) != i:
            i = induk[i]
        return i
    for f in muka:
        for a, b in zip(f, f[1:] + f[:1]):
            dekat.setdefault(a, set()).add(b)
            dekat.setdefault(b, set()).add(a)
        if all(P[i].z < ketiak for i in f):
            for i in f[1:]:
                induk[root(i)] = root(f[0])
    n = {}
    for i in list(induk):
        n[root(i)] = n.get(root(i), 0) + 1
    utama = max(n, key=n.get)
    torso = {i for i in induk if root(i) == utama}
    W = {}
    for i in set(satu.values()):
        w = w_body(P[i])
        if i in torso and P[i].z > 1.02:
            w = {k: x for k, x in w.items() if "Arm" not in k and "Shoulder" not in k}
            w = w if sum(w.values()) > .05 else ladder(P[i].z, TRUNK)
            t = sum(w.values())
            w = {k: x / t for k, x in w.items()}
        W[i] = w
    for _ in range(6):                                    # peralihan halus di sekitar ketiak saja
        N = {}
        for i, w in W.items():
            k = .5 * ss(P[i].z, 1.20, 1.28) * (1 - ss(P[i].z, 1.36, 1.42))
            if k > 0 and i in dekat:
                r = {}
                for j in dekat[i]:
                    for m, x in W[j].items():
                        r[m] = r.get(m, 0) + x / len(dekat[i])
                w = mix(w, r, k)
            N[i] = w
        W = N
    return {i: W[a] for i, a in satu.items()}, {i for i, a in satu.items() if a in torso}


def build():
''')
g('''            kulit = BVHTree.FromPolygons([v.co for v in o.data.vertices], muka)

            def kain(p):
''', '''            asal, torso = w_baju(o, isl[0])
            tepi = [f for f in muka if not all(i in torso for i in f)]
            titik = [v.co for v in o.data.vertices]
            semua = BVHTree.FromPolygons(titik, muka), muka
            selain_badan = BVHTree.FromPolygons(titik, tepi), tepi

            def kain(p, lapis=semua):
''')
g("                c, _, i, d = kulit.find_nearest(p)\n                q = [o.data.vertices[k].co for k in muka[i]]\n", "                c, _, i, d = lapis[0].find_nearest(p)\n                q = [titik[k] for k in lapis[1][i]]\n")
g("for x, k in zip(q, poly_3d_calc(q, c)):\n                    for n, t in w_body(x).items():", "for x, k in zip(lapis[1][i], poly_3d_calc(q, c)):\n                    for n, t in asal[x].items():")
g("return mix(w_arm(p, S, s), kain(p)[0], ss(", "return mix(w_arm(p, S, s), kain(p, selain_badan)[0], ss(")
g("            def baju(p):\n", "            def baju(p, w):\n")
g("                w = w_body(p)\n                c, _, i, d = mantel", "                c, _, i, d = mantel")
g("            w = rule[v.index](v.co) if rule else", "            w = (rule[v.index](v.co, asal[v.index]) if rule[v.index] is baju else rule[v.index](v.co)) if rule else")
open(p, "w", encoding="utf8", newline="\n").write(s)
print("rapi6 ok")
