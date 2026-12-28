def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8").write(s)
edit("v5/scripts/reruntuhan.py", [
("moon((36, far, 50), 19)", "moon((-15, far, 50), 18)"),
('lamp("SUN", (36, far, 50)', 'lamp("SUN", (-15, far, 50)'),
("strength=.55, w=260, h=120", "strength=.55, w=640, h=170"),
('gate(M).done("gapura", (0, mid + 1.0, 0), math.pi)', '''G = gate(M, 9.4)
    G.done("gapura", (0, y0 - 5.2, 0), math.pi)       # kamera melewatinya di awal adegan
    cu = bpy.data.curves.new("papan", "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = "HOK BANDUNG", .34, .015, "CENTER", "CENTER"
    cu.font = bpy.data.fonts.load(root + "/assets/fonts/Anton-400.ttf")
    cu.materials.append(plain("ukir", (.03, .02, .02), .6))
    o = link(bpy.data.objects.new("papan", cu))
    o.location, o.rotation_euler = (0, y0 - 5.2 + .225, 6.2 - .98), (math.pi / 2, 0, math.pi)'''),
])
edit("v5/scripts/tangkap.py", [
("Matrix((-x, -d, z)).transposed()", "Matrix((x, -d, z)).transposed()"),
('H[N - 1]["Hips"].y - 24', 'H[N - 1]["Hips"].y - 36'),
("V((1.5, 6.6, -.30)).lerp", "V((.45, 6.6, -.30)).lerp"),
])
