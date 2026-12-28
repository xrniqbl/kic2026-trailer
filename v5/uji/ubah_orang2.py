"""Penonton: lengan dari rekaman orang asli, telapak terbuka atau mengepal dengan benar. Sengaja tanpa garis miring terbalik."""
p = "v5/scripts/orang.py"
s = open(p, encoding="utf8").read()


def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:90])
    s = s.replace(a, b)


def cut(a, b, new):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    i = s.index(a)
    j = s.index(b, i)
    s = s[:i] + new + s[j:]


r('MOVES = ("tinju", "tepuk", "lambai", "ponsel", "lompat")', '''# gerak: (nama, rekaman CMU, frame awal, bentuk tangan). Lengan dan badan diambil utuh dari rekaman orang asli.
MOVES = (("dua_a", "15_05", 3785, "lepas"), ("kanan_a", "15_11", 965, "lepas"), ("ponsel", "77_02", 5, "grip"), ("dua_b", "13_27", 185, "kepal"),
         ("kanan_b", "13_28", 1805, "kepal"), ("tepuk", "77_02", 5, "lepas"), ("dua_c", "120_04", 3485, "lepas"), ("kanan_c", "15_05", 9665, "kepal"),
         ("dua_d", "56_02", 2465, "kepal"), ("dua_e", "13_29", 1445, "kepal"), ("kanan_d", "13_26", 545, "lepas"))
EACH = 4                     # gerak berbeda per orang
HANDS.SHAPES["kepal"] = ({2: (68, 88, 48), 3: (72, 92, 50), 4: (76, 92, 50), 5: (78, 90, 48)}, (26, 34, 40), .95)
HANDS.SHAPES["lepas"] = ({2: (6, 12, 7), 3: (8, 14, 8), 4: (11, 17, 10), 5: (15, 21, 12)}, (0, 6, 8), .55)
BODY = {}                    # bentuk tangan -> badan orang yang sedang dibuat''')
r('    HANDS.curl(body, f"{ROOT}/v3/blender_user', '    made = HANDS.curl(body, f"{ROOT}/v3/blender_user')
r('    for o in parts:           # bekukan', '''    import numpy as np
    base = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", base)
    BODY.clear()
    for k in ("kepal", "lepas", "grip"):
        b = body.copy()
        b.data = body.data.copy()
        b.data.vertices.foreach_set("co", made[k + "_L"].ravel() + made[k + "_R"].ravel() - base)
        bpy.context.collection.objects.link(b)
        BODY[k] = b
    for o in (*parts, *BODY.values()):           # bekukan''')
cut('    d = body.modifiers.new("ringan", "DECIMATE")', '        o.data.polygons.foreach_set("use_smooth"', '''    for b in (body, *BODY.values()):             # tangan tidak ikut disederhanakan
        hand = {q.index for q in b.vertex_groups if "Hand" in q.name or "Finger" in q.name or "Thumb" in q.name}
        w = [1 - min(1, sum(e.weight for e in v.groups if e.group in hand)) for v in b.data.vertices]
        g = b.vertex_groups.new(name="kecuali_tangan")
        for k, x in enumerate(w):
            g.add([k], x, "REPLACE")
        d = b.modifiers.new("ringan", "DECIMATE")
        d.ratio, d.vertex_group, d.vertex_group_factor = .5, "kecuali_tangan", 4
        with bpy.context.temp_override(object=b, active_object=b):
            bpy.ops.object.modifier_apply(modifier="ringan")
    for o in (*parts, *BODY.values()):
''')
cut("def pose_clip(rig, move, seed, axes):", "def phone(rig, col):", '''def trim(clip, start):
    """Potong rekaman menjadi bagian yang dipakai saja, supaya cepat dibaca."""
    out, nl = f"{ROOT}/v5/dl/potongan_{clip}_{start}.bvh", chr(10)
    if not os.path.exists(out):
        f = next(x for d in ("v5/dl/mocap", "v5/dl/mocap_sorak", "v3/dl/mocap2") for x in [f"{ROOT}/{d}/{clip}.bvh"] if os.path.exists(x))
        L = open(f, errors="ignore").read().splitlines()
        i = next(k for k, x in enumerate(L) if x.startswith("Frames:"))
        body = [x for x in L[i + 2:][start:start + (LONG + 40) * 5 + 10] if x.strip()]
        open(out, "w", newline=nl).write(nl.join(L[:i] + [f"Frames: {len(body)}", L[i + 1]] + body) + nl)
    return out


def pose_clip(rig, move, seed, axes):
    """Badan dan lengan dari rekaman; pandangan ke stage, badan sedikit memantul di ketukan. Tepuk dan ponsel memakai tangan yang diarahkan."""
    name, clip, start, _ = move
    r = random.Random(seed)
    sk = MO.Skel(rig)
    n = HB.retarget(rig, trim(clip, start), first=1, heading="face")
    src = MO.grab(rig, n)
    lead = 22                                             # ujung dilebur ke bagian sebelum awal, jadi putarannya tidak terlihat
    speed = min(r.uniform(.90, 1.04), (n - 3) / (LONG + lead))
    late, power, ph = r.uniform(-2.5, 2.5), r.uniform(.8, 1.15), r.uniform(0, 6.28)

    def take(x):
        i, w = min(n - 2, int(x)), min(1, x - int(x))
        a, b = src[i], src[i + 1]
        return {m: a[0][m].slerp(b[0][m] if a[0][m].dot(b[0][m]) >= 0 else -b[0][m], w) for m in a[0]}, a[1].lerp(b[1], w)
    P = []
    for f in range(LONG):
        q, l = take((f + lead) * speed)
        w = MO.ss((f - (LONG - lead)) / lead)
        if w > 0:
            q2, l2 = take((f - (LONG - lead)) * speed)
            q, l = {m: q[m].slerp(q2[m] if q[m].dot(q2[m]) >= 0 else -q2[m], w) for m in q}, l.lerp(l2, w)
        for m in q:                                       # bentuk jari sudah ada di mesh
            if "Finger" in m or "Thumb" in m:
                q[m].identity()
        p = (q, l)
        x = (f + late) / BEAT
        beat = .5 - .5 * math.cos(2 * math.pi * x)
        ankles = {s: sk.fk(p)[1][s + "Foot"].copy() for s in ("Left", "Right")}
        p = (p[0], p[1] + sk.rest["Hips"].inverted() @ V((0, 0, -.022 * power * beat)))
        MO.gaze(sk, p, 7 * math.sin(2 * math.pi * f / LONG + ph), -7 + 4 * beat, .7)
        for s in ("Left", "Right"):
            sk.leg(p, s, ankles[s])
        N = sk.fk(p)[1]["Neck"]
        T = {}
        if name == "tepuk":                               # telapak bertemu di depan dada; satu tangan sedikit lebih tinggi
            gap = .022 + .15 * power * abs(math.sin(math.pi * x)) ** .8
            sway = V((.015 * math.sin(2 * math.pi * f / LONG + ph), 0, .02 * math.sin(4 * math.pi * f / LONG)))
            for s, sx in (("Left", 1), ("Right", -1)):
                T[s] = (V((sx * gap, -.27, -.10 - sx * .018)) + sway, (-sx * .16, -.62, .76), (-sx, -.12, .05), (sx * .55, .30, -1))
        elif name == "ponsel":
            for s, sx in (("Left", 1), ("Right", -1)):
                T[s] = (V((sx * .088, -.34, .10 + .010 * math.sin(4 * math.pi * f / LONG + ph))), (-sx * .50, -.30, .80), (-sx * .6, .8, 0), (sx * .6, .2, -1))
        for s, (o, d, th, pole) in T.items():
            HANDS.AXES.update(axes)
            sk.arm(p, s, N + o, HANDS.orient(s, sk.rest[s + "Hand"], V(d), V(th)), V(pole))
        P.append(p)
    P = MO.smooth(P, lambda m: .8)
    rig.animation_data_clear()
    last = {}
    for f, (q, l) in enumerate(P):
        for pb in rig.pose.bones:
            v = q[pb.name].copy()
            if pb.name in last and last[pb.name].dot(v) < 0:
                v.negate()
            last[pb.name] = v
            pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", v
            pb.keyframe_insert("rotation_quaternion", frame=f + 1)
        rig.pose.bones["Hips"].location = l
        rig.pose.bones["Hips"].keyframe_insert("location", frame=f + 1)
    bpy.context.scene.frame_set(1)
    h = (rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation
    low = min(sk.fk(P[f])[1][s + "ToeBase"].z for f in range(0, LONG, 6) for s in ("Left", "Right"))
    return V((h.x, h.y, low - .02))


''')
cut("        for j in range(3):", '        print("ORANG", i,', '''        for j in range(EACH):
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
''')
r("sum(len(o.data.vertices) for o in parts), flush=True)", "[c.name for c in keep[-EACH:]], flush=True)")
r("o.location = ((k % 12 - 5.5) * .95, 1.6 * (k // 12), 0)", "o.location = ((k % 11 - 5) * 1.05, 2.4 * (k // 11), .75 * (k // 11))")
r("s.render.resolution_x, s.render.resolution_y = 1920, 620", "s.render.resolution_x, s.render.resolution_y = 1920, 1080")
r("    for f in (20, 25):", "    for f in (12, 60, 110):")
open(p, "w", encoding="utf8", newline=chr(10)).write(s)
print("orang ok")
