"""Adegan pembuka 3D: hero berjalan ke altar, berhenti, lalu membuka kotak dengan tangan kanannya.

  siapkan : blender -b --python intro3d.py -- <folder_proyek> build
  render  : blender -b v3/intro.blend --python intro3d.py -- <folder_proyek> render <keluaran> <lebar> <sampel> <langkah> [awal akhir]

Satu garis waktu 24 fps. Frame film 0 = frame PRE + 1.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "blender")]
import bpy
from mathutils import Vector

PRE = 40                      # kain menetap dan langkah mencapai kecepatan penuh
CUTS = (0, 79, 151, 187, 367)  # jalan rendah, dari belakang, wajah, kotak, selesai
STOP, REACH, OPEN = 205, 222, 295  # berhenti, tangan mulai naik, tutup terbuka (frame film)
TOTAL = PRE + CUTS[-1] + 2
STAND = Vector((.12, -7.86))


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def lid_angle(f):
    """Sudut tutup (derajat) pada frame film f: terangkat tangan, lalu terlempar oleh cahaya."""
    q = f - OPEN
    lift = 9 * ss(f, OPEN - 22, OPEN)
    return lift + (0 if q < 0 else 99 * (1 - math.exp(-q / 4.5) * math.cos(q / 4.2)))


def animate(rig, n_src, lid_edge):
    import hands as HANDS
    from hero_base import rest_rot
    HANDS.GRIP = lambda f: 1 - min(1, 1.4 * ss(f - PRE - 1, REACH, OPEN - 24))
    sc = bpy.context.scene
    P = []
    for f in range(1, n_src + 1):
        sc.frame_set(f)
        P.append(({b.name: b.rotation_quaternion.copy() for b in rig.pose.bones}, rig.pose.bones["Hips"].location.copy()))

    def diff(a, b):
        return sum(1 - abs(P[a][0][k].dot(P[b][0][k])) for k in P[a][0])
    _, a, b = min((diff(a, b), a, b) for a in range(8, 22) for b in range(a + 20, min(a + 36, n_src - 1)))
    L, D = b - a, P[b][1] - P[a][1]
    R = rig.data.bones["Hips"].matrix_local.to_3x3()
    up = R.inverted() @ Vector((0, 0, 1))
    side = R.inverted() @ Vector((1, 0, 0))
    D -= up * D.dot(up) + side * D.dot(side)

    def at(j):
        q, l = P[a + j]
        k = max(0., (j - (L - 6)) / 6)
        if k > 0:
            q0, l0 = P[a + j - L]
            return {n: q[n].slerp(q0[n], k) for n in q}, l.lerp(l0 + D, k)
        return q, l

    def pose(x):
        c, m = divmod(x, L)
        i, w = int(m), m % 1
        q0, l0 = at(i)
        q1, l1 = at(i + 1) if i + 1 < L else (P[a][0], P[a][1] + D)
        return {n: q0[n].slerp(q1[n], w) for n in q0}, l0.lerp(l1, w) + D * c

    # langkah melambat lalu berhenti saat kedua kaki berdekatan
    def gap(x):
        q, l = pose(x)
        for pb in rig.pose.bones:
            pb.rotation_quaternion = q[pb.name]
        rig.pose.bones["Hips"].location = l
        bpy.context.view_layer.update()
        return abs(rig.pose.bones["LeftFoot"].head.y - rig.pose.bones["RightFoot"].head.y)
    rig.animation_data_clear()
    best = min(range(L), key=gap)
    X, x = [], 0.
    s0, s1 = PRE + 1 + STOP - 26, PRE + 1 + STOP
    for f in range(1, TOTAL + 1):
        x += ss(f, 12, 34) * (1 - ss(f, s0, s1))
        X.append(x)
    X = [v + (best - X[-1] % L) * v / X[-1] for v in X]

    arms = [n for n in P[a][0] if any(k in n for k in ("Shoulder", "Arm", "Hand", "Finger", "Thumb"))]
    mean = {}
    for n in arms:
        q = P[a][0][n].copy()
        for j in range(1, L):
            v = P[a + j][0][n]
            q = q.slerp(v if v.dot(q) > 0 else -v, 1 / (j + 1))
        mean[n] = q
    end = pose(X[-1])[1]
    base = rig.data.bones["Hips"].head_local
    head = base + R @ end
    rig.location = (STAND.x - head.x, STAND.y - head.y, 0)
    level = end - up * end.dot(up)          # pinggul setinggi pose berdiri

    # lengan kanan meraih tepi tutup: penyelesaian dua ruas
    bones = rig.data.bones
    sh, el, wr = (bones[k].head_local.copy() for k in ("RightArm", "RightForeArm", "RightHand"))
    la, lb = (el - sh).length, (wr - el).length
    off = R @ level

    def reach(target):
        S = sh + off + rig.location
        v = target - S
        d = min(v.length, (la + lb) * .985)
        v.normalize()
        ca = (la * la + d * d - lb * lb) / (2 * la * d)
        pole = Vector((-.55, .25, -1))
        pole = (pole - v * pole.dot(v)).normalized()
        E = S + v * la * ca + pole * la * math.sqrt(max(0, 1 - ca * ca))
        W = S + v * d
        rs, ra, rf, rh = (rest_rot(rig, k) for k in ("RightShoulder", "RightArm", "RightForeArm", "RightHand"))
        wa = ra.col[1].rotation_difference(E - S).to_matrix() @ ra
        wf = (wa @ ra.inverted() @ rf)
        wf = wf.col[1].rotation_difference(W - E).to_matrix() @ wf
        wh = HANDS.orient("Right", rh, Vector((.10, -1, -.10)), Vector((0, .15, -1)))
        return dict(RightArm=ra.inverted() @ wa, RightForeArm=(wa @ ra.inverted() @ rf).inverted() @ wf, RightHand=(wf @ rf.inverted() @ rh).inverted() @ wh)
    from mathutils import Quaternion
    last = {}
    I = Quaternion()
    for f in range(1, TOTAL + 1):
        g = f - PRE - 1
        q, l = pose(X[f - 1])
        k = ss(g, STOP - 12, STOP + 8)
        breathe = math.sin(g * .13)
        stand = {n: mean.get(n, I) for n in q}
        stand["Spine"] = Quaternion((1, 0, 0), math.radians(.7 * breathe))
        r = ss(g, REACH, OPEN - 24) * (1 - ss(g, OPEN + 4, OPEN + 22) * .55)
        if r > 0:
            A = reach(lid_edge(min(g, OPEN + 3)))
            stand["RightShoulder"] = mean["RightShoulder"].slerp(I, r)
            for n, m in A.items():
                stand[n] = stand[n].slerp(m.to_quaternion(), r)
        look = Quaternion((1, 0, 0), math.radians(10 * ss(g, STOP, REACH + 10)))
        stand["Neck"] = stand["Neck"] @ look if "Neck" in stand else look
        for pb in rig.pose.bones:
            v = q[pb.name].slerp(stand[pb.name] if stand[pb.name].dot(q[pb.name]) >= 0 else -stand[pb.name], k)
            if pb.name in last and last[pb.name].dot(v) < 0:
                v.negate()
            last[pb.name] = v
            pb.rotation_quaternion = v
            pb.keyframe_insert("rotation_quaternion", frame=f)
        rig.pose.bones["Hips"].location = l.lerp(level, k)
        rig.pose.bones["Hips"].keyframe_insert("location", frame=f)
    return L


def build(root):
    import forest
    import hero
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    sc.render.fps = 24
    chest_at = Vector((forest.ALTAR.x + forest.CHEST_DX, forest.ALTAR.y + .02, forest.TOP))

    def lid_edge(g):
        """Titik pegangan di tepi depan tutup, mengikuti bukaan tutup."""
        a = math.radians(lid_angle(g))
        y, z = .69 * math.cos(a), .69 * math.sin(a)
        return chest_at + Vector((.33, -.33 + y + .02, .44 + z + .045))
    hero.LOOP = lambda rig, n, total: animate(rig, n, lid_edge)
    H = hero.build(root, TOTAL)
    F = forest.build(root)
    for f in range(PRE + 1 + OPEN - 24, TOTAL + 1):
        g = f - PRE - 1
        F["lid"].rotation_euler.x = -math.radians(lid_angle(g))
        F["lid"].keyframe_insert("rotation_euler", index=0, frame=f)
    e = F["core"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f, v, w in ((PRE + 1, 0, 0), (PRE + 1 + OPEN - 14, .4, 3), (PRE + 1 + OPEN + 8, 14, 150), (TOTAL, 30, 420)):
        e.default_value = v
        e.keyframe_insert("default_value", frame=f)
        F["glow"].data.energy = w
        F["glow"].data.keyframe_insert("energy", frame=f)
    t = F["cup"]
    t["r0"] = t.rotation_euler.z
    sc.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=root + "/v3/intro.blend")
    hero.bake()
    bpy.ops.wm.save_as_mainfile(filepath=root + "/v3/intro.blend")
    print("SIAP", TOTAL, "siklus", H["period"])


def camera_at(rig, g):
    """Kamera per potongan: (posisi, sasaran, lensa, jarak fokus, bukaan)."""
    h = (rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation
    hd = (rig.matrix_world @ rig.pose.bones["Head"].matrix).translation
    hand = Vector((math.sin(g * .031), math.sin(g * .043 + 1), math.sin(g * .037 + 2))) * .012
    if g < CUTS[1]:       # rendah di samping jalan, hero lewat
        u = g / CUTS[1]
        p = Vector((-2.75 + .35 * u, h.y - 2.75 + 1.0 * u, .55 + .20 * u))
        t = Vector((h.x - .05, h.y + .05, 1.13 + .07 * u))
        return p + hand, t, 29, (h - p).length, 2.2
    if g < CUTS[2]:       # dari belakang, altar terlihat di depan
        u = (g - CUTS[1]) / (CUTS[2] - CUTS[1])
        p = Vector((-.72 - .10 * u, h.y + 3.0 - .45 * u, 1.72))
        t = Vector((-.55, h.y - 2.4, 1.16))
        return p + hand, t, 33, 3.0, 3.2
    if g < CUTS[3]:       # wajah
        u = (g - CUTS[2]) / (CUTS[3] - CUTS[2])
        p = hd + Vector((-.52 + .10 * u, -1.30 + .10 * u, .03))
        return p + hand * .5, hd + Vector((0, -.02, .07)), 62, (hd - p).length - .08, 2.0
    u = (g - CUTS[3]) / (CUTS[4] - CUTS[3])
    e = ss(u)
    p = Vector((-1.95 + .62 * e, -4.75 - .80 * e, 1.70 + .06 * e))
    t = Vector((-.50, -8.5, 1.27))
    return p + hand, t, 38, (Vector((-.55, -8.5, 1.2)) - p).length, 3.5


def dress(rig, root):
    """Penyesuaian yang tidak butuh simulasi ulang: zirah punggung, gerak tangan akhir, cahaya."""
    s = bpy.context.scene
    arm = [rig.pose.bones[n] for n in ("RightShoulder", "RightArm", "RightForeArm", "RightHand")]
    f0 = PRE + 1 + OPEN + 3
    s.frame_set(f0)
    A0 = {b.name: b.rotation_quaternion.copy() for b in arm}
    s.frame_set(TOTAL)
    A1 = {b.name: b.rotation_quaternion.copy() for b in arm}
    for f in range(f0, TOTAL + 1):   # tangan tertahan di udara, tidak turun menembus kotak
        k = .16 * ss(f, f0, f0 + 26)
        for b in arm:
            b.rotation_quaternion = A0[b.name].slerp(A1[b.name], k)
            b.keyframe_insert("rotation_quaternion", frame=f)
    s.world.node_tree.nodes["Background"].inputs[1].default_value = .55
    bpy.data.objects["sun"].data.energy = 9
    # rambut tidak memutih di bawah matahari
    q = bpy.data.materials["h_hair"].node_tree.nodes["Principled BSDF"]
    q.inputs["Roughness"].default_value, q.inputs["Specular IOR Level"].default_value = .52, .16
    # cahaya isi untuk wajah di potongan pertama
    d = bpy.data.lights.new("fill", "AREA")
    d.energy, d.color, d.size = 38, (1, .88, .72), 1.6
    o = bpy.data.objects.new("fill", d)
    s.collection.objects.link(o)
    for f in range(PRE + 1, PRE + 1 + CUTS[1] + 1):
        s.frame_set(f)
        c = (rig.matrix_world @ rig.pose.bones["Head"].matrix).translation
        o.location = c + Vector((-1.7, -2.0, .5))
        o.rotation_euler = Vector((1.7, 2.0, -.5)).to_track_quat("-Z", "Y").to_euler()
        o.keyframe_insert("location", frame=f)
    d.keyframe_insert("energy", frame=PRE + CUTS[1])
    d.energy = 0
    d.keyframe_insert("energy", frame=PRE + 1 + CUTS[1])
    fog = bpy.data.materials["fogm"].node_tree.nodes
    v = next(n for n in fog if n.type == "VOLUME_SCATTER")
    v.inputs["Density"].default_value, v.inputs["Color"].default_value = .0095, (.62, .86, .80, 1)
    g = bpy.data.objects["ground"].data.materials[0]
    b = next(n for n in g.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    l = b.inputs["Base Color"].links
    if l:   # tanah lebih gelap dan berlumut
        src = l[0].from_socket
        m = g.node_tree.nodes.new("ShaderNodeMix")
        m.data_type, m.blend_type = "RGBA", "MULTIPLY"
        m.inputs[0].default_value = 1
        m.inputs[7].default_value = (.42, .66, .26, 1)
        g.node_tree.links.new(src, m.inputs[6])
        g.node_tree.links.new(m.outputs[2], b.inputs["Base Color"])


def render(root, out, width, samples, step, a=0, b=CUTS[-1]):
    import json
    import time

    import forest
    from bpy_extras.object_utils import world_to_camera_view
    os.makedirs(out, exist_ok=True)
    s = forest.setup(samples, width, width * 9 // 16)
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 95
    s.render.use_persistent_data = True
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.dof.use_dof = True
    cup = next(o for o in bpy.data.objects if o.name.startswith("trophy3d"))
    dress(rig, root)
    track = {}
    k = time.time()
    for g in range(a, b, step):
        s.frame_set(PRE + 1 + g)
        cup.rotation_euler.z = cup["r0"] - .30 + g * .0022
        p, t, lens, d, fs = camera_at(rig, g)
        cam.location, cam.data.lens = p, lens
        cam.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
        cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = d, fs
        bpy.context.view_layer.update()
        c = world_to_camera_view(s, cam, Vector((forest.ALTAR.x + forest.CHEST_DX, forest.ALTAR.y + .02, forest.TOP + .42)))
        track[g] = (c.x, 1 - c.y)
        s.render.filepath = f"{out}/{g:04d}.jpg"
        if not os.path.exists(s.render.filepath):
            bpy.ops.render.render(write_still=True)
        if g // step % 20 == 0:
            print("FRAME", g, round(time.time() - k), "dtk", flush=True)
    json.dump(track, open(f"{out}/track_{a}.json", "w"))
    print("DONE", round(time.time() - k), "dtk")


if __name__ == "__main__":
    v = sys.argv[sys.argv.index("--") + 1:]
    if v[1] == "build":
        build(v[0])
    else:
        render(v[0], v[2], *(int(x) for x in v[3:]))
