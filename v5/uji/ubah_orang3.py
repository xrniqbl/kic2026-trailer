"""Penonton: badan dari rekaman orang berdiri, lengan khusus gerak menonton. Pergelangan segaris lengan, irama tiap orang berbeda."""
p = "v5/scripts/orang.py"
s = open(p, encoding="utf8").read()


def cut(a, b, new):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    i = s.index(a)
    j = s.index(b, i)
    s = s[:i] + new + s[j:]


cut("# gerak: (nama, rekaman CMU", "EACH = 4", '''# gerak: (nama, bentuk tangan). Badan dan kaki dari rekaman orang berdiri (CMU 77_02), lengan diatur di pose_clip.
MOVES = (("sorak", "lepas"), ("tinju", "kepal"), ("ponsel", "grip"), ("santai", "lepas"), ("dua_tinju", "kepal"), ("tepuk", "lepas"),
         ("lambai", "lepas"), ("tinju", "kepal"), ("tepuk_atas", "lepas"), ("sorak", "lepas"), ("santai", "lepas"))
''')
cut("def trim(clip, start):", "def phone(rig, col):", '''def wave(f, r, n=3):
    """Gerak acak halus yang ujungnya menyatu setelah LONG frame. r = daftar fase."""
    return sum(math.sin(2 * math.pi * (k + 1) * f / LONG + r[k]) / (k + 1) for k in range(n)) / 1.6


def pump(u):
    """Satu ayunan ke atas: naik cepat, menahan sebentar, turun lebih pelan."""
    u %= 1
    return MO.reach_curve(u, 0, .34) if u < .46 else 1 - MO.reach_curve(u, .46, 1)


def pose_clip(rig, move, seed, axes):
    name, r = move[0], random.Random(seed)
    sk = MO.Skel(rig)
    n = HB.retarget(rig, f"{ROOT}/v3/dl/mocap2/77_02.bvh", first=5, heading="face")
    src = MO.grab(rig, n)
    lead, speed = 22, r.uniform(.84, 1.0)
    late, power = r.uniform(0, 1), r.uniform(.82, 1.0)
    ph = [[r.uniform(0, 6.28) for _ in range(4)] for _ in range(6)]
    reach = {s: (sk.head[s + "ForeArm"] - sk.head[s + "Arm"]).length + (sk.head[s + "Hand"] - sk.head[s + "ForeArm"]).length for s in ("Left", "Right")}
    main = r.choice(("Left", "Right", "Right"))           # tangan yang dipakai saat hanya satu yang bergerak

    def take(x):
        i, w = min(n - 2, int(x)), min(1, x - int(x))
        a, b = src[i], src[i + 1]
        return {m: a[0][m].slerp(b[0][m] if a[0][m].dot(b[0][m]) >= 0 else -b[0][m], w) for m in a[0]}, a[1].lerp(b[1], w)

    def hang(s, sx, f, k):
        """Lengan menggantung santai, telapak menghadap paha."""
        a = .10 + .05 * wave(f, ph[k])
        d = V((sx * (.17 + .02 * wave(f, ph[k + 1])), -math.sin(a), -math.cos(a)))
        return d.normalized() * reach[s] * .95, V((-sx, .25, 0)), V((sx * .30, 1, -.1)), 0.

    def target(s, sx, f):
        """Letak pergelangan dari bahu, arah telapak, arah siku, dan seberapa bahu terangkat."""
        L, c = reach[s], f / LONG
        off = 0 if s == main else .07                     # dua tangan tidak pernah tepat bersamaan
        if name in ("tinju", "dua_tinju"):
            if name == "tinju" and s != main:
                return hang(s, sx, f, 2)
            amp = power * (.80 + .20 * wave(f, ph[0]))
            u = pump(8 * c + late - off) * amp
            lo, hi = V((sx * .30, -.42, .46)).normalized() * L * .60, V((sx * .16, -.20, 1)).normalized() * L * .965
            return lo.lerp(hi, u) + V((sx * .03 * wave(f, ph[1]), 0, 0)), V((sx * -.35, -1, 0)), V((sx * .75, -.10, -.75)), u
        if name == "sorak":
            u = .72 + .20 * pump(4 * c + late - off) * power + .08 * wave(f, ph[0])
            d = V((sx * (.36 + .10 * wave(f, ph[1 if sx > 0 else 2])), -.20, 1)).normalized()
            return d * L * (.70 + .27 * min(1, u)), V((-sx * .15, -1, .05)), V((sx * .85, .05, -.55)), .85
        if name == "lambai":
            if s != main:
                return hang(s, sx, f, 2)
            a = .34 * math.sin(2 * math.pi * (6 * c + late)) * (.75 + .25 * wave(f, ph[0]))
            return V((sx * .12 + a, -.20, 1)).normalized() * L * .90, V((0, -1, .05)), V((sx * .85, .05, -.55)), .85
        if name == "tepuk_atas":
            gap = .03 + .20 * abs(math.sin(math.pi * (8 * c + late))) ** .8
            up = V((0, -.10, .40 + .02 * wave(f, ph[0])))
            return None, V((-sx, -.10, 0)), V((sx * .9, -.10, -.4)), .85, V((sx * gap, 0, 0)) + up
        if name == "tepuk":
            gap = .022 + (.13 * power) * abs(math.sin(math.pi * (8 * c + late))) ** .8
            return None, V((-sx, -.12, .05)), V((sx * .55, .30, -1)), 0., V((sx * gap, -.27, -.11 - sx * .018)) + V((.012 * wave(f, ph[0]), 0, .02 * wave(f, ph[1])))
        if name == "ponsel":
            return None, V((-sx * .6, .8, 0)), V((sx * .6, .2, -1)), 0., V((sx * .088, -.34, .10 + .008 * wave(f, ph[0])))
        return hang(s, sx, f, 2 if s == main else 3)
    P = []
    for f in range(LONG):
        q, l = take((f + lead) * speed)
        w = MO.ss((f - (LONG - lead)) / lead)
        if w > 0:                                         # ujung dilebur ke bagian sebelum awal, jadi putarannya tidak terlihat
            q2, l2 = take((f - (LONG - lead)) * speed)
            q, l = {m: q[m].slerp(q2[m] if q[m].dot(q2[m]) >= 0 else -q2[m], w) for m in q}, l.lerp(l2, w)
        for m in q:                                       # bentuk jari sudah ada di mesh; bahu diatur sendiri
            if any(k in m for k in ("Finger", "Thumb", "Shoulder")):
                q[m].identity()
        p = (q, l)
        beat = .5 - .5 * math.cos(2 * math.pi * (16 * f / LONG + late * 2))
        bob = {"santai": .004, "ponsel": .006}.get(name, .026) * power * beat
        ankles = {s: sk.fk(p)[1][s + "Foot"].copy() for s in ("Left", "Right")}
        p = (p[0], p[1] + sk.rest["Hips"].inverted() @ V((.012 * wave(f, ph[4], 2), 0, -bob)))
        sk.fk(p, {"Spine": MO.rot("X", 1.5 + 2 * beat * (name not in ("santai", "ponsel"))), "Spine1": MO.rot("Z", 3 * wave(f, ph[5], 2))})
        MO.gaze(sk, p, 6 * wave(f, ph[3], 2), -6 + 2.5 * beat, .75)
        for s in ("Left", "Right"):
            sk.leg(p, s, ankles[s])
        T = {s: target(s, sx, f) for s, sx in (("Left", 1), ("Right", -1))}
        sk.fk(p, {s + "Shoulder": MO.rot("Y", -sx * 16 * T[s][3]) for s, sx in (("Left", 1), ("Right", -1))})      # tulang selangka ikut naik
        H = sk.fk(p)[1]
        HANDS.AXES.update(axes)
        for s, sx in (("Left", 1), ("Right", -1)):
            t = T[s]
            wrist = H[s + "Arm"] + t[0] if t[0] is not None else H["Neck"] + t[4]
            if name == "tepuk":
                tip = V((-sx * .16, -.62, .76))
            elif name == "ponsel":
                tip = V((-sx * .50, -.30, .80))
            else:                                         # pergelangan segaris dengan lengan bawah
                sk.arm(p, s, wrist, HANDS.orient(s, sk.rest[s + "Hand"], (wrist - H[s + "Arm"]).normalized(), t[1]), t[2])
                h = sk.fk(p)[1]
                tip = (h[s + "Hand"] - h[s + "ForeArm"]).normalized()
                if name == "tepuk_atas":
                    tip = (tip + V((0, 0, .8))).normalized()
            sk.arm(p, s, wrist, HANDS.orient(s, sk.rest[s + "Hand"], tip, t[1]), t[2])
        P.append(p)
    P = MO.smooth(P, lambda m: .9)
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
assert s.count("BODY[move[3]]") == 1
s = s.replace("BODY[move[3]]", "BODY[move[1]]")
open(p, "w", encoding="utf8", newline=chr(10)).write(s)
print("orang3 ok")
