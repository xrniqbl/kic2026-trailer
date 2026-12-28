"""Flashback versi 5: hero berjalan di reruntuhan malam sambil menoleh ke foto-foto komunitas yang melayang di sisi jalan.

Tiga bab: 0 = KIS (kamera dari belakang), 1 = KCT (kamera di depan), 2 = BKC (kamera memutar dari samping).
Pakai: blender -b --python v5/scripts/kenangan.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> <bab> [awal akhir]
"""
import glob
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "v3", "scripts")]
import bpy
from mathutils import Matrix, Vector as V

F0, N, BAR = 30, 252, 36
FEAT = (("kis31_18", "kis8_22", "kis31_27", "kis8_16", "kis31_37", "kis8_24", "kis31_25"),
        ("kct_42", "kct_10", "kctcam2_25", "kct_37", "kct_44", "kctcam2_28", "kctwin_02"),
        ("bkc_29", "bkc2_14", "bkc_41", "bkc2_03", "bkc_43", "bkc_45", "bkcall_03"))
POOL = ("kis", "kct", "bkc")


def out(x):
    x = min(1., max(0., x))
    return 1 - (1 - x) ** 4


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def flow(q):
    """Arus foto (meter): mengalir terus dan mengalun mengikuti ketukan; lajunya berubah halus, tidak melompat."""
    b = q / 9
    return q * .095 + .62 * (b - .75 * math.sin(2 * math.pi * (b + .35)) / (2 * math.pi))


def cam_matrix(ch, q, h):
    p, t, roll = camera(ch, q, h)
    return Matrix.LocRotScale(p, (t - p).to_track_quat("-Z", "Y") @ Matrix.Rotation(roll, 3, "Z").to_quaternion(), None)


def hero_photo(ch, i, q, h):
    """Letak foto utama ke-i di dunia, putarannya, dan ukurannya; satu foto per bar lagu."""
    k = q / BAR - i
    if not -.75 < k < 2.:
        return None
    sx = -1 if (i + ch) % 2 == 0 else 1
    inn, go = out((k + .45) / .62), ss(k, .84, 1.40) ** 1.5
    if ch == 0:                                    # datang dari jauh, lalu melesat melewati kamera
        dep = 3.45 + 13 * (1 - inn) - 2.75 * go
        x, y = sx * (1.42 + .4 * (1 - inn) + 1.1 * go), .02 + .5 * (1 - inn) + .15 * go
        size = min(1, inn * 1.8) * (1 - ss(k, 1.34, 1.42))
    else:                                          # menyapu dari samping, lalu terbang menjauh ke langit
        dep = 3.45 - 1.2 * (1 - inn) + 9.5 * go
        x, y = sx * (1.42 + 2.6 * (1 - inn) + 2.6 * go), .02 + .1 * (1 - inn) + 1.9 * go
        size = min(1, inn * 1.8) * (1 - .9 * ss(k, 1.4, 1.9))
    m = cam_matrix(ch, q, h)
    c = m @ V((x, y + .02 * math.sin(q * .08), -dep + .06 * max(0, k)))
    d = m.translation - c
    r = Matrix.Rotation(math.atan2(d.y, d.x) + math.pi / 2 + sx * (.16 + 1.5 * (1 - inn) - .5 * go), 3, "Z") @ Matrix.Rotation(sx * .018, 3, "Y") @ Matrix.Rotation(.03 * math.sin(q * .07), 3, "X")
    return c, r, max(.001, size), k


def look(ch, q):
    """Arah pandang hero (derajat): melirik foto yang baru datang; dihaluskan supaya kepala tidak meloncat."""
    a = b = t = 0.
    for d in range(-12, 13, 2):
        g = math.exp(-.5 * (d / 6) ** 2)
        yaw = 0.
        f = q + d - 5                              # manusia menoleh sedikit setelah fotonya datang
        i = int(math.floor(f / BAR + .1))
        P = hero_photo(ch, i, f, V()) if 0 <= i < 7 else None
        if P:
            c, _, _, k = P
            w = ss(k, -.05, .15) * (1 - ss(k, .72, .95)) * (1., .7, .95, .55, 1., .75, .9)[i]
            yaw = w * max(-46, min(46, math.degrees(math.atan2(c.x, -c.y))))
        a, b, t = a + g * yaw, b + g * abs(yaw), t + g
    return a / t, 2 - .04 * b / t


def camera(ch, q, h):
    u = q / (N - 1)
    e = .35 * u + .65 * ss(u)
    if ch == 0:
        a, d, z = math.radians(205 - 44 * e), 4.6 - .8 * e, .05 + .45 * e
    elif ch == 1:
        a, d, z = math.radians(-26 + 50 * e), 3.9 + .2 * math.sin(math.pi * u), .15 - .28 * e
    else:
        a, d, z = math.radians(150 - 122 * e), 4.1, -.10 + .35 * e
    batas = 2.25 / max(.01, abs(math.sin(a)))          # kamera tetap di antara dua baris tiang batu
    d = min(d, batas) - .12 * math.log(1 + math.exp(-abs(d - batas) / .12))      # peralihan halus, selalu di bawah batas
    hand = V((math.sin(q * .047), math.sin(q * .061 + 1), math.sin(q * .053 + 2))) * .020
    return h + V((math.sin(a) * d, -math.cos(a) * d, z)) + hand, h + V((0, 0, .32)), math.radians(1.2 * math.sin(q * .021 + ch))


def photo(path, h, name):
    """Kertas foto yang terbaca benar dari kedua sisi, dengan tepi putih."""
    img = bpy.data.images.load(path, check_existing=True)
    if img.size[0] < img.size[1]:
        h *= 1.25
    w, b, U, W = h * img.size[0] / img.size[1], .035 * h, 14, 10
    base = [((i / U - .5) * (w + 2 * b), 0, (j / W - .5) * (h + 2 * b)) for j in range(W + 1) for i in range(U + 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, .06 * h * (2 * x / w) ** 2 + .02 * h * math.sin(x / w * 5 + z / h * 3), z) for x, _, z in base], [],
                   [(j * (U + 1) + i, j * (U + 1) + i + 1, (j + 1) * (U + 1) + i + 1, (j + 1) * (U + 1) + i) for j in range(W) for i in range(U)])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    for layer, s in (("depan", 1), ("belakang", -1)):
        uv = me.uv_layers.new(name=layer)
        for q, l in zip(uv.data, me.loops):
            x, _, z = base[l.vertex_index]
            q.uv = (.5 + s * x / w, .5 + z / h)
    m = bpy.data.materials.new(name)
    n, l = m.node_tree.nodes, m.node_tree.links
    p, g, side = n["Principled BSDF"], n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeMix")
    side.data_type = "RGBA"
    l.new(g.outputs["Backfacing"], side.inputs[0])
    for layer, slot in (("depan", 6), ("belakang", 7)):
        u, t, rim = n.new("ShaderNodeUVMap"), n.new("ShaderNodeTexImage"), n.new("ShaderNodeMix")
        u.uv_map, t.image, t.extension, rim.data_type = layer, img, "CLIP", "RGBA"
        rim.inputs[6].default_value = (.80, .76, .68, 1)
        l.new(u.outputs[0], t.inputs[0])
        l.new(t.outputs["Alpha"], rim.inputs[0])
        l.new(t.outputs[0], rim.inputs[7])
        l.new(rim.outputs[2], side.inputs[slot])
    import numpy as np
    px = np.empty(len(img.pixels), "f4")
    img.pixels.foreach_get(px)
    terang = float(px.reshape(-1, 4)[::7, :3].mean())
    redup = n.new("ShaderNodeHueSaturation")             # foto yang memang terang diredupkan supaya wajah tidak memutih
    redup.inputs["Value"].default_value = max(.45, min(1., .36 / max(terang, .01)))
    l.new(side.outputs[2], redup.inputs["Color"])
    l.new(redup.outputs[0], p.inputs["Base Color"])
    l.new(redup.outputs[0], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value, p.inputs["Roughness"].default_value, p.inputs["Specular IOR Level"].default_value = .42, .9, .1
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"
    return o


def around(RU, c, r):
    """Langit dan gunung dari nyata.py sudah mengelilingi pelataran, jadi tidak ada yang perlu ditambah."""


def singkirkan(s, rig, utama, letak, jarak=.05):
    """Geser foto utama ke luar jalan di frame yang terlalu dekat dengan tubuh atau mantel hero, dengan peralihan halus."""
    from mathutils.bvhtree import BVHTree
    hero = [o for o in rig.children if o.type == "MESH"]
    G = [[0.] * N for _ in utama]
    for putaran in range(8):
        naik, kena = [[0.] * N for _ in utama], 0
        for q in range(0, N, 2):
            s.frame_set(F0 + q)
            h, T = rig.matrix_world @ rig.pose.bones["Hips"].head, None
            for i, o in enumerate(utama):
                if o.scale.x < .05 or (o.matrix_world.translation - h).length > 3.2:
                    continue
                if T is None:
                    dg = bpy.context.evaluated_depsgraph_get()
                    T = [(BVHTree.FromObject(x, dg), x.matrix_world.inverted()) for x in hero]
                P, F = [o.matrix_world @ v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons]
                if any(BVHTree.FromPolygons([m @ p for p in P], F).overlap(t) or any(t.find_nearest(m @ p, jarak)[0] for p in P) for t, m in T):
                    naik[i][q] = .14
                    kena += 1
        print("SINGKIR putaran", putaran, "foto terlalu dekat", kena, "kejadian", flush=True)
        if not kena:
            break
        for i, o in enumerate(utama):
            if not any(naik[i]):
                continue
            G[i] = [g + max(naik[i][max(0, q - 8):q + 9]) for q, g in enumerate(G[i])]
            w = [math.exp(-.5 * (d / 7) ** 2) for d in range(-18, 19)]
            for q in range(N):
                a = sum(k * G[i][min(N - 1, max(0, q + d))] for k, d in zip(w, range(-18, 19))) / sum(w)
                c, sx = letak[i][q]
                o.location = c + V((sx * a, 0, 0))
                o.keyframe_insert("location", frame=F0 + q)


def jauhi_kepala(s, rig, kecil):
    """Buang foto kecil yang di layar bersinggungan dengan kepala hero, supaya tidak tampak menembus kepala."""
    from bpy_extras.object_utils import world_to_camera_view as layar
    kena, nama = {}, {o.name: o for o in kecil}
    for q in range(0, N, 2):
        s.frame_set(F0 + q)
        h = layar(s, s.camera, (rig.matrix_world @ rig.pose.bones["Head"].matrix).translation + V((0, 0, .10)))
        r = .26 / h.z                                     # setengah lebar kepala dan kuncir di layar
        for o in kecil:
            if o.scale.x < .05 or o.matrix_world.translation.z < -5:
                continue
            P = [layar(s, s.camera, o.matrix_world @ v.co) for v in list(o.data.vertices)[::7]]
            if min(p.z for p in P) <= 0:
                continue
            x, y = [p.x for p in P], [p.y for p in P]
            if min(x) < h.x + r and max(x) > h.x - r and min(y) < h.y + r * 1.9 and max(y) > h.y - r * 1.4:
                kena.setdefault(o.name, []).append(q)
    for o, q in kena.items():
        print("KEPALA", o, "frame", q[0], "-", q[-1], flush=True)
        bpy.data.objects.remove(nama.pop(o))
    return list(nama.values())


def bersihkan(s, utama, kecil, awal=F0, jumlah=N):
    """Tidak ada foto yang menembus bangunan: foto kecil yang menabrak dibuang, tiang pendek yang ditabrak foto utama disingkirkan."""
    from mathutils.bvhtree import BVHTree
    nama = ("tiang", "gapura", "balai", "kiri", "kanan", "kiri2", "menara", "puing", "batu", "bongkah", "tebing", "semak")
    B = [o for o in bpy.data.objects if o.type == "MESH" and o.name.split(".")[0] in nama]
    W = {o: ([o.matrix_world @ v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons]) for o in B}
    T = {o: BVHTree.FromPolygons(*w) for o, w in W.items()}
    buang, kena = set(), {}
    for q in range(0, jumlah, 2):
        s.frame_set(awal + q)
        for o in (*utama, *kecil):
            if o in buang or o.scale.x < .05 or o.matrix_world.translation.z < -5:
                continue
            t = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons])
            for b, x in T.items():
                hit = t.overlap(x)
                if hit and o in kecil:
                    buang.add(o)
                    break
                kena.setdefault(b, set()).update(i for _, i in hit)
    for o in buang:
        bpy.data.objects.remove(o)
    n = 0
    for b, F in kena.items():
        if not F:
            continue
        p = list(range(len(b.data.vertices)))

        def root(i):
            while p[i] != i:
                p[i] = p[p[i]]
                i = p[i]
            return i
        for f in b.data.polygons:
            for v in f.vertices[1:]:
                p[root(v)] = root(f.vertices[0])
        P = [b.matrix_world @ v.co for v in b.data.vertices]
        pusat = [P[b.data.polygons[f].vertices[0]] for f in F]
        for o in B:                                        # tiang, alasnya, dan bahan lain di tempat yang sama ikut disingkirkan
            if o.name.split(".")[0] != "tiang":
                continue
            for v in o.data.vertices:
                w = o.matrix_world @ v.co
                if any((w.xy - c.xy).length < .55 for c in pusat):
                    v.co.z -= 30
                    n += 1
    print("BERSIH foto kecil dibuang", len(buang), "| titik tiang disingkirkan", n, flush=True)


def main():
    import kertas as K
    import reruntuhan as RU
    import tangkap as TK
    a = sys.argv[sys.argv.index("--") + 1:]
    root, dst, width, samples, step, ch = a[0], a[1], *(int(x) for x in a[2:6])
    q0, q1 = (int(a[6]), int(a[7])) if len(a) > 7 else (0, N)
    os.makedirs(dst, exist_ok=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(f"{root}/v5/hero_kenangan{ch}.blend") as (src, new):
        new.collections = ["hero"]
    bpy.context.scene.collection.children.link(new.collections[0])
    rig = next(o for o in new.collections[0].objects if o.type == "ARMATURE")
    s = K.setup(width, samples)
    rig.location.z -= .040         # telapak menyentuh lantai jalan yang rata
    s.eevee.volumetric_end = 80
    s.view_settings.exposure = .55
    H = []
    for q in range(N):
        s.frame_set(F0 + q)
        H.append((rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation.copy())
    A, B = H[0], H[-1]
    z = sum(h.z for h in H) / N
    path = lambda q: V((*A.lerp(B, q / (N - 1)).xy, z))
    print("JALUR", [round(x, 2) for x in A], [round(x, 2) for x in B], flush=True)
    y0, y1 = A.y + 13, B.y - 30                    # gapura di belakang kamera, tidak tertabrak
    RU.world(root, y0, y1)
    mid = V((0, (A.y + B.y) / 2, 0))
    around(RU, mid, mid.y - (y1 - 128) + 4)
    for o in bpy.data.objects:                     # api di reruntuhan makin terang tiap bab
        if o.type == "LIGHT" and o.data.type == "POINT":
            o.data.energy *= (1, 1.6, 2.3)[ch]
    rnd = random.Random(31 + ch)
    files = {os.path.basename(f)[:-4]: f for f in sorted(glob.glob(root + "/assets/photos/*.jpg"))}
    feat = [photo(files[n], .92, f"foto{i}") for i, n in enumerate(FEAT[ch])]
    names = [n for n in files if n.startswith(POOL[ch]) and n not in FEAT[ch]]
    fly = []
    for i in range(44):
        sx = 1 if i % 2 else -1
        fly.append((photo(files[names[i * 7 % len(names)]], rnd.uniform(.34, .72), f"arus{i}"), sx * rnd.uniform(2.0 if ch < 2 else 2.4, 4.7), -38 + i / 44 * 72 + rnd.uniform(-.6, .6),
                    rnd.uniform(.7, 4.2), rnd.uniform(-.5, .5), rnd.uniform(-.25, .25), rnd.random() * 6))
    cam = K.link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
    cam.data.clip_end = 6000                       # bulan dan gunung terjauh ikut terlihat
    s.camera, cam.rotation_mode, cam.data.lens, cam.data.dof.use_dof, cam.data.dof.aperture_fstop = cam, "QUATERNION", 27, True, 5.6
    key, rim, rim2 = (RU.lamp("AREA", (0, 0, 3), (0, 0, 0), c, e, w) for c, e, w in (((1, .84, .68), (62, 120, 90)[ch], 1.5), ((.55, .72, 1), 80, 2.2), ((.60, .76, 1), 45, 2.2)))
    for o in (key, rim, rim2):
        o.rotation_mode = "QUATERNION"
    letak = [{} for _ in feat]
    for q in range(-1, N + 1):
        f, h = F0 + q, path(q)
        p, t, roll = camera(ch, q, h)
        TK.key(cam, f, p, (t - p).to_track_quat("-Z", "Y") @ Matrix.Rotation(roll, 3, "Z").to_quaternion())
        cam.data.dof.focus_distance = (h - p).length
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
        view = (t - p).normalized()
        left = V((0, 0, 1)).cross(view).normalized()
        for o, off in ((key, -view * 2.2 + left * 1.5 + V((0, 0, 1.2))), (rim, view * 2.0 - left * 1.7 + V((0, 0, 1.5))), (rim2, view * 1.7 + left * 2.0 + V((0, 0, 1.0)))):
            TK.key(o, f, h + off, (V((0, 0, .35)) - off).to_track_quat("-Z", "Y"))
        for i, o in enumerate(feat):
            P = hero_photo(ch, i, q, h)
            c, r, size, _ = P or (V((0, 0, -9)), Matrix.Identity(3), .001, 0)
            TK.key(o, f, c, r)
            letak[i][q] = c.copy(), 1 if c.x > h.x else -1
            o.scale = (size,) * 3
            o.keyframe_insert("scale", frame=f)
        m = cam_matrix(ch, q, h).inverted()
        for o, x, y, zz, yaw, tilt, ph in fly:
            c = V((h.x + x, h.y + y + flow(q), zz + .10 * math.sin(q * .05 + ph)))
            d, local = p - c, m @ c
            near = -local.z
            size = ss(near, .9, 1.7) if near > 0 else 0
            if 0 < near < (h - p).length + .4 and abs(local.x) < .32 * near + .3:
                size = 0                           # jangan menutupi hero
            turn = math.atan2(d.y, d.x) + math.pi / 2 + yaw + .20 * math.sin(q * .035 + ph)
            TK.key(o, f, c, Matrix.Rotation(turn, 3, "Z") @ Matrix.Rotation(tilt, 3, "Y") @ Matrix.Rotation(.12 * math.sin(q * .04 + ph), 3, "X"))
            o.scale = (max(.001, size),) * 3
            o.keyframe_insert("scale", frame=f)
    singkirkan(s, rig, feat, letak)
    kecil = [o for o, *_ in fly]
    bersihkan(s, feat, jauhi_kepala(s, rig, kecil))
    k = time.time()
    for q in K.urut(s, dst, q0, q1, step):
        K.ke(s, F0 + q)
        bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk", len(bpy.data.objects))


if __name__ == "__main__":
    main()
