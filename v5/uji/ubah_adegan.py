"""Pasang tangan baru, kepala tegak, cahaya wajah lembut, dan intro tanpa kertas."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


def cut(p, a, b, new):
    s = open(p, encoding="utf8").read()
    assert s.count(a) == 1 and s.count(b) >= 1, (p, s.count(a), s.count(b), a[:80], b[:80])
    i = s.index(a)
    j = s.index(b, i)
    open(p, "w", encoding="utf8", newline="\n").write(s[:i] + new + s[j:])


G = "v5/scripts/gerak.py"
cut(G, "def fingers(total):", "def kotak(rig):", '''def fingers(total):
    """Terjemahkan nilai terbuka dan genggam dari motion.py ke pose jari per ruas."""
    for f in range(1, total + 1):
        v = MO.FINGERS.get(f, {})
        for s, S in (("L", "Left"), ("R", "Right")):
            a, g = min(1, max(0, v.get("open_" + s, .1))), min(1, max(0, v.get("grip_" + s, 0)))
            tangan.kunci(rig, S, {"santai": (1 - a) * (1 - g) + .001, "buka": a * (1 - g), "angkat": g}, f)


''')
cut(G, '    k = bpy.data.objects["Part3"].data.shape_keys.key_blocks\n    for q in range(T.N + 6):', "    kain.ayun(rig, MO.Skel(rig), P, start=T.F0)", '''    for q in range(T.N + 6):
        buka = T.ss(q, T.CATCH - 26, T.CATCH - 8) * (1 - T.ss(q, T.CATCH - 5, T.CATCH + 3))
        jepit = T.ss(q, T.CATCH - 5, T.CATCH + 3)
        tangan.kunci(rig, "Right", {"santai": (1 - buka) * (1 - jepit) + .001, "buka": buka, "pegang": jepit}, T.F0 + q)
        tangan.kunci(rig, "Left", {"santai": .85, "buka": .15 + .12 * MO.noise(q, 11, 1.6)}, T.F0 + q)
''')
cut(G, '    k = bpy.data.objects["Part3"].data.shape_keys.key_blocks\n    for f in range(1, total + 1):', "    kain.ayun(rig, MO.Skel(rig), P)", '''    for f in range(1, total + 1):
        for i, S in enumerate(("Left", "Right")):
            tangan.kunci(rig, S, {"santai": .85, "buka": .15 + .12 * MO.noise(f, 11 + i, 1.6)}, f)
''')
edit(G, [
    ("import jari\n", ""),
    ("import musashi as M\n", "import musashi as M\nimport tangan\n"),
    ('    jari.add(bpy.data.objects["Part3"])\n', '    tangan.pasang(rig, bpy.data.objects["Part3"])\n    H = tangan.HAND["Right"]                    # titik jepit, arah jari, dan arah jempol untuk adegan memegang foto\n    rig["pegang"] = [x for v in H["pegang"] for x in v]\n'),
    ('        HANDS.TIPS[S] = dict(grip=M.J[s + "end"].copy())\n', '''        HANDS.TIPS[S] = dict(grip=tangan.HAND[S]["tips"]["angkat"])
    lurus = MO.gaze
    MO.gaze = lambda sk, p, yaw, down, k: lurus(sk, p, yaw, down - 9, k)      # kepala model aslinya menunduk, jadi wajah selalu tertutup rambut
'''),
    ("        fingers(total)\n        sk = MO.Skel(rig)\n", "        sk = MO.Skel(rig)\n"),
    ("        MO.write(rig, P)\n        kain.ayun(rig, sk, P)\n", "        MO.write(rig, P)\n        fingers(total)\n        kain.ayun(rig, sk, P)\n"),
])

K = "v5/scripts/kotak.py"
cut(K, "    papers = []\n", "    core = bpy.data.objects", "")
cut(K, "        for o, c, ax, sp, ph, late in papers:", "    k = time.time()", '''        if os.environ.get("DEKAT"):                  # uji tangan dari dekat
            m = rig.matrix_world @ rig.pose.bones["RightHand"].matrix
            t = m.translation + V((0, -.06, 0))
            cam.location = t + V((.62, .34, .26))
            cam.rotation_quaternion, cam.data.lens = (t - cam.location).to_track_quat("-Z", "Y"), 50
            cam.data.dof.use_dof = False
''')
edit(K, [
    ("(((1, .86, .72), 34, 1.5), ((.55, .72, 1), 150, 1.))", "(((1, .90, .80), 46, 2.4), ((.55, .72, 1), 105, 1.))"),
    ("(key, V((-1.8, -2.1, .9)))", "(key, V((-1.0, -2.1, .95)))"),
    ('    files = sorted(glob.glob(ROOT + "/assets/photos/*.jpg"))\n', '    isi = RU.lamp("AREA", (0, 0, 3), (0, 0, 0), (.80, .88, 1), 20, 2.2)      # isi lembut dari sisi lain supaya pipi tidak jatuh gelap\n'),
    ("(rim, V((1.5, 1.9, 1.5)))", "(isi, V((1.4, -1.8, .6))), (rim, V((1.5, 1.9, 1.5)))"),
])

T = "v5/scripts/tangkap.py"
cut(T, "    b = rig.data.bones\n    along = (b", "    # tangan: naik ke kertas", "    import hands as HANDS\n")
cut(T, "            d = V((-.12, -.62, .72))", "            q0 = W[", '''            d = V((-.10, -.55, .80)).lerp(V((.60, -.34, .72)), dn).normalized()       # arah jari
            u = V((.95, .15, -.05)).lerp(V((-.02, .92, .38)), dn)                      # arah telapak: ke dalam saat menangkap, ke wajah saat membaca
            hand = HANDS.orient("Right", rest, d, u)
''')
cut(T, "    for o in bpy.data.objects:\n        kb = o.type", "    return P\n", "")
cut(T, '        H.append({n: m.translation.copy()', "    return H\n", '''        a = pb["RightHand"] @ rig.data.bones["RightHand"].matrix_local.inverted()
        k = list(rig["pegang"])
        H.append({n: m.translation.copy() for n, m in pb.items()} | {"jepit": a @ V(k[:3]), "muka": (a.to_3x3() @ V(k[6:])).normalized()})
''')
cut(T, "    grip = lambda q:", "    cam = K.link(", '''    h0 = .30

    def held(q):
        """Foto terjepit di pojok kanan bawah: jari di belakang, jempol di muka foto. Letaknya ikut tangan, jadi tidak bergeser dari jari."""
        d = H[q]["muka"]
        z = V((0, 0, 1))
        z = (z - d * z.dot(d)).normalized()
        x = z.cross(d)
        c = H[q]["jepit"] - x * (w * .5 - .034) + z * (h0 * .5 - .022)
        return c, Matrix((x, -d, z)).transposed().to_quaternion()
''')
edit(T, [
    ("    k = time.time()\n    for q in range(q0, q1, step):\n", '''    if os.environ.get("DEKAT"):                      # uji tangan dari dekat
        cam.animation_data_clear()
        cam.data.animation_data_clear()
        cam.data.dof.use_dof, cam.data.lens = False, 50
    k = time.time()
    for q in range(q0, q1, step):
'''),
    ("            s.frame_set(F0 + q)\n            bpy.ops.render.render(write_still=True)\n", '''            s.frame_set(F0 + q)
            if os.environ.get("DEKAT"):
                t = H[q]["jepit"]
                cam.location = t + (V((-.25, .62, .22)) if q % 2 == 0 else V((-.60, -.42, .16)))
                cam.rotation_quaternion = (t - cam.location).to_track_quat("-Z", "Y")
            bpy.ops.render.render(write_still=True)
'''),
])
print("ubah ok")
