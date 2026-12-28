"""Ayunan mantel, lengan mantel, kuncir, dan pita sabuk Musashi: rantai tulang tambahan yang digerakkan pegas.

Panggil pasang() setelah musashi.build(), lalu ayun() setelah gerak badan ditulis ke rangka.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector as V

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "v3", "scripts")]
import musashi as M

# rantai: tulang induk, titik-titik, jatuh ke bawah (0..1), kekakuan, redaman, tiupan angin
CHAIN = dict(
    mantel=("Spine1", [(-.10, .20, 1.22), (-.28, .33, 1.02), (-.50, .46, .84), (-.78, .52, .68)], .05, 70, 8., .05),
    belakang=("Spine1", [(.04, .22, 1.20), (.02, .38, .98), (-.04, .52, .76), (-.10, .62, .56)], .05, 70, 8., .05),
    lengan_a=("Spine1", [(-.22, .14, 1.32), (-.45, .26, 1.22), (-.70, .36, 1.12)], .10, 65, 8., .05),      # lengan mantel yang kosong
    lengan_b=("Spine1", [(.18, .20, 1.30), (.18, .46, 1.18), (.16, .72, 1.05)], .10, 65, 8., .05),
    kuncir=("Head", [(.01, .02, 1.70), (-.02, .07, 1.78), (-.05, .12, 1.87)], .10, 130, 9., .04),
    pita=("Hips", [(.05, -.20, 1.02), (.09, -.22, .90), (.11, -.23, .76)], .55, 80, 8., .05))


def names(k):
    return [f"{k}{i}" for i in range(len(CHAIN[k][1]) - 1)]


def add_bones(rig):
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    for k, (up, P, *_) in CHAIN.items():
        for i, n in enumerate(names(k)):
            e = eb.new(n)
            e.head, e.tail, e.parent = P[i], P[i + 1], eb[up]
            up = n
    bpy.ops.object.mode_set(mode="OBJECT")


def share(p, chains):
    """Bagi titik ke ruas-ruas rantai yang dekat, berpindah halus."""
    w = {}
    for k in chains:
        P = [V(q) for q in CHAIN[k][1]]
        for n, a, b in zip(names(k), P, P[1:]):
            w[n] = 1 / (M.seg(p, a, b) + .03) ** 4
    t = sum(w.values())
    return {n: x / t for n, x in w.items()}


def repaint(o, i, k, w):
    """Pindahkan bagian k (0..1) dari bobot titik i ke tulang kain."""
    for g in o.data.vertices[i].groups:
        g.weight *= 1 - k
    for n, x in w.items():
        if x * k > .004:
            o.vertex_groups[n].add([i], x * k, "REPLACE")


def pasang(rig, parts):
    add_bones(rig)
    for o in parts:
        for k in CHAIN:
            for n in names(k):
                o.vertex_groups.new(name=n)
    body = bpy.data.objects["Part3"]
    isl = M.islands(body)
    skin = M.KDTree(len(isl[0]))
    for i in isl[0]:
        skin.insert(body.data.vertices[i].co, i)
    skin.balance()
    for i in isl[1]:                                # mantel: makin jauh dari badan makin bebas
        p = body.data.vertices[i].co
        d = skin.find(p)[2]
        k = M.ss(d, .05, .24) * (1 - M.ss(p.z, 1.28, 1.42))
        if k > 0:
            repaint(body, i, k, share(p, ("mantel", "belakang", "lengan_a", "lengan_b")))
    for ids in isl[2:]:                             # dua helai pita putih di depan
        q = [body.data.vertices[i].co for i in ids]
        c = sum(q, V()) / len(q)
        if 100 < len(ids) < 400 and c.y < -.17 and c.x > .06 and c.z < 1.02:
            for i in ids:
                p = body.data.vertices[i].co
                repaint(body, i, 1 - M.ss(p.z, .94, 1.04), share(p, ("pita",)))
    for n in ("Part1", "Part1_1"):                  # kuncir di atas ikatan rambut
        o = bpy.data.objects[n]
        for x in o.data.vertices:
            k = M.ss(x.co.z, 1.70, 1.76)
            if k > 0:
                repaint(o, x.index, k, share(x.co, ("kuncir",)))


def ayun(rig, sk, P, wind=(-.55, .75, .10), start=1, tarik=None):
    """Simulasikan rantai di ruang rangka dan tulis kunci gerak. sk harus dibuat setelah pasang()."""
    X, out = {}, {}
    L = {n: rig.data.bones[n].length for k in CHAIN for n in names(k)}
    air, SUB = V(wind).normalized(), 6
    last = {}
    warm = 36                                       # beberapa putaran awal supaya kain sudah tenang di gambar pertama
    for f in range(-warm, len(P)):
        W, H = sk.fk(P[max(0, f)])
        for k, (up, _, sag, stiff, damp, gust) in CHAIN.items():
            for j, n in enumerate(names(k)):
                u = sk.up[n]
                B, h = W[u] @ sk.rel[n], H[u] + W[u] @ sk.off[n]
                rest = (B @ V((0, 1, 0))).normalized()
                g = gust * (1 + .35 * j) * (.55 + .45 * math.sin(f * .061 + j * .7)) * (1 + .4 * math.sin(f * .19 + j * 1.3 + len(k)))
                goal = (rest * (1 - sag) + V((0, 0, -1)) * sag + air * g + V((0, 0, .5 * g * math.sin(f * .23 + j))) + (tarik(f, j) if tarik else V())).normalized()
                want = h + goal * L[n]
                x, v = X.get(n, (want.copy(), V()))
                soft = stiff / (1 + .35 * j)        # ujung kain lebih lambat menyusul
                for _ in range(SUB):
                    v += ((want - x) * soft - v * damp) / (24 * SUB)
                    x = x + v / (24 * SUB)
                    d = (x - h).normalized()
                    q = h + d * L[n]
                    v -= d * v.dot(d)
                    x = q
                X[n] = x, v
                m = rest.rotation_difference((x - h).normalized()).to_matrix() @ B
                W[n], H[n] = m, h
                if f >= 0:
                    r = (B.inverted() @ m).to_quaternion()
                    if n in last and last[n].dot(r) < 0:
                        r.negate()
                    last[n] = r
                    P[f][0][n] = r.copy()
                    pb = rig.pose.bones[n]
                    pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", r
                    pb.keyframe_insert("rotation_quaternion", frame=start + f)
    return X


if __name__ == "__main__":
    import sys
    import jari
    root, out = sys.argv[sys.argv.index("--") + 1:][:2]
    rig, parts = M.build()
    jari.add(bpy.data.objects["Part3"])
    for k in "LR":
        bpy.data.objects["Part3"].data.shape_keys.key_blocks["open_" + k].value = .45
    pasang(rig, parts)
    sk, P = M.stroll(rig, root, 120)
    ayun(rig, sk, P)
    c = M.studio(480, 640)
    s = bpy.context.scene
    n = 0
    for f in range(40, 112, 2):
        s.frame_set(f)
        h = (rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation
        a = math.radians(25 if f < 76 else 205)
        t = V((h.x, h.y, .98))
        c.location = t + V((math.sin(a) * 4.4, -math.cos(a) * 4.4, .15))
        c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = f"{out}_{n:03d}.png"
        bpy.ops.render.render(write_still=True)
        n += 1
    print("DONE", n)
