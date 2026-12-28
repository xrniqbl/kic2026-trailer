"""Foto terjepit di antara jempol dan jari tanpa menembus; kamera di sisi kanan supaya foto tidak lewat di belakang kepala."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline=chr(10)).write(s)


edit("v5/scripts/tangan.py", [
    ("    pegang=(((30, 22, 8), (33, 25, 10), (40, 34, 16), (46, 40, 20)), None))", "    pegang=(((36, 7, 3), (36, 7, 3), (35, 7, 3), (33, 7, 3)), None))"),
    ('        hold = Q[2].lerp(Q[3], .55) + n * .008\n        H["pegang"], goal = (hold, e, n), hold + n * .009\n',
     '        hold = Q[2].lerp(Q[3], .35) + n * H.get("kulit", .008)      # permukaan jari yang menyentuh kertas\n        H["pegang"], goal = (hold, e, n), hold + n * H.get("jempol", .010)\n'),
    ("def frame(d, side):", '''def rapatkan(rig, o, S):
    """Ukur permukaan jari pada pose memegang: kertas tepat di muka jari, jempol tepat di sisi lainnya, tanpa menembus."""
    H = HAND[S]
    g = {k.index: k.name for k in o.vertex_groups}
    ibu, lain = [], []
    for v in o.data.vertices:
        w = {g[q.group]: q.weight for q in v.groups}
        a = sum(x for n, x in w.items() if n.startswith(S + "_jempol"))
        b = sum(x for n, x in w.items() if n.startswith(S + "_") and "jempol" not in n)
        if a > .4:
            ibu.append(v.index)
        elif b > .4:
            lain.append(v.index)
    for _ in range(8):
        H["pose"]["pegang"] = solve(rig, S, "pegang")
        kunci(rig, S, {"pegang": 1})
        bpy.context.view_layer.update()
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = e.to_mesh()
        hold, d, n = H["pegang"]
        q = [me.vertices[i].co.copy() - hold for i in lain]
        t = [me.vertices[i].co.copy() - hold for i in ibu]
        e.to_mesh_clear()
        muka = max(p.dot(n) for p in q if -.024 < p.dot(d) < .06)       # titik jari paling menonjol di bidang kertas
        jempol = min([p.dot(n) for p in t if p.dot(d) > -.024] or [.0])
        if abs(muka + .0008) < .0004 and .0004 < jempol < .0022:
            break
        H["kulit"] = H.get("kulit", .008) + muka + .0008
        H["jempol"] = min(.030, H.get("jempol", .010) + (.0012 - jempol + muka + .0008) * .9)
    kunci(rig, S, {"santai": 1})
    print("RAPAT", S, "jari ke kertas %.1f mm, jempol ke kertas %.1f mm" % (-muka * 1000, jempol * 1000), flush=True)


def frame(d, side):'''),
    ('        HAND[S]["pose"] = {p: solve(rig, S, p) for p in POSE}\n', '        HAND[S]["pose"] = {p: solve(rig, S, p) for p in POSE}\n        rapatkan(rig, o, S)\n'),
])
s = open("v5/scripts/tangkap.py", encoding="utf8").read()
assert s.count("w * .5 - .034") == 2 and s.count("h0 * .5 - .022") == 2
s = s.replace("w * .5 - .034", "w * .5 - .016").replace("h0 * .5 - .022", "h0 * .5 - .013")
open("v5/scripts/tangkap.py", "w", encoding="utf8", newline=chr(10)).write(s)
edit("v5/scripts/tangkap.py", [
    ("math.atan2(off.y, off.x), math.atan2(.74, .92)", "math.atan2(off.y, off.x), math.atan2(.66, -.95)"),
    ("# memutar lewat belakang ke sisi kiri hero: wajah dari samping dan foto terlihat bersamaan, lalu kamera diam", "# maju di sisi kanan hero, sisi yang sama dengan tangannya, jadi foto tidak pernah lewat di belakang kepala; lalu kamera diam"),
])
print("jepit ok")
