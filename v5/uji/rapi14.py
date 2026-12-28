"""Penonton stage: pergelangan menyusul lengan bawah, dan ponsel berbadan hitam dengan layar yang merekam stage."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/orang.py", [
    ("    P = []\n    for f in range(LONG):\n        q, l = take((f + lead) * speed)\n", '''    P, lemas = [], {}
    for f in range(-20, LONG):                            # 20 frame awal hanya untuk menenangkan pergelangan, lalu dibuang
        q, l = take((f + lead) * speed)
'''),
    ('''                if name == "tepuk_atas":
                    tip = (tip + V((0, 0, .8))).normalized()
''', '''                if name == "tepuk_atas":
                    tip = (tip + V((0, 0, .8))).normalized()
                lemas[s] = lemas.get(s, tip).lerp(tip, .34).normalized()      # telapak menyusul lengan bawah, tidak kaku segaris
                tip = (tip + (lemas[s] - tip) * .85 + V((.05 * wave(f, ph[1]), .04 * wave(f, ph[2]), 0))).normalized()
'''),
    ("        P.append(p)\n    P = MO.smooth(P, lambda m: .9)\n", "        if f >= 0:\n            P.append(p)\n    P = MO.smooth(P, lambda m: .9)\n"),
    ('''    m = bpy.data.materials.get("layar")
    if not m:
        m = bpy.data.materials.new("layar")
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (.01, .01, .01, 1)
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (.55, .75, 1, 1), 2.5
    me = bpy.data.meshes.new("ponsel")
    w, h = .078, .038
    me.from_pydata([(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
''', '''    m, badan = bpy.data.materials.get("layar"), bpy.data.materials.get("badan ponsel")
    if not m:
        m, badan = bpy.data.materials.new("layar"), bpy.data.materials.new("badan ponsel")
        b, t = m.node_tree.nodes["Principled BSDF"], m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(f"{ROOT}/v5/aset/layar_ponsel.jpg", check_existing=True)
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.01, .01, .01, 1), .15
        m.node_tree.links.new(t.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 1.1
        b = badan.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.012, .012, .014, 1), .25
    me = bpy.data.meshes.new("ponsel")
    w, h, d = .078, .038, .004                             # layar menghadap pemegangnya (+Y), kamera ada di belakang penonton
    v = [(x, y, z) for y in (-d, d) for x, z in ((-w, -h), (w, -h), (w, h), (-w, h))]
    a, c = w - .004, h - .003
    v += [(x, d + .0004, z) for x, z in ((a, -c), (-a, -c), (-a, c), (a, c))]
    me.from_pydata(v, [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (8, 9, 10, 11)])
    me.materials.append(badan)
    me.materials.append(m)
    me.polygons[6].material_index = 1
    uv = me.uv_layers.new(name="uv")
    for k, x in zip(me.polygons[6].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[k].uv = x
'''),
])
print("rapi14 ok")
