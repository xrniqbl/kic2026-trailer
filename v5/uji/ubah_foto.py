def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)
def cut(p, a, b, new):
    s = open(p, encoding="utf8").read()
    assert s.count(a) == 1, (p, s.count(a), a[:80])
    i = s.index(a); j = s.index(b, i)
    open(p, "w", encoding="utf8", newline="\n").write(s[:i] + new + s[j:])
T = "v5/scripts/tangkap.py"
# foto yang menentukan letak tangan, bukan sebaliknya
cut(T, "    def target(q):\n", "    paper = []\n", '''    pg = list(rig["pegang"])
    hold0, e0, n0 = V(pg[:3]), V(pg[3:6]).normalized(), V(pg[6:]).normalized()
    basis = lambda e, n: Matrix((e, n, e.cross(n))).transposed()

    def target(q):
        """Titik jepit dan arah tangan supaya muka foto menghadap mata."""
        k, kaget = ss(q, CATCH + 7, CATCH + 38), MO.reach_curve(q, SEDOT - 1, SEDOT + 9)
        sh = H[q]["RightArm"]
        p = (sh + V((-.15, -.34, .22))).lerp(sh + V((.03, -.415, -.03)), k)
        p += V((.003 * math.sin(q * .083) * k, -.045 * kaget, .03 * math.sin(math.pi * k) + .004 * math.sin(q * .11) * k + .03 * kaget))
        n = V((.45, .86, .10)).lerp(V((.02, .90, .44)), k).normalized()
        e = V((.18, 0, 1)).lerp(V((.52, 0, .86)), k)
        e = (e - n * e.dot(n)).normalized()
        return p, basis(e, n) @ basis(e0, (n0 - e0 * n0.dot(e0)).normalized()).inverted()
''')
cut(T, '            p = h["RightHand"].lerp(target(q), r)', "            q0 = W[", '''            goal, R = target(q)
            p = h["RightHand"].lerp(goal - R @ (hold0 - sk.head["RightHand"]), r) + V((-.05, .02, .03)) * math.sin(math.pi * r)
            hand = R @ rest
''')
edit(T, [
    ("(-11 + 1.6 * math.sin(q * .13)) * dn", "(2 + 1.6 * math.sin(q * .13)) * dn"),
    ('sheet(files[PHOTO], .30, "kertas_utama")', 'sheet(files[PHOTO], .26, "kertas_utama")'),
    ("    h0 = .30\n", "    h0 = .26\n"),
    ("math.atan2(.50, 1.16)", "math.atan2(.74, .92)"),
    ("d0, d1 = off.to_2d().length, 1.26", "d0, d1 = off.to_2d().length, 1.18"),
    ("off.z * (1 - k1) + .07 * k1", "off.z * (1 - k1) + .20 * k1"),
    ("look = (h[\"Neck\"] + V((.10, -.60, .22))).lerp(hd.lerp(c, .52) + V((0, 0, -.01)), k1)", "look = (h[\"Neck\"] + V((.10, -.60, .22))).lerp(hd.lerp(c, .62) + V((0, 0, .03)), k1)"),
    ("    RU.world(root, y0, y1)\n", "    RU.world(root, y0, y1)\n    import kenangan as KN\n    mid = V((0, (y0 + y1) / 2, 0))\n    KN.around(RU, mid, mid.y - (y1 - 128) + 4)      # langit melingkar, karena kamera juga melihat ke samping\n"),
])
F = "v5/scripts/film5.py"
s = open(F, encoding="utf8").read()
s = s.replace('min(167, max(0, 24 + at(t, T_WALL)))', 'min(185, max(0, 30 + at(t, T_WALL)))').replace('scene5("tangkap", 24 + at(q), 168)', 'scene5("tangkap", 30 + at(q), 186)')
s = s.replace("24 gambar pertama dilewati supaya pas 6 detik", "30 gambar pertama dilewati supaya kertas menyedot tepat 0,9 detik sebelum arena")
s = s.replace("if t > T_VEN - 1.7:\n        swirl(t, T_VEN - 1.7, T_VEN,", "if t > T_VEN - .95:\n        swirl(t, T_VEN - .95, T_VEN,")
s = s.replace("T_VEN - 1.35 < t < T_VEN", "T_VEN - .92 < t < T_VEN").replace("ss(t, T_VEN - 1.35, T_VEN) ** 1.7", "ss(t, T_VEN - .92, T_VEN) ** 1.35")
s = s.replace("for a in (T_OPEN, T_VEN, T_DYA,", "for a in (T_OPEN, T_VEN - .92, T_VEN, T_DYA,")
open(F, "w", encoding="utf8", newline="\n").write(s)
print("film", s.count("T_VEN - .92"), s.count("186"))
