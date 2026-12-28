def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8").write(s)
edit("v5/scripts/intro.py", [
('def main():\n', '''def mist(y, z, w, h, power, seed):
    """Selembar kabut: tepinya hilang perlahan, bentuknya dari derau, jadi kaki gunung melebur."""
    m = bpy.data.materials.new("lapis kabut")
    m.surface_render_method = "BLENDED"
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    c, mp, t, r, s, g, a, b, e, tr, mx, out = (n.new("ShaderNode" + k) for k in (
        "TexCoord", "Mapping", "TexNoise", "MapRange", "SeparateXYZ", "ValToRGB", "Math", "Math", "Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
    mp.inputs["Scale"].default_value, mp.inputs["Location"].default_value = (w / 26, 1, h / 9), (seed * 3.7, 0, seed)
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Distortion"].default_value = 1.5, 6, .5
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = .32, .66
    k = g.color_ramp.elements
    k[0].position, k[0].color, k[1].position, k[1].color = 0, (0, 0, 0, 1), 1, (0, 0, 0, 1)
    k.new(.28).color = (1, 1, 1, 1)
    k.new(.45).color = (.7, .7, .7, 1)
    a.operation = b.operation = "MULTIPLY"
    b.inputs[1].default_value = power
    e.inputs[0].default_value, e.inputs[1].default_value = (.16, .27, .50, 1), .62
    l.new(c.outputs["Generated"], mp.inputs[0])
    l.new(mp.outputs[0], t.inputs["Vector"])
    l.new(t.outputs[0], r.inputs["Value"])
    l.new(c.outputs["Generated"], s.inputs[0])
    l.new(s.outputs["Z"], g.inputs[0])
    l.new(r.outputs[0], a.inputs[0])
    l.new(g.outputs[0], a.inputs[1])
    l.new(a.outputs[0], b.inputs[0])
    l.new(b.outputs[0], mx.inputs[0])
    l.new(tr.outputs[0], mx.inputs[1])
    l.new(e.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs[0])
    me = bpy.data.meshes.new("lapis kabut")
    me.from_pydata([(-w / 2, y, z), (w / 2, y, z), (w / 2, y, z + h), (-w / 2, y, z + h)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    o = K.link(bpy.data.objects.new("lapis kabut", me))
    o.visible_shadow = False
    return o


def pines(root):
    """Pinus asli Poly Haven di lereng dan di antara bangunan."""
    sys.path[:0] = [os.path.join(root, "v3", "scripts"), os.path.join(root, "blender")]
    import forest
    src = [o for o in forest.fetch(root, "pine_tree_01", ("pine_tree_01_LOD1",))[0] if o.type == "MESH"]
    r = random.Random(12)
    spots = [(-15, -8), (-17, -20), (16.5, -14), (18, -26), (-14.5, 4), (15, 5), (-21, -2), (22, -6), (-19, -33), (20, -36), (-25, -14), (26, -18), (-23, 10), (21, 13), (-12.5, 12), (13.5, 15), (-28, 2), (29, 4)]
    for x, y in spots:
        o = K.link(bpy.data.objects.new("pinus", r.choice(src).data))
        z = max(0, abs(x) - 11) * .10
        k = r.uniform(.45, .85)
        o.location, o.scale, o.rotation_euler = (x + r.uniform(-1, 1), y, z - .2), (k,) * 3, (r.uniform(-.05, .05), r.uniform(-.05, .05), r.uniform(0, 6))
    print("PINUS", [(o.name, [round(v, 1) for v in o.dimensions]) for o in src])


def main():
'''),
('RU.plain("lembah", (.012, .024, .055), .95)', 'RU.plain("lembah", (.030, .058, .125), 1., 0, .55)'),
('    # burung melintas', '''    pines(root)
    sheets = [mist(*k) for k in ((58, -3, 150, 11, .55, 1), (40, -3, 140, 9, .60, 2), (24, -2.5, 130, 6, .50, 3), (9, -2, 90, 3.6, .38, 4),
                                 (Y1 - 20, -4, 220, 13, .80, 5), (Y1 - 38, -4, 260, 19, .75, 6), (Y1 - 60, -4, 320, 26, .65, 7), (Y1 - 88, -4, 380, 32, .55, 8))]
    # burung melintas'''),
('        for o, c, ph in birds:\n', '''        for i, o in enumerate(sheets):
            o.location.x = (.05 if i % 2 else -.04) * q
            o.keyframe_insert("location", frame=q + 10)
        for o, c, ph in birds:
'''),
])
