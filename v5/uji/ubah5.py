def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8").write(s)
edit("v5/scripts/reruntuhan.py", [
("(92, 46, (.070, .130, .250))", "(92, 31, (.070, .130, .250))"),
("moon((-15, far, 50), 18)", "moon((-15, far, 57), 18)"),
('lamp("SUN", (-15, far, 50)', 'lamp("SUN", (-15, far, 57)'),
])
edit("v5/scripts/tangkap.py", [
("        q.uv = (c.x / w + .5, c.z / h + .5)\n", """        q.uv = (c.x / w + .5, c.z / h + .5)
    logo = bpy.data.images.load(os.path.join(os.path.dirname(path), "..", "logo", "hokbdg_white.png"), check_existing=True)
    lh = .72 * h
    uv2 = me.uv_layers.new(name="belakang")      # dicerminkan supaya terbaca benar dari sisi belakang
    for q, l in zip(uv2.data, me.loops):
        c = me.vertices[l.vertex_index].co
        q.uv = (.5 - c.x / (lh * logo.size[0] / logo.size[1]), c.z / lh + .5)
"""),
("    l.new(back.outputs[0], mix.inputs[7])\n", """    u1, u2, lg, bk = n.new("ShaderNodeUVMap"), n.new("ShaderNodeUVMap"), n.new("ShaderNodeTexImage"), n.new("ShaderNodeMix")
    u1.uv_map, u2.uv_map, lg.image, lg.extension, bk.data_type = "uv", "belakang", logo, "CLIP", "RGBA"
    bk.inputs[7].default_value = (.030, .085, .30, 1)
    l.new(u1.outputs[0], t.inputs[0])
    l.new(u2.outputs[0], lg.inputs[0])
    l.new(lg.outputs["Alpha"], bk.inputs[0])
    l.new(back.outputs[0], bk.inputs[6])
    l.new(bk.outputs[2], mix.inputs[7])
"""),
])
