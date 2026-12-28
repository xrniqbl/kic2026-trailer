"""Tidak ada potongan bangunan yang melayang, bulan terlihat di intro, dan arena memakai langit foto, jendela kota, serta aspal nyata."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/reruntuhan.py", [
    ("import bpy\nimport nyata\n", "import bpy\nimport numpy as np\nimport nyata\n"),
    ("        self.parts = {}\n", "        self.parts = {}\n        self.potong = []          # (bahan, titik awal, titik akhir, muka awal, muka akhir) tiap potongan\n"),
    ("        F += [tuple(i + k for i in q) for q in f]\n", '''        n = len(F)
        F += [tuple(i + k for i in q) for q in f]
        self.potong.append((mat, k, len(P), n, len(F)))

    def buang_melayang(self, celah=.17):
        """Buang potongan yang tidak tersambung ke tanah lewat potongan lain."""
        if len(self.potong) < 2:
            return 0
        K = np.array([[f(np.array(self.parts[m][0][a:b]), 0) for f in (np.min, np.max)] for m, a, b, _, _ in self.potong])
        lo, hi = K[:, 0] - celah, K[:, 1] + celah
        aman = K[:, 0, 2] < .6
        antre = list(np.flatnonzero(aman))
        while antre:
            i = antre.pop()
            baru = ~aman & (lo <= hi[i]).all(1) & (hi >= lo[i]).all(1)
            aman |= baru
            antre += list(np.flatnonzero(baru))
        hapus = {}
        for (m, _, _, c, d), ok in zip(self.potong, aman):
            if not ok:
                hapus.setdefault(m, set()).update(range(c, d))
        for m, q in hapus.items():
            self.parts[m][1][:] = [f for i, f in enumerate(self.parts[m][1]) if i not in q]
        return int((~aman).sum())
'''),
    ("        root = link(bpy.data.objects.new(name, None))\n        for mat", "        if name != \"puing\":\n            print(\"MELAYANG dibuang\", name, self.buang_melayang(), \"dari\", len(self.potong), flush=True)\n        root = link(bpy.data.objects.new(name, None))\n        for mat"),
    ("    A.parts = B.parts\n", "    A.parts, A.potong = B.parts, B.potong\n"),
    ('''    for mat, (v, f) in C.parts.items():
        A.add(mat, [(p[0] + (X[0] + X[1]) / 2, p[1], p[2]) for p in v], f)
''', '''    for mat, a, b, c, d in C.potong:
        v, f = C.parts[mat]
        A.add(mat, [(p[0] + (X[0] + X[1]) / 2, p[1], p[2]) for p in v[a:b]], [tuple(i - a for i in q) for q in f[c:d]])
'''),
])

edit("v5/scripts/nyata.py", [
    ("def langit(root, arah, terang=.30, isi=.11):", "def langit(root, arah, terang=.30, isi=.11, warna=(.36, .58, 1)):"),
    ("mx.inputs[7].default_value = 1, (.36, .58, 1, 1)", "mx.inputs[7].default_value = 1, (*warna, 1)"),
])

# kamera intro jauh di atas lembah, jadi bulannya diletakkan lebih rendah supaya masuk gambar
edit("v5/scripts/intro.py", [("    RU.fog((0, 46, 5)", '''    for o in [o for o in bpy.data.objects if o.name.startswith(("bulan", "pendar bulan"))]:
        bpy.data.objects.remove(o)
    import nyata
    nyata.bulan(root, (-420, -1900, 520), 95, (0, 40, 10))
    RU.fog((0, 46, 5)''')])

edit("v5/scripts/panggung.py", [("(0, (1, .55, .22))", "(0, (1, .80, .64))")])

edit("v5/scripts/arena.py", [
    ("    VN.world((.010, .020, .060), 1)\n", '''    import nyata
    nyata.langit(ROOT, V((-.5, -.6, .5)), .085, .05, (.62, .60, 1))      # awan memantulkan cahaya kota
'''),
    ("    mx.inputs[1].default_value = .55\n    l.new(r.outputs[0], mx.inputs[0])\n", '''    mx.inputs[1].default_value = 1.1
    fr, sp, ge, sg, ab, pilih = (n.new("ShaderNode" + k) for k in ("VectorMath", "SeparateXYZ", "NewGeometry", "SeparateXYZ", "Math", "Mix"))
    fr.operation, ab.operation, pilih.data_type = "FRACTION", "ABSOLUTE", "FLOAT"
    l.new(mp.outputs[0], fr.inputs[0])
    l.new(fr.outputs[0], sp.inputs[0])
    l.new(ge.outputs["Normal"], sg.inputs[0])
    l.new(sg.outputs["X"], ab.inputs[0])
    l.new(ab.outputs[0], pilih.inputs[0])
    l.new(sp.outputs["X"], pilih.inputs[2])
    l.new(sp.outputs["Y"], pilih.inputs[3])
    nyala = r.outputs[0]
    for sumber, setengah in ((pilih.outputs[0], .30), (sp.outputs["Z"], .27)):      # kaca dibatasi kusen dan lantai
        k, kali = n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
        k.operation, k.inputs[1].default_value, k.inputs[2].default_value, kali.operation = "COMPARE", .5, setengah, "MULTIPLY"
        l.new(sumber, k.inputs[0])
        l.new(k.outputs[0], kali.inputs[0])
        l.new(nyala, kali.inputs[1])
        nyala = kali.outputs[0]
    ramp = n.new("ShaderNodeValToRGB")                    # sebagian lampu kantor putih, sebagian hangat
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (1, .62, .30, 1), (.72, .86, 1, 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .80, .95
    l.new(w.outputs["Value"], ramp.inputs[0])
    l.new(ramp.outputs[0], p.inputs["Emission Color"])
    l.new(nyala, mx.inputs[0])
'''),
    ('''    k.new(r.outputs[0], wet.inputs["Roughness"])
''', '''    k.new(r.outputs[0], wet.inputs["Roughness"])
    mp = n.new("ShaderNodeMapping")                       # butiran aspal dari foto
    mp.inputs["Scale"].default_value = (.35,) * 3
    k.new(c.outputs["Object"], mp.inputs[0])
    A_ = {}
    for q in ("diff", "nor"):
        A_[q] = n.new("ShaderNodeTexImage")
        A_[q].image = bpy.data.images.load(f"{ROOT}/v5/dl/nyata/asphalt_02/{q}.jpg", check_existing=True)
        A_[q].projection, A_[q].projection_blend = "BOX", .2
        k.new(mp.outputs[0], A_[q].inputs[0])
    A_["nor"].image.colorspace_settings.name = "Non-Color"
    hs, nm = n.new("ShaderNodeHueSaturation"), n.new("ShaderNodeNormalMap")
    hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value, nm.inputs["Strength"].default_value = .6, .28, .45
    k.new(A_["diff"].outputs[0], hs.inputs["Color"])
    k.new(A_["nor"].outputs[0], nm.inputs["Color"])
    k.new(hs.outputs[0], wet.inputs["Base Color"])
    k.new(nm.outputs[0], wet.inputs["Normal"])
'''),
])
print("rapi18 ok")
