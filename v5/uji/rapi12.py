"""Orang lebih nyata: rambut berhelai, jari rileks, tekstur lebih tajam, dan jalan dari rekaman orang yang berbeda-beda termasuk lengannya."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/orang.py", [
    ('BODY = {}                    #', '''HANDS.SHAPES["relaxed"] = ({2: (12, 20, 12), 3: (16, 25, 15), 4: (20, 29, 17), 5: (24, 32, 19)}, (4, 8, 10), .80)
BODY = {}                    #'''),
    ("def small(img, size=512):", "def small(img, size=1024):"),
    ("def person(i):\n", '''def helai(o, i, n=6500):
    """Ribuan helai rambut tipis di atas topi rambut o, mengalir dari ubun-ubun ke bawah. Tanpa ini kepala terlihat licin seperti botak."""
    import numpy as np
    me, r = o.data, np.random.default_rng(i)
    img = next(k.image for k in me.materials[0].node_tree.nodes if k.type == "TEX_IMAGE" and k.image)
    w, h = img.size
    A = np.array(img.pixels[:], "f4").reshape(h, w, 4)
    uv = me.uv_layers.active.data
    me.calc_loop_triangles()
    T = [(t.vertices[:], t.loops[:]) for t in me.loop_triangles]
    P = np.array([v.co[:] for v in me.vertices])
    a, b, c = (P[[t[0][k] for t in T]] for k in range(3))
    luas = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    pusat, atas = P.mean(0), P[:, 2].max()
    ubun = np.array([pusat[0], pusat[1] + .02, atas])
    panjang = .075 if WHO[i][6] in ("long01", "bob01", "ponytail01") else .034
    V_, F_, C_, asal = [], [], [], []
    for j in r.choice(len(T), n, p=luas / luas.sum()):
        k = r.dirichlet((1, 1, 1))
        u = sum(k[q] * np.array(uv[T[j][1][q]].uv[:]) for q in range(3))
        px = A[int(u[1] % 1 * (h - 1)), int(u[0] % 1 * (w - 1))]
        if px[3] < .5:
            continue
        p = k[0] * a[j] + k[1] * b[j] + k[2] * c[j]
        m = np.cross(b[j] - a[j], c[j] - a[j])
        m /= np.linalg.norm(m) + 1e-9
        if m @ (p - pusat) < 0:
            m = -m
        d = np.array([0, 0, -.8]) + (p - ubun) / (np.linalg.norm(p - ubun) + .02) + r.normal(0, .22, 3)
        d -= m * (d @ m)
        d /= np.linalg.norm(d) + 1e-9
        s, L, tebal = np.cross(d, m), panjang * r.uniform(.55, 1.25), r.uniform(.0007, .0013)
        naik, q0 = r.uniform(.002, .007), len(V_)
        for q in range(4):
            t = q / 3
            x = p - m * .002 + d * L * t + m * naik * np.sin(np.pi * min(1, t * .8 + .2)) + np.array([0, 0, -.25 * L * t * t])
            e = s * tebal * (1 - .85 * t)
            V_ += [x - e, x + e]
        F_ += [(q0 + 2 * q, q0 + 2 * q + 1, q0 + 2 * q + 3, q0 + 2 * q + 2) for q in range(3)]
        C_ += [r.uniform(.55, 1.5)] * 8
        asal += [T[j][0][int(np.argmax(k))]] * 8
    g = bpy.data.meshes.new(f"helai{i}")
    g.from_pydata([tuple(x) for x in V_], [], F_)
    g.polygons.foreach_set("use_smooth", [True] * len(F_))
    g.attributes.new("terang", "FLOAT", "POINT").data.foreach_set("value", C_)
    x = o.copy()
    x.data, x.name = g, f"helai{i}"
    while x.vertex_groups:
        x.vertex_groups.remove(x.vertex_groups[0])
    G = {q.index: x.vertex_groups.new(name=q.name) for q in o.vertex_groups}
    for k, v in enumerate(asal):
        for e in me.vertices[v].groups:
            if e.weight > .01:
                G[e.group].add([k], e.weight, "REPLACE")
    warna = np.clip(A[A[..., 3] > .6][:, :3].mean(0) * .55, .004, .10)
    m = bpy.data.materials.new(f"helai{i}")
    nt, l = m.node_tree.nodes, m.node_tree.links
    f, t, bs = nt.new("ShaderNodeVectorMath"), nt.new("ShaderNodeAttribute"), nt["Principled BSDF"]
    f.operation, f.inputs[0].default_value, t.attribute_name = "SCALE", tuple(warna), "terang"
    l.new(t.outputs["Fac"], f.inputs["Scale"])
    l.new(f.outputs[0], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value, bs.inputs["Specular IOR Level"].default_value = .42, .45
    g.materials.append(m)
    bpy.context.collection.objects.link(x)
    b = next(k for k in me.materials[0].node_tree.nodes if k.type == "BSDF_PRINCIPLED")      # topi rambut di bawahnya digelapkan
    q = b.inputs["Base Color"]
    hs = me.materials[0].node_tree.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Value"].default_value = .42
    if q.links:
        me.materials[0].node_tree.links.new(q.links[0].from_socket, hs.inputs["Color"])
        me.materials[0].node_tree.links.new(hs.outputs[0], q)
    return x


def person(i):
'''),
    ("    for b in (body, *BODY.values()):             # tangan tidak", "    parts.append(helai(parts[3], i))\n    for b in (body, *BODY.values()):             # tangan tidak"),
])

edit("v5/scripts/jalan.py", [
    ('CLIPS = ("07_01", "08_01")\n', '''# tiap orang memakai rekaman orang yang berbeda; dua gerak per orang
CLIPS = (("16_15", "07_01"), ("06_01", "02_01"), ("12_01", "16_31"), ("10_04", "05_01"), ("08_01", "16_47"), ("07_04", "16_15"), ("05_01", "06_01"), ("02_01", "08_04"))
'''),
    ('''    n = O.HB.retarget(rig, f"{O.ROOT}/v3/dl/mocap/{clip}.bvh", first=5)
''', '''    f = f"{O.ROOT}/v5/dl/mocap_jalan/{clip}.bvh"
    n = O.HB.retarget(rig, f if os.path.exists(f) else f"{O.ROOT}/v3/dl/mocap/{clip}.bvh", first=5)
'''),
    ("    late, power, wide = r.uniform(0, L), r.uniform(.75, 1.15), r.uniform(.07, .11)\n", "    late, buka, ph = r.uniform(0, L), r.uniform(2, 5), [r.uniform(0, 6) for _ in range(4)]\n"),
    ("        p = (q, l - D * ((f + late) / L))\n        O.MO.gaze(sk, p, turn * O.math.sin(f * .031 + seed), nod, .8)\n        arms(sk, p, axes, power, wide)\n", '''        p = (q, l)
        s = lambda a, k: O.math.sin(f * a + ph[k])
        sk.fk(p, {"Spine1": O.MO.rot("Z", 2.2 * s(.041, 0)) @ O.MO.rot("Y", 1.2 * s(.033, 1)),      # badan tidak pernah tepat sama tiap langkah
                  "LeftArm": O.MO.rot("Y", -buka - 1.5 * s(.052, 2)), "RightArm": O.MO.rot("Y", buka + 1.5 * s(.047, 3))})
        O.MO.gaze(sk, p, turn * s(.031, 0) + 3 * s(.083, 1), nod + 2 * s(.057, 2), .55)
'''),
    ("    P = O.MO.smooth(P, lambda m: .8)\n", '''    P = O.MO.smooth(P, lambda m: .6)
    print("TAPAK", clip, O.MO.lock_feet(sk, P), flush=True)
    P = [(q, l - D * ((f + late) / L)) for f, (q, l) in enumerate(P)]
'''),
    ("for j, clip in enumerate(CLIPS):", "for j, clip in enumerate(CLIPS[i]):"),
])
print("rapi12 ok")
