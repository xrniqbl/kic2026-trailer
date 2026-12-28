"""Lengan pejalan mengikuti arah lengan atas dan lengan bawah pada rekaman; rambut hitam dan coklat tua, tidak abu-abu."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/jalan.py", [
    ("def walk(rig, clip, seed, axes):\n", '''BAWAH = V((0, 0, -1))


def lengan_rekaman(f, n):
    """Arah lengan atas dan bawah pada rekaman asli, setelah arah jalannya diputar ke -Y. Disimpan sebagai putaran dari arah lurus ke bawah."""
    lama = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=f, global_scale=O.HB.SCALE, use_fps_scale=False, update_scene_fps=False, update_scene_duration=False,
                            axis_forward="-Z", axis_up="Y", rotate_mode="NATIVE")
    src = (set(bpy.data.objects) - lama).pop()
    titik = lambda b: (src.matrix_world @ src.pose.bones[b].matrix).translation.copy()
    akhir = int(src.animation_data.action.frame_range[1])
    H = []
    for x in (5, akhir - 1):
        bpy.context.scene.frame_set(x)
        H.append(titik("Hips"))
    d = H[1] - H[0]
    putar = O.Matrix.Rotation(-O.math.pi / 2 - O.math.atan2(d.y, d.x), 3, "Z")
    hasil = []
    for i in range(n):
        x = 5 + i * 120 / 24
        bpy.context.scene.frame_set(int(x), subframe=x % 1)
        q = {}
        for s in ("Left", "Right"):
            a, e, w = (titik(s + b) for b in ("Arm", "ForeArm", "Hand"))
            q["atas" + s], q["bawah" + s] = (BAWAH.rotation_difference((putar @ v).normalized()) for v in (e - a, w - e))
        hasil.append(q)
    data = src.data
    bpy.data.objects.remove(src)
    bpy.data.armatures.remove(data)
    return hasil


def pasang_lengan(sk, p, axes, ph, f):
    """Bahu, siku, dan pergelangan dari rekaman; telapak menghadap paha dan tangan tidak menyentuh pinggul."""
    for s in ("Left", "Right"):
        p[0][s + "Shoulder"].identity()
    h = sk.fk(p)[1]
    O.HANDS.AXES.update(axes)
    for k, (s, sx) in enumerate((("Left", 1), ("Right", -1))):
        L1, L2 = ((sk.head[s + b] - sk.head[s + a]).length for a, b in (("Arm", "ForeArm"), ("ForeArm", "Hand")))
        u, d = p[0]["atas" + s] @ BAWAH, p[0]["bawah" + s] @ BAWAH
        u.x, d.x = sx * max(.10, u.x * sx), sx * max(-.03, d.x * sx)
        u, d = u.normalized(), d.normalized()
        siku = h[s + "Arm"] + u * L1
        w = siku + d * L2
        w.x = h["Hips"].x + sx * max(.235, (w.x - h["Hips"].x) * sx)
        tip = d + V((-sx * .06, -.10, -.22)) + V((0, .05 * O.math.sin(f * .26 + ph[k]), 0))        # pergelangan lemas, jatuh oleh beratnya
        hand = O.HANDS.orient(s, sk.rest[s + "Hand"], tip, V((-sx, .22, 0)))
        lurus = (w - h[s + "Arm"]).normalized()
        pole = siku - h[s + "Arm"]
        pole = pole - lurus * pole.dot(lurus) + V((sx * .02, .05, 0))
        sk.arm(p, s, w, hand, pole)


def walk(rig, clip, seed, axes):
'''),
    ("    pose, L, D = O.MO.cycle(sk, O.MO.grab(rig, n))\n", '''    sumber = O.MO.grab(rig, n)
    for (q, _), tambah in zip(sumber, lengan_rekaman(f if os.path.exists(f) else f"{O.ROOT}/v3/dl/mocap/{clip}.bvh", n)):
        q.update(tambah)
    pose, L, D = O.MO.cycle(sk, sumber)
'''),
    ('''        sk.fk(p, {"Spine1": O.MO.rot("Z", 2.2 * s(.041, 0)) @ O.MO.rot("Y", 1.2 * s(.033, 1)),      # badan tidak pernah tepat sama tiap langkah
                  "LeftArm": O.MO.rot("Y", -buka - 1.5 * s(.052, 2)), "RightArm": O.MO.rot("Y", buka + 1.5 * s(.047, 3))})
''', '''        sk.fk(p, {"Spine1": O.MO.rot("Z", 2.2 * s(.041, 0)) @ O.MO.rot("Y", 1.2 * s(.033, 1))})      # badan tidak pernah tepat sama tiap langkah
'''),
    ("nod + 2 * s(.057, 2), .55)\n", "nod + 2 * s(.057, 2), .55)\n        pasang_lengan(sk, p, axes, ph, f)\n"),
    ("    late, buka, ph = r.uniform(0, L), r.uniform(2, 5), [", "    late, ph = r.uniform(0, L), ["),
])
edit("v5/scripts/orang.py", [
    ('    panjang = .075 if WHO[i][6] in ("long01", "bob01", "ponytail01") else .034\n', '    gaya = WHO[i][6]\n    panjang = .060 if gaya in ("long01", "bob01") else .030\n'),
    ("        d = np.array([0, 0, -.8]) + (p - ubun) / (np.linalg.norm(p - ubun) + .02) + r.normal(0, .22, 3)\n", '''        d = np.array([0, 0, -.8]) + (p - ubun) / (np.linalg.norm(p - ubun) + .02) + r.normal(0, .13, 3)
        if gaya == "ponytail01" and p[2] > atas - .16:              # ditarik ke ikatan di belakang kepala
            d = np.array([0, .10, atas - .07]) + [pusat[0], pusat[1], 0] - p + r.normal(0, .012, 3)
'''),
    ("    warna = np.clip(A[A[..., 3] > .6][:, :3].mean(0) * .55, .004, .10)\n", "    warna = np.clip(A[A[..., 3] > .6][:, :3].mean(0) ** 2.2 * .9, .0035, .045)\n"),
    ('= .42, .45\n    g.materials', '= .50, .22\n    g.materials'),
])
print("rapi13 ok")
