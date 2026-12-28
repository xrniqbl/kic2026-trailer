"""Gunung: lebih jauh, tebing bertekstur foto, tajuk hutan, dan pohon di lereng terdekat. Tempat bayangan diperbesar."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/nyata.py", [
    ("skala=.21, kosong=62., n=340, tegak=1.75", "skala=.24, kosong=84., n=318, tegak=1.6"),
    ('    der.inputs["Scale"].default_value, der.inputs["Detail"].default_value = .16, 10\n', '''    der.inputs["Scale"].default_value, der.inputs["Detail"].default_value = .16, 10
    mp, foto, tajuk, campur = (nt.new("ShaderNode" + k) for k in ("Mapping", "TexImage", "TexVoronoi", "Mix"))
    foto.image, foto.projection, foto.projection_blend = bpy.data.images.load(root + "/v5/dl/marble_cliff_03/diff.jpg", check_existing=True), "BOX", .3
    mp.inputs["Scale"].default_value = (.045,) * 3
    tajuk.inputs["Scale"].default_value, tajuk.inputs["Randomness"].default_value = .55, 1.
    campur.data_type, campur.blend_type, campur.inputs[0].default_value, campur.inputs[7].default_value = "RGBA", "MULTIPLY", 1., (.42, .46, .52, 1)
    l.new(geo.outputs["Position"], mp.inputs[0])
    l.new(mp.outputs[0], foto.inputs[0])
    l.new(foto.outputs[0], campur.inputs[6])
    l.new(campur.outputs[2], warna.inputs[6])
    l.new(geo.outputs["Position"], tajuk.inputs["Vector"])
'''),
    ('    l.new(der2.outputs[0], bump.inputs["Height"])\n', '''    tinggi = nt.new("ShaderNodeMix")                       # tebing: retakan batu; lereng landai: tajuk pohon membulat
    tinggi.data_type = "FLOAT"
    l.new(lereng.outputs[0], tinggi.inputs[0])
    l.new(der2.outputs[0], tinggi.inputs[2])
    balik = nt.new("ShaderNodeMath")
    balik.operation, balik.inputs[0].default_value = "SUBTRACT", 1.
    l.new(tajuk.outputs["Distance"], balik.inputs[1])
    l.new(balik.outputs[0], tinggi.inputs[3])
    l.new(tinggi.outputs[0], bump.inputs["Height"])
'''),
    ("    me.materials.append(mt)\n    return link(bpy.data.objects.new(\"gunung\", me))\n", '''    me.materials.append(mt)
    pohon = pindai(root, "shrub_04", "LOD2")
    N = np.empty(len(co) * 3, "f4")
    me.vertices.foreach_get("normal", N)
    N, R = N.reshape(-1, 3), R.ravel()
    pilih = np.flatnonzero((R > kosong + 6) & (R < 230) & (N[:, 2] > .50) & (co[:, 2] > -2))
    pilih = r.choice(pilih, min(1500, len(pilih)), False, p=(1 / R[pilih] ** 2) / (1 / R[pilih] ** 2).sum())
    for j in pilih:
        x, y, z = co[j]
        taruh("pohon", pohon[int(r.integers(len(pohon)))], (x + r.uniform(-1.8, 1.8), y + r.uniform(-1.8, 1.8), z - .9), r.uniform(0, 6.3), float(r.uniform(11, 23))).visible_shadow = False
    return link(bpy.data.objects.new("gunung", me))
'''),
])
edit("v5/scripts/kertas.py", [("    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 3, 8", "    s.eevee.shadow_pool_size = \"1024\"\n    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 3, 8")])
print("rapi11 ok")
