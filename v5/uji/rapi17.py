"""Bulan di belakang semua gunung, gunung lama di intro dibuang, udara jauh lebih gelap, dan rambut penonton tidak oranye."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/nyata.py", [
    ("KABUT = (.060, .105, .215)", "KABUT = (.030, .056, .118)"),
    ("def gunung(root, pusat, skala=.24,", "def gunung(root, pusat, arah_bulan, skala=.24,"),
    ("    co = np.dstack([X + pusat[0]", '''    # puncak dibatasi menurut sudut pandang dari pelataran, dan paling rendah di arah bulan supaya bulan tidak tertutup
    beda = np.abs(np.angle(np.exp(1j * (np.arctan2(Y, X) - math.atan2(arah_bulan[1], arah_bulan[0])))))
    batas = np.radians(8 + 11 * np.clip((beda - .25) / .6, 0, 1))
    puncak = np.maximum(R, 1) * np.tan(batas)
    Z = Z / (1 + (np.maximum(Z, 0) / puncak) ** 4) ** .25
    co = np.dstack([X + pusat[0]'''),
    ('udara.inputs["To Max"].default_value = 30, 620, .93', 'udara.inputs["To Max"].default_value = 30, 900, .88'),
])
edit("v5/scripts/reruntuhan.py", [
    ("    nyata.gunung(root, (0, mid))\n    nyata.bulan(root, bulan, 7.5, (0, mid, 1.5))\n", '''    arah = bulan - V((0, mid, 0))
    nyata.gunung(root, (0, mid), arah)
    nyata.bulan(root, V((0, mid, 0)) + arah * 14, 7.5 * 14, (0, mid, 1.5))      # lebih jauh dari gunung terjauh
'''),
])
s = open("v5/scripts/intro.py", encoding="utf8").read()
i, j = s.index("    near, mid = (.010"), s.index("    RU.fog((0, 46, 5)")
s = s[:i] + s[j:]
open("v5/scripts/intro.py", "w", encoding="utf8", newline="\n").write(s)
for f in ("intro", "kotak", "kenangan", "tangkap"):
    p = f"v5/scripts/{f}.py"
    s = open(p, encoding="utf8").read()
    a = 'cam = K.link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))\n'
    assert s.count(a) == 1, (f, s.count(a))
    s = s.replace(a, a + "    cam.data.clip_end = 6000                       # bulan dan gunung terjauh ikut terlihat\n")
    open(p, "w", encoding="utf8", newline="\n").write(s)

REDUP = '''    for m in b.collections and bpy.data.materials:      # rambut hitam tetap hitam di bawah lampu hangat
        if m.name.startswith("helai"):
            for k in m.node_tree.nodes:
                if k.type == "VECT_MATH":
                    k.inputs[0].default_value = [x * .30 for x in k.inputs[0].default_value]
                elif k.type == "BSDF_PRINCIPLED":
                    k.inputs["Specular IOR Level"].default_value = .10
        elif any(x in m.name for x in ("short0", "long0", "bob0", "ponytail0")):
            for k in m.node_tree.nodes:
                if k.type == "HUE_SAT":
                    k.inputs["Value"].default_value = .14
'''
edit("v5/scripts/panggung.py", [("    C = list(b.collections)\n", REDUP + "    C = list(b.collections)\n")])
edit("v5/scripts/arena.py", [("    C = list(b.collections)\n", REDUP + "    C = list(b.collections)\n")])
print("rapi17 ok")
