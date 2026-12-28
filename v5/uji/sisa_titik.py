p = "v5/scripts/tangan.py"
s = open(p, encoding="utf8").read()
a = "    (short, bad, d), m, n = best\n"
assert s.count(a) == 1
s = s.replace(a, a + '''    rl, rr = [v for v in L if v not in m], [v for v in R if v not in set(m.values())]
    if rl and len(rl) == len(rr) <= 7:                    # titik yang tersambung hanya lewat ujung: cari susunan yang mukanya cocok
        import itertools
        faces, left = {frozenset(f) for f in fr}, [f for f in fl if any(v in rl for v in f)]
        ok = []
        for q in itertools.permutations(rr):
            t = {**m, **dict(zip(rl, q))}
            if all(frozenset(t[v] for v in f) in faces for f in left):
                ok.append((sum((uv[x] - uv[y]).length for x, y in zip(rl, q)), t))
        assert ok, "sisa titik tidak cocok"
        m = min(ok, key=lambda x: x[0])[1]
        short, n, d = False, len({frozenset(m[v] for v in f) for f in fl} & faces), max((uv[x] - uv[y]).length for x, y in m.items())
''')
open(p, "w", encoding="utf8", newline=chr(10)).write(s)
