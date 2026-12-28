"""Kulit dan sepatu tidak menembus baju; rambut lebih bervolume supaya tidak terlihat cepak."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/orang.py", [
    ("def helai(o, i, n=6500):", '''def ke_dalam(o, baju, celah=.006, dekat=.022):
    """Titik badan atau sepatu yang menempel atau keluar dari baju ditarik sedikit ke dalam, supaya tidak menembus saat bergerak."""
    from mathutils.bvhtree import BVHTree
    T = BVHTree.FromPolygons([baju.matrix_world @ v.co for v in baju.data.vertices], [tuple(f.vertices) for f in baju.data.polygons])
    m, n = o.matrix_world, 0
    arah, balik = m.to_3x3().normalized(), m.inverted()
    for v in o.data.vertices:
        p = m @ v.co
        c, k, _, _ = T.find_nearest(p, dekat)
        if c is None:
            continue
        if k.dot(arah @ v.normal) < 0:
            k = -k
        x = (p - c).dot(k) + celah
        if x > 0:
            v.co = balik @ (p - k * x)
            n += 1
    o.data.update()
    return n


def helai(o, i, n=9000):'''),
    ('panjang = .060 if gaya in ("long01", "bob01") else .030\n', 'panjang = .060 if gaya in ("long01", "bob01") else .030 if gaya == "ponytail01" else .046\n    angkat = .4 if gaya in ("long01", "ponytail01") else 1.\n'),
    ("naik, q0 = r.uniform(.002, .007), len(V_)", "naik, q0 = r.uniform(.005, .019) * angkat, len(V_)"),
    ("    parts.append(helai(parts[3], i))\n", '''    print("RAPAT BAJU", i, [ke_dalam(o, parts[1]) for o in (body, *BODY.values(), parts[2])], flush=True)
    parts.append(helai(parts[3], i))
'''),
])
print("rapi15 ok")
