def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline=chr(10)).write(s)
# dua lapis kain yang berdekatan memakai rumus bobot yang sama di titik yang sama, jadi bergerak bersama dan tidak saling menembus
edit("v5/scripts/musashi.py", [
    ("return mix(w_coat(p), w_body(c),", "return mix(w_coat(p), w_body(p),"),
    ("legs[S + \"UpLeg\"], legs[S + \"Leg\"] = k * (1 - .75 * low), k * .75 * low", "legs[S + \"UpLeg\"], legs[S + \"Leg\"] = k * (1 - .92 * low), k * .92 * low"),
    ("    w = mix(w, {S + \"Foot\": 1}, 1 - ss(p.z, .10, .17))\n", "    w = mix(w, w_body(p), ss(p.z, .17, .27))              # betis di dalam celana bergerak bersama kainnya\n    w = mix(w, {S + \"Foot\": 1}, 1 - ss(p.z, .10, .17))\n"),
])
# lengan baju milik lengan itu sendiri bukan tembusan
edit("v5/scripts/pisah.py", [
    ("    return {n: [tuple(f.vertices) for f in o.data.polygons if f.vertices[0] in q] for n, q in S.items()}\n",
     '''    F = {n: [tuple(f.vertices) for f in o.data.polygons if f.vertices[0] in q] for n, q in S.items()}
    for s in ("Left", "Right"):                          # badan tanpa lengan baju sisi itu
        ids = {o.vertex_groups[s + b].index for b in ("Arm", "ForeArm")}
        ikut = {v.index for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in ids) > .35}
        F["badan" + s] = [f for f in F["badan"] if not any(i in ikut for i in f)]
        F["mantel" + s] = [f for f in F["mantel"] if not any(i in ikut for i in f)]
    return F
'''),
    ('            lain = BVHTree.FromPolygons(pts, F["badan"] + F["sarung"] + F["mantel"])\n', '            lain = {S: BVHTree.FromPolygons(pts, F["badan" + S] + F["sarung"] + F["mantel" + S]) for S in K}\n'),
    (".overlap(lain)})", ".overlap(lain[S])})"),
    ('BVHTree.FromPolygons(pts, F[b]))}', 'BVHTree.FromPolygons(pts, F[b if b == "sarung" else b + S]))}'),
])
edit("v5/uji/tembus.py", [
    ('        note(f"lengan {S_} x badan", g, hit(P, low, P, F["badan"]))\n        note(f"lengan {S_} x mantel", g, hit(P, low, P, F["mantel"]))\n',
     '        note(f"lengan {S_} x badan", g, hit(P, low, P, F["badan" + W]))\n        note(f"lengan {S_} x mantel", g, hit(P, low, P, F["mantel" + W]))\n'),
    ("\n\ndef area(P, f):", '''
import pisah
F.update({n: f for n, f in pisah.bagian(P3).items() if n.startswith(("badan", "mantel")) and len(n) > 6})


def area(P, f):'''),
])
