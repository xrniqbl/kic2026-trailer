def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8").write(s)
edit("v5/scripts/reruntuhan.py", [
("    moon((-13, far, 37), 11.5)\n", "    moon((36, far, 50), 19)\n"),
("    fog((0, (y0 + far) / 2, 14), (150, y0 - far + 30, 34), .020, (.62, .76, 1), 0, 9)\n",
 "    fog((0, (y0 + y1) / 2, 6), (90, y0 - y1 + 50, 16), .011, (.62, .76, 1), 0, 5)      # hanya di pelataran; gunung jauh memudar lewat warnanya\n"),
('lamp("SUN", (-13, far, 40)', 'lamp("SUN", (36, far, 50)'),
])
edit("v5/scripts/tangkap.py", [
("A_ = body + V((2.55 - .5 * ss(q, 0, 60), -3.0 + .7 * ss(q, 0, 60), -.32))",
 "A_ = body + V((1.5, 6.6, -.30)).lerp(V((-1.55, 2.75, -.12)), ss(q, 0, CATCH - 6))      # dari belakang, bulan dan balai di depan"),
('over = h["Head"] + V((.30, .62, .17))', 'over = h["Head"] + V((-.36, .70, .16))'),
("orbit = A_.lerp(over, k1) + V((.95, -.10, .05)) * math.sin(math.pi * k1)", "orbit = A_.lerp(over, k1)"),
('look = (h["Neck"] + V((-.10, 0, .02)))', 'look = (h["Neck"] + V((.10, -.60, .22)))'),
("cam.data.lens = 34 + 6 * k1 - 4 * k2", "cam.data.lens = 28 + 8 * k1 - 2 * k2"),
("    s.eevee.volumetric_end = 190\n", "    s.eevee.volumetric_end = 80\n    s.view_settings.exposure = .55\n"),
])
