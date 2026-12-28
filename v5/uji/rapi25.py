"""Kabut lembah intro menipis bertahap menuju gapura; foto kecil yang lewat di balik kepala hero dibuang."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/reruntuhan.py", [
    ("def fog(center, size, density, color, low=0., high=6., aniso=.55):", "def fog(center, size, density, color, low=0., high=6., aniso=.55, pudar=None):"),
    ('    l.new(k.outputs[0], v.inputs["Density"])\n', '''    hasil = k.outputs[0]
    if pudar:                                             # (y tanpa kabut, y berkabut penuh)
        p, q = n.new("ShaderNodeMapRange"), n.new("ShaderNodeMath")
        p.interpolation_type, q.operation = "SMOOTHSTEP", "MULTIPLY"
        p.inputs["From Min"].default_value, p.inputs["From Max"].default_value = pudar
        l.new(s.outputs["Y"], p.inputs["Value"])
        l.new(hasil, q.inputs[0])
        l.new(p.outputs[0], q.inputs[1])
        hasil = q.outputs[0]
    l.new(hasil, v.inputs["Density"])
'''),
])
edit("v5/scripts/intro.py", [("RU.fog((0, 46, 5), (170, 92, 17), .014, (.62, .76, 1), -1, 8)", "RU.fog((0, 46, 5), (170, 92, 17), .014, (.62, .76, 1), -1, 8, pudar=(10, 62))")])
edit("v5/scripts/kenangan.py", [
    ("def bersihkan(s, utama, kecil, awal=F0, jumlah=N):\n", '''def jauhi_kepala(s, rig, kecil):
    """Buang foto kecil yang di layar bersinggungan dengan kepala hero, supaya tidak tampak menembus kepala."""
    from bpy_extras.object_utils import world_to_camera_view as layar
    kena = {}
    for q in range(0, N, 2):
        s.frame_set(F0 + q)
        h = layar(s, s.camera, (rig.matrix_world @ rig.pose.bones["Head"].matrix).translation + V((0, 0, .10)))
        r = .26 / h.z                                     # setengah lebar kepala dan kuncir di layar
        for o in kecil:
            if o.scale.x < .05 or o.matrix_world.translation.z < -5:
                continue
            P = [layar(s, s.camera, o.matrix_world @ v.co) for v in o.data.vertices[::7]]
            if min(p.z for p in P) <= 0:
                continue
            x, y = [p.x for p in P], [p.y for p in P]
            if min(x) < h.x + r and max(x) > h.x - r and min(y) < h.y + r * 1.9 and max(y) > h.y - r * 1.4:
                kena.setdefault(o, []).append(q)
    for o, q in kena.items():
        print("KEPALA", o.name, "frame", q[0], "-", q[-1], flush=True)
        bpy.data.objects.remove(o)
    return set(kena)


def bersihkan(s, utama, kecil, awal=F0, jumlah=N):
'''),
    ("    bersihkan(s, feat, [o for o, *_ in fly])\n", "    kecil = [o for o, *_ in fly]\n    buang = jauhi_kepala(s, rig, kecil)\n    bersihkan(s, feat, [o for o in kecil if o not in buang])\n"),
])
print("rapi25 ok")
