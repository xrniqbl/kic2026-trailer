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

edit("v5/scripts/musashi.py", [
    ("k = ss(p.z - (1.492 + .52 * (p.y + .085)), -.014, .004)", "k = ss(p.z - (1.458 + .75 * (p.y + .055)), -.010, .006)"),
    ('ladder(p.z, [("Neck", 1.485), ("Neck1", 9)])', 'ladder(p.z, [("Neck", 1.47), ("Neck1", 9)])'),
])
edit("v5/scripts/kenangan.py", [("return a / t, 4 - .06 * b / t", "return a / t, 2 - .04 * b / t")])
edit("v5/scripts/gerak.py", [
    ("    adapt(I.TOTAL)\n", '''    adapt(I.TOTAL)
    pandang = MO.gaze
    # berjalan: lurus ke depan; di depan kotak: menunduk secukupnya ke tutup kotak
    MO.gaze = lambda sk, p, yaw, down, k: pandang(sk, p, yaw, max(1.5, down - 5.5) if down > 0 else down, min(1, k * 1.12))
'''),
])
T = "v5/scripts/tangkap.py"
edit(T, [
    ("F0, N = 60, 168\n", "F0, N = 60, 186\nSEDOT = 152                # kertas mulai menyedot; di antara CATCH + 38 dan SEDOT hero diam memandang foto\n"),
    ("        near = V((-.27, -.40, .0)) + h ", "        near = V((-.25, -.36, -.13)) + h "),
    ("        k = ss(q, CATCH + 12, CATCH + 44)\n        return up.lerp(near, k) + V((0, 0, .02 * math.sin(math.pi * k)))\n",
     '''        k = ss(q, CATCH + 7, CATCH + 38)
        napas = .004 * math.sin(q * .11) * k                # tangan orang tidak pernah benar-benar diam
        kaget = MO.reach_curve(q, SEDOT - 1, SEDOT + 9)     # kertas menarik tangannya ke depan
        return up.lerp(near, k) + V((.003 * math.sin(q * .083) * k, -.075 * kaget, .02 * math.sin(math.pi * k) + napas + .035 * kaget))
'''),
    ("ss(q, CATCH + 14, CATCH + 46)\n", "ss(q, CATCH + 6, CATCH + 34)\n        kaget = MO.reach_curve(q, SEDOT, SEDOT + 8)\n"),
    ('{"Spine": MO.rot("X", 2 * r + 2 * dn), ', '{"Spine": MO.rot("X", 2 * r + 3 * dn - 7 * kaget), '),
    ("-34 * lk * (1 - dn) - 7 * dn, -9 * lk * (1 - dn) + 19 * dn, .92 * max(lk, dn))",
     "-30 * lk * (1 - dn) + (-11 + 1.6 * math.sin(q * .13)) * dn, (-7 * lk + 2) * (1 - dn) + (17 + 1.2 * math.sin(q * .09)) * dn * (1 - .45 * kaget), .97)"),
])
cut(T, "        A_ = body + V(", "        z = (pos - look).normalized()\n", '''        A_ = body + V((.45, 6.6, -.30)).lerp(V((-1.55, 2.75, -.12)), ss(q, 0, CATCH - 6))      # dari belakang, bulan dan balai di depan
        hd = H[min(N + 5, max(p, CATCH + 40))]["Head"].lerp(h["Head"], .15) if q > CATCH + 40 else h["Head"]
        if q > SEDOT - 4:
            hd = H[SEDOT - 4]["Head"]                      # kamera tidak ikut terdorong saat tersedot
        k1 = ss(q, CATCH - 6, CATCH + 36)
        # memutar lewat belakang ke sisi kiri hero: wajah dari samping dan foto terlihat bersamaan, lalu kamera diam
        off = A_ - hd
        a0, a1 = math.atan2(off.y, off.x), math.atan2(.50, 1.16)
        d0, d1 = off.to_2d().length, 1.26
        an, ds = a0 + (a1 - a0) * k1, d0 + (d1 - d0) * k1
        pos = hd + V((math.cos(an) * ds, math.sin(an) * ds, off.z * (1 - k1) + .07 * k1))
        pos += V((math.sin(q * .047), math.sin(q * .061 + 1), math.sin(q * .053 + 2))) * .006 * k1
        c = held(min(p, SEDOT - 4))[0]
        look = (h["Neck"] + V((.10, -.60, .22))).lerp(hd.lerp(c, .52) + V((0, 0, -.01)), k1)
''')
edit(T, [
    ("        up = V((0, 0, 1)).lerp(r.to_matrix() @ V((0, 0, 1)), k2)\n        x = up.cross(z)", "        x = V((0, 0, 1)).cross(z)"),
    ("cam.data.lens = 28 + 8 * k1 - 2 * k2", "cam.data.lens = 28 + 10 * k1"),
    ("cam.data.dof.aperture_fstop = 1.8 + 2.2 * k2", "cam.data.dof.aperture_fstop = 1.8 + 3.2 * k1"),
])
s = open(T, encoding="utf8").read()
i = s.index("        flat = ss(q, CATCH + 34, CATCH + 58)\n")
s = s[:i] + "        flat = ss(q, CATCH + 14, CATCH + 40)\n        getar = ss(q, SEDOT - 5, SEDOT + 6)                  # kertas bergetar dan melengkung saat mulai menyedot\n" + s[i:].split("\n", 1)[1]
a = "+ .03 * flat,\n"
assert s.count(a) == 1
s = s.replace(a, "+ (.03 + .012 * math.sin(q * .17)) * flat + getar * (.16 + .10 * math.sin(q * 1.9)),\n")
a = "* (1 - flat), lipat="
assert s.count(a) == 1
s = s.replace(a, "* (1 - flat) + .14 * getar * math.sin(q * 1.5), lipat=")
# foto menyala saat menyedot
a = "    # cahaya untuk tokoh: tepi biru dari bulan"
assert s.count(a) == 1
s = s.replace(a, '''    e = next(x for x in main_sheet.data.materials[0].node_tree.nodes if x.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
    nyala = RU.lamp("AREA", (0, 0, 0), (0, 0, 1), (.72, .80, 1), 0, .3)
    nyala.rotation_mode = "QUATERNION"
    for q in range(CATCH, N + 5):
        k = ss(q, SEDOT - 5, SEDOT + 14)
        e.default_value = .30 + 2.6 * k ** 1.5
        e.keyframe_insert("default_value", frame=F0 + q)
        c, r = held(q)
        n = r.to_matrix() @ V((0, -1, 0))
        nyala.data.energy = 26 * k
        nyala.data.keyframe_insert("energy", frame=F0 + q)
        key(nyala, F0 + q, c + n * .02, n.to_track_quat("-Z", "Y"))
''' + a)
open(T, "w", encoding="utf8", newline="\n").write(s)
print("lihat ok", s.count("k2"))
