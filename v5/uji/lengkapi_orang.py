f = "v5/uji/ubah_orang.py"
s = open(f, encoding="utf8").read()
i = s.index('cut("        for j in range(3):')
s = s[:i]
def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    s = s.replace(a, b)
r("speed, late, power, ph = r.uniform(.90, 1.04), r.uniform(-2.5, 2.5)", "speed, late, power, ph = min(r.uniform(.90, 1.04), (n - 3) / (LONG + 22)), r.uniform(-2.5, 2.5)")
r("7 * math.sin(f * .043 + ph)", "7 * math.sin(2 * math.pi * f / LONG + ph)")
r("V((.015 * math.sin(f * .05 + ph), 0, .02 * math.sin(f * .07)))", "V((.015 * math.sin(2 * math.pi * f / LONG + ph), 0, .02 * math.sin(4 * math.pi * f / LONG)))")
r(".010 * math.sin(f * .08 + ph)", ".010 * math.sin(4 * math.pi * f / LONG + ph)")
s += '''cut("        for j in range(3):\n", "        print(\\"ORANG\\", i,", """        for j in range(EACH):
            move = MOVES[(i * EACH + j + i // 3) % len(MOVES)]
            r2 = rig.copy()                              # rangka dan gerak sendiri; mesh dipakai bersama
            r2.data = rig.data
            r2.animation_data_clear()
            P2 = []
            for o in (BODY[move[3]], *parts[1:]):
                c = o.copy()
                c.parent = r2
                for m in c.modifiers:
                    if m.type == "ARMATURE":
                        m.object = r2
                P2.append(c)
            col = bpy.data.collections.new(f"org_{i}{j}_{move[0]}")
            sc.collection.children.link(col)
            for o in (r2, *P2):
                col.objects.link(o)
            bpy.context.view_layer.update()
            off = pose_clip(r2, move, i * 10 + j, axes)
            if move[0] == "ponsel":
                phone(r2, col)
            col.instance_offset = off
            keep.append(col)
        for o in (rig, *parts, *BODY.values()):
            bpy.data.objects.remove(o)
""")
r("sum(len(o.data.vertices) for o in parts), flush=True)", "[c.name for c in keep[-EACH:]], flush=True)")
r("o.location = ((k % 12 - 5.5) * .95, 1.6 * (k // 12), 0)", "o.location = ((k % 11 - 5) * 1.05, 2.4 * (k // 11), .75 * (k // 11))")
r("s.render.resolution_x, s.render.resolution_y = 1920, 620", "s.render.resolution_x, s.render.resolution_y = 1920, 1080")
r("    for f in (20, 25):\n", "    for f in (12, 60, 110):\n")
open(p, "w", encoding="utf8", newline="\n").write(s)
'''
open(f, "w", encoding="utf8", newline="\n").write(s)
g = "v5/scripts/gerak.py"
s = open(g, encoding="utf8").read()
r("        up = sk.rest[\"Hips\"].inverted() @ V((0, 0, SOLE - MO.ball_low(sk, P)))\n",
  "        for p in P:                      # wajah lurus sejak langkah pertama\n            PANDANG(sk, p, 0, 2 - TUNDUK, .97)\n        up = sk.rest[\"Hips\"].inverted() @ V((0, 0, SOLE - MO.ball_low(sk, P)))\n")
r("SOLE = M.J", "PANDANG = MO.gaze\nSOLE = M.J")
open(g, "w", encoding="utf8", newline="\n").write(s)
print("lengkap")
