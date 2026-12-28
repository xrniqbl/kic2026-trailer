"""Foto kenangan menyingkir dari mantel, dan lengan diperiksa di setiap frame pada adegan kenangan."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/gerak.py", [("    pisah.lengan(rig, MO.Skel(rig), P)\n", "    pisah.lengan(rig, MO.Skel(rig), P, step=1)\n")])
edit("v5/scripts/kenangan.py", [
    ("def bersihkan(s, utama, kecil):\n", '''def singkirkan(s, rig, utama, letak, jarak=.05):
    """Geser foto utama ke luar jalan di frame yang terlalu dekat dengan tubuh atau mantel hero, dengan peralihan halus."""
    from mathutils.bvhtree import BVHTree
    hero = [o for o in rig.children if o.type == "MESH"]
    G = [[0.] * N for _ in utama]
    for putaran in range(8):
        naik, kena = [[0.] * N for _ in utama], 0
        for q in range(0, N, 2):
            s.frame_set(F0 + q)
            h, T = rig.matrix_world @ rig.pose.bones["Hips"].head, None
            for i, o in enumerate(utama):
                if o.scale.x < .05 or (o.matrix_world.translation - h).length > 3.2:
                    continue
                if T is None:
                    dg = bpy.context.evaluated_depsgraph_get()
                    T = [(BVHTree.FromObject(x, dg), x.matrix_world.inverted()) for x in hero]
                P, F = [o.matrix_world @ v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons]
                if any(BVHTree.FromPolygons([m @ p for p in P], F).overlap(t) or any(t.find_nearest(m @ p, jarak)[0] for p in P) for t, m in T):
                    naik[i][q] = .14
                    kena += 1
        print("SINGKIR putaran", putaran, "foto terlalu dekat", kena, "kejadian", flush=True)
        if not kena:
            break
        for i, o in enumerate(utama):
            if not any(naik[i]):
                continue
            G[i] = [g + max(naik[i][max(0, q - 8):q + 9]) for q, g in enumerate(G[i])]
            w = [math.exp(-.5 * (d / 7) ** 2) for d in range(-18, 19)]
            for q in range(N):
                a = sum(k * G[i][min(N - 1, max(0, q + d))] for k, d in zip(w, range(-18, 19))) / sum(w)
                c, sx = letak[i][q]
                o.location = c + V((sx * a, 0, 0))
                o.keyframe_insert("location", frame=F0 + q)


def bersihkan(s, utama, kecil):
'''),
    ("    for q in range(-1, N + 1):\n        f, h = F0 + q, path(q)\n", "    letak = [{} for _ in feat]\n    for q in range(-1, N + 1):\n        f, h = F0 + q, path(q)\n"),
    ("            TK.key(o, f, c, r)\n            o.scale = (size,) * 3\n", "            TK.key(o, f, c, r)\n            letak[i][q] = c.copy(), 1 if c.x > h.x else -1\n            o.scale = (size,) * 3\n"),
    ("    bersihkan(s, feat, [o for o, *_ in fly])\n", "    singkirkan(s, rig, feat, letak)\n    bersihkan(s, feat, [o for o, *_ in fly])\n"),
])
print("rapi7 ok")
