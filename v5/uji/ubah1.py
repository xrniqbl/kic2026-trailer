def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8").write(s)
edit("v5/scripts/kertas.py", [
('def light(name, color, strength):', '''def lantern_skin(name="kulit"):
    """Kertas lentera yang diterangi api dari dalam: kuning terang di bawah, jingga tua di atas."""
    m = bpy.data.materials.new(name)
    n, l, b = nodes(m)
    c, s, r, t, x = (n.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ValToRGB", "TexNoise", "Mix"))
    e = r.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0, (1, .50, .12, 1), 1, (.30, .030, .012, 1)
    for p, k in ((.22, (1, .30, .045, 1)), (.60, (.78, .11, .018, 1))):
        e.new(p).color = k
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = 3, 6
    x.data_type, x.blend_type = "RGBA", "MULTIPLY"
    x.inputs[0].default_value = .45
    l.new(c.outputs["Generated"], s.inputs[0])
    l.new(s.outputs["Z"], r.inputs[0])
    l.new(c.outputs["Object"], t.inputs["Vector"])
    l.new(r.outputs[0], x.inputs[6])
    l.new(t.outputs[0], x.inputs[7])
    l.new(x.outputs[2], b.inputs["Emission Color"])
    b.inputs["Base Color"].default_value, b.inputs["Emission Strength"].default_value = (.35, .09, .03, 1), 1.5
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .95, .05
    return m


def light(name, color, strength):'''),
('def cloud(shape, mats, loc, size, flip=1, step=.05):', 'def cloud(shape, mats, loc, size, flip=1, step=.05, edge=None):'),
('    for k, level in enumerate(shape):\n', '''    if edge:      # garis emas tipis di tepi luar awan
        for c in shape[0]:
            loop([(x * size * flip, 0, y * size) for x, y in c], .0065 * size, edge).parent = root
    for k, level in enumerate(shape):
'''),
('w = min(.80, .52 * asp) * h', 'w = min(.72, .50 * asp) * h'),
('''        me.from_pydata([(w / 2, y, z - ph / 2), (-w / 2, y, z - ph / 2), (-w / 2, y + .01, z + ph / 2), (w / 2, y + .01, z + ph / 2)], [], [(0, 1, 2, 3)])
        me.materials.append(m)
        uv = me.uv_layers.new(name="uv")
        for q, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            q.uv = c
        link(bpy.data.objects.new("foto", me)).parent = o
''', '''        U = 14
        me.from_pydata([(w / 2 - w * i / U, y + .3, z - ph / 2 + ph * j / U) for j in range(U + 1) for i in range(U + 1)], [],
                       [(j * (U + 1) + i, j * (U + 1) + i + 1, (j + 1) * (U + 1) + i + 1, (j + 1) * (U + 1) + i) for j in range(U) for i in range(U)])
        me.materials.append(m)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        uv = me.uv_layers.new(name="uv")
        for q, li in zip(uv.data, me.loops):
            q.uv = (li.vertex_index % (U + 1) / U, li.vertex_index // (U + 1) / U)
        p = link(bpy.data.objects.new("foto", me))
        p.parent = o
        d = p.modifiers.new("tempel", "SHRINKWRAP")      # foto mengikuti lengkung kertas lentera
        d.target, d.wrap_method, d.use_project_y, d.use_negative_direction, d.use_positive_direction = o, "PROJECT", True, True, False
        d.offset = .012 * h
'''),
])
edit("v5/scripts/lentera.py", [
('i * 1.7, -sx * .30))', 'i * 1.7, sx * .34))'),
('K.paper("kulit", (1, .56, .24), 1.15)', 'K.lantern_skin()'),
('((7.4, (.95, .45, .30), .30), (6.2, (1, .62, .34), .55), (5.0, (1, .84, .58), 1.6))', '((8.2, (.80, .20, .16), .30), (7.0, (.95, .36, .16), .55), (5.8, (1, .60, .24), 1.0), (4.6, (1, .80, .42), 1.7))'),
('location=(-2.5, far - 4 + i * .5, 8.2)', 'location=(-.6, far - 4 + i * .5, 6.4)'),
('loc, size, rnd.choice((-1, 1))), rnd', 'loc, size, rnd.choice((-1, 1)), edge=gold if g < 4 else None), rnd'),
('A.y + y, z), size), .003))', 'A.y + y, z), size, edge=gold), .003))'),
('    shapes = json.load(', '    gold = K.light("emas", (1, .50, .16), 1.6)\n    shapes = json.load('),
('G[0][0]], K.light("emas", (1, .58, .20), 1.8))', '''G[0][0]], gold)
    me = bpy.data.meshes.new("laut")                  # lembar dasar menutup kaki awan
    me.from_pydata([(-70, A.y + 12, -.62), (70, A.y + 12, -.62), (70, far - 5, -.62), (-70, far - 5, -.62)], [], [(0, 1, 2, 3)])
    me.materials.append(K.paper("laut", (.05, .06, .30), .10))
    K.link(bpy.data.objects.new("laut", me))
    star = K.light("bintang", (1, .85, .60), 3)
    for _ in range(130):
        bpy.ops.mesh.primitive_circle_add(vertices=8, fill_type="NGON", radius=rnd.uniform(.03, .11), location=(rnd.uniform(-34, 34), far - 5.5, rnd.uniform(6, 26)), rotation=(math.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(star)'''),
('-1.15 + rnd.uniform(-.25, .25))', '-1.30 + rnd.uniform(-.30, .30))'),
('near, mid, end = ((.010, .020, .13), (.40, .62, .92)), ((.09, .06, .30), (.80, .55, .78)), ((.55, .22, .32), (1, .78, .60))',
 'near, mid, end = ((.006, .016, .11), (.10, .42, .78)), ((.07, .03, .26), (.70, .26, .58)), ((.45, .10, .20), (1, .52, .30))'),
('(1, .62, .40), 3.4, .12, .5)', '(1, .50, .24), 4.6, .12, .5)'),
('(.42, .50, 1), 1.0, .5)', '(.36, .46, 1), .55, .5)'),
('.010, (.95, .70, .78))', '.013, (1, .62, .60))'),
('(.10, .09, .30, 1), .75', '(.09, .08, .30, 1), .55'),
('"QUATERNION", 32', '"QUATERNION", 38'),
('V((1.25 - u, 5.3 - .7 * u, .05 + .45 * u)), h + V((-.25 + .2 * u, -3, .62))', 'V((1.35 - 1.05 * u, 5.9 - .8 * u, -.15 + .40 * u)), h + V((-.20 + .15 * u, -3, .60))'),
])
