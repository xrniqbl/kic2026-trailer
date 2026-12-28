"""Sisa tembusan: jari dan tutup kotak, jari dan foto saat menangkap, mantel dan sarung pedang, foto dan tiang."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline=chr(10)).write(s)


edit("v5/scripts/tangan.py", [
    ("def frame(d, side):", '''def ujung(rig, o, S, pose="angkat"):
    """Titik paling depan dari jari pada satu pose, diukur dari permukaan mesh: inilah yang menempel di tutup kotak."""
    kunci(rig, S, {pose: 1})
    bpy.context.view_layer.update()
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    ids = {g.index for g in o.vertex_groups if g.name.startswith(S + "_")}
    a = HAND[S]["axes"][0]
    q = [me.vertices[v.index].co.copy() for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in ids) > .3]
    e.to_mesh_clear()
    kunci(rig, S, {"santai": 1})
    t = HAND[S]["tips"][pose]
    return t + a * (max(p.dot(a) for p in q) - t.dot(a) + .002)


def frame(d, side):'''),
])

edit("v5/scripts/pisah.py", [
    ("def write_from(rig, P, start=1):", '''def ayun_aman(rig, sk, P, start=1, tarik=None, putaran=6, step=3):
    """Ayunkan kain, lalu angkat mantel di frame yang menembus sarung pedang sampai bebas."""
    import kain
    o = bpy.data.objects["Part3"]
    F = bagian(o)
    n = len(P)
    K = np.zeros(n)
    halus = lambda a: np.convolve(np.pad(a, 15, mode="edge"), np.exp(-.5 * (np.arange(-15, 16) / 6.) ** 2) / np.exp(-.5 * (np.arange(-15, 16) / 6.) ** 2).sum(), "valid")
    for it in range(putaran):
        G = halus(K)

        def dorong(f, j):
            v = tarik(f, j) if tarik else V()
            return v + V((-.10, .30, .34)) * float(G[min(n - 1, max(0, f))])
        kain.ayun(rig, sk, P, start=start, tarik=dorong)
        bad, naik = [], np.zeros(n)
        for f in range(0, n, step):
            bpy.context.scene.frame_set(start + f)
            pts = [V(x) for x in titik(o)]
            k = len(BVHTree.FromPolygons(pts, F["mantel"]).overlap(BVHTree.FromPolygons(pts, F["sarung"])))
            if k:
                bad.append(f)
                naik[f:f + step] = .5 + min(.8, k / 60)
        print("MANTEL putaran", it, "frame menembus sarung pedang", len(bad), "dari", len(range(0, n, step)), (bad[0], bad[-1]) if bad else "", flush=True)
        if not bad:
            break
        K = np.minimum(K + np.array([naik[max(0, i - 8):i + 9].max() for i in range(n)]), 4)


def write_from(rig, P, start=1):'''),
])

s = open("v5/scripts/gerak.py", encoding="utf8").read()
assert s.count("kain.ayun(") == 3
s = s.replace("kain.ayun(", "pisah.ayun_aman(")
a = 'grip=tangan.HAND[S]["tips"]["angkat"])'
assert s.count(a) == 1
s = s.replace(a, 'grip=tangan.ujung(rig, bpy.data.objects["Part3"], S))')
open("v5/scripts/gerak.py", "w", encoding="utf8", newline=chr(10)).write(s)

edit("v5/scripts/tangkap.py", [
    ("hold = ss(q, CATCH - 2, CATCH + 14)", "hold = ss(q, CATCH - 18, CATCH - 3)      # kertas sudah rata sebelum jari menutup"),
])

edit("v5/scripts/kenangan.py", [
    ("    k = time.time()\n    for q in range(q0, q1, step):\n", '''    bersihkan(s, feat, [o for o, *_ in fly])
    k = time.time()
    for q in range(q0, q1, step):
'''),
    ("def main():\n", '''def bersihkan(s, utama, kecil):
    """Tidak ada foto yang menembus bangunan: foto kecil yang menabrak dibuang, tiang pendek yang ditabrak foto utama disingkirkan."""
    from mathutils.bvhtree import BVHTree
    nama = ("tiang", "gapura", "balai", "kiri", "kanan", "kiri2", "menara", "puing")
    B = [o for o in bpy.data.objects if o.type == "MESH" and o.name.split(".")[0] in nama]
    W = {o: ([o.matrix_world @ v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons]) for o in B}
    T = {o: BVHTree.FromPolygons(*w) for o, w in W.items()}
    buang, kena = set(), {}
    for q in range(0, N, 2):
        s.frame_set(F0 + q)
        for o in (*utama, *kecil):
            if o in buang or o.scale.x < .05 or o.matrix_world.translation.z < -5:
                continue
            t = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons])
            for b, x in T.items():
                hit = t.overlap(x)
                if hit and o in kecil:
                    buang.add(o)
                    break
                kena.setdefault(b, set()).update(i for _, i in hit)
    for o in buang:
        bpy.data.objects.remove(o)
    n = 0
    for b, F in kena.items():
        if not F:
            continue
        p = list(range(len(b.data.vertices)))

        def root(i):
            while p[i] != i:
                p[i] = p[p[i]]
                i = p[i]
            return i
        for f in b.data.polygons:
            for v in f.vertices[1:]:
                p[root(v)] = root(f.vertices[0])
        P = [b.matrix_world @ v.co for v in b.data.vertices]
        pusat = [P[b.data.polygons[f].vertices[0]] for f in F]
        for o in B:                                        # tiang, alasnya, dan bahan lain di tempat yang sama ikut disingkirkan
            if o.name.split(".")[0] != "tiang":
                continue
            for v in o.data.vertices:
                w = o.matrix_world @ v.co
                if any((w.xy - c.xy).length < .55 for c in pusat):
                    v.co.z -= 30
                    n += 1
    print("BERSIH foto kecil dibuang", len(buang), "| titik tiang disingkirkan", n, flush=True)


def main():
'''),
])
print("rapi3 ok")
