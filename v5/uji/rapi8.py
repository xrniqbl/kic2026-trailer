"""Panji arena memakai desain stage, gambar lebih tajam di arena, stage, dan penggabung."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/arena.py", [
    ('''    cloth = [A.mat("panji biru", (.012, .05, .22), 0, .7), A.mat("panji ungu", (.12, .015, .16), 0, .7)]
    pole, white = A.mat("tiang panji", (.25, .25, .28), .9, .3), VN.glow("tulisan panji", (1, .92, .80), 1.3)
    font, out = ROOT + "/assets/fonts/Anton-400.ttf", []
''', '''    cloth = []
    for i in (0, 1):                                  # kain bergambar desain stage KIC, menyala tipis seperti kain berlampu belakang
        m = A.mat(f"panji kic{i}", (1, 1, 1), 0, .75)
        n, l = m.node_tree.nodes, m.node_tree.links
        t = n.new("ShaderNodeTexImage")
        t.image, t.extension = bpy.data.images.load(f"{ROOT}/v5/aset/panji/kic{i}.png", check_existing=True), "EXTEND"
        b = n["Principled BSDF"]
        l.new(t.outputs[0], b.inputs["Base Color"])
        l.new(t.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = .38
        cloth.append(m)
    pole, out = A.mat("tiang panji", (.25, .25, .28), .9, .3), []
'''),
    ("        me.materials.append(cloth[(i // 2) % 2])\n", '''        me.materials.append(cloth[(i // 2) % 2])
        uv = me.uv_layers.new(name="uv")
        for q, p in zip(uv.data, me.loops):
            q.uv = (p.vertex_index % (U + 1) / U, p.vertex_index // (U + 1) / W)
'''),
    ('''        t = VN.text("KIC", font, .58, (x, y - .11, 3.45), white, .004)
        t2 = VN.text("2026", font, .40, (x, y - .11, 2.90), white, .004)
        out.append((me, base, i * 1.7, (t, t2), (x, y)))
''', "        out.append((me, base, i * 1.7))\n"),
    ("        for me, base, ph, texts, (x, y) in out:\n", "        for me, base, ph in out:\n"),
    ('''            for t, z in zip(texts, (3.45, 2.90)):
                k = .55 * (1 - .25 * (z - 1) / 3.5)
                t.location.y = y - .13 + .09 * k * math.sin(f * .16 + ph + z * 1.3)
''', ""),
    ("(V((0, FRONT, 2)) - cam.location).length * .7), 4.\n", "(V((0, FRONT, 2)) - cam.location).length * .7), 11.\n"),
])
edit("v5/scripts/panggung.py", [("(cam.location - t).length, 2.2\n", "(cam.location - t).length, 5.6\n")])
edit("v5/scripts/film5.py", [
    ('scene5("arena", at(q), 144, 1.10 + .12 * k)', 'scene5("arena", at(q), 144, 1.10 + .12 * k, 1 + .012 * k)'),
    ('252, 1.06 + .08 * kick(t, 5), 1.012 + .014 * kick(t, 7))', '252, 1.06 + .08 * kick(t, 5), 1 + .010 * kick(t, 7))'),
    ('scene3d("desk", q, 108, 1.01, 1.15)', 'scene5("lorong", at(q), 108, 1.15)'),
    ('scene3d("prize", q, 108, 1.01, .80)', 'scene3d("prize", q, 108, 1., .80)'),
    ("chroma=.0022 + .012 * min(1, suck) + .008 * hit", "chroma=.0002 + .012 * min(1, suck) + .004 * hit"),
    ("bloom=.95,", "bloom=.70,"),
    ("t*60.)-.5)*.030", "t*60.)-.5)*.014"),
])
print("rapi8 ok")
