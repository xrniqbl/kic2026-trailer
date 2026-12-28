"""Pengunjung yang berjalan: delapan orang dari orang.py, masing-masing dua langkah berbeda, disimpan di v5/jalan.blend.

Siklus jalannya di tempat; adegan yang memindahkan orangnya sejauh "laju" meter per frame.
Pakai: blender -b --python v5/scripts/jalan.py -- <folder_proyek> [gambar uji]
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V

import orang as O

# tiap orang memakai rekaman orang yang berbeda; dua gerak per orang
CLIPS = (("16_15", "07_01"), ("06_01", "02_01"), ("12_01", "16_31"), ("10_04", "05_01"), ("08_01", "16_47"), ("07_04", "16_15"), ("05_01", "06_01"), ("02_01", "08_04"))
REPEAT = 14                 # siklus diulang supaya cukup untuk satu adegan


def arms(sk, p, axes, power, wide):
    """Lengan menggantung santai dan mengayun berlawanan dengan kaki; telapak menghadap paha."""
    for s in ("Left", "Right"):
        p[0][s + "Shoulder"].identity()
    h = sk.fk(p)[1]
    for s, o, sx in (("Left", "Right", 1), ("Right", "Left", -1)):
        reach = (sk.head[s + "ForeArm"] - sk.head[s + "Arm"]).length + (sk.head[s + "Hand"] - sk.head[s + "ForeArm"]).length
        a = max(-.45, min(.60, (h["Hips"].y - h[o + "Foot"].y) * power + .06))      # sudut ayun, maju positif
        k = reach * (.975 - .05 * max(0, a))
        O.HANDS.AXES.update(axes)
        tip, palm = V((-sx * .06, -O.math.sin(a + .22), -O.math.cos(a + .22))), V((-sx, .18, 0))
        hand = O.HANDS.orient(s, sk.rest[s + "Hand"], tip, palm)
        sk.arm(p, s, h[s + "Arm"] + V((sx * wide, -k * O.math.sin(a), -k * O.math.cos(a))), hand, V((sx * .30, 1, -.1)))


BAWAH = V((0, 0, -1))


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
    """Tulis siklus jalan di tempat. Mengembalikan titik pijak dan laju (meter per frame)."""
    r = random.Random(seed)
    f = f"{O.ROOT}/v5/dl/mocap_jalan/{clip}.bvh"
    n = O.HB.retarget(rig, f if os.path.exists(f) else f"{O.ROOT}/v3/dl/mocap/{clip}.bvh", first=5)
    sk = O.MO.Skel(rig)
    sumber = O.MO.grab(rig, n)
    for (q, _), tambah in zip(sumber, lengan_rekaman(f if os.path.exists(f) else f"{O.ROOT}/v3/dl/mocap/{clip}.bvh", n)):
        q.update(tambah)
    pose, L, D = O.MO.cycle(sk, sumber)
    turn, nod = r.uniform(-14, 14), r.uniform(-4, 6)
    late, ph = r.uniform(0, L), [r.uniform(0, 6) for _ in range(4)]
    P = []
    for f in range(L * REPEAT):
        q, l = pose(f + late)
        for m in q:
            if "Finger" in m or "Thumb" in m:
                q[m].identity()
        p = (q, l)
        s = lambda a, k: O.math.sin(f * a + ph[k])
        sk.fk(p, {"Spine1": O.MO.rot("Z", 2.2 * s(.041, 0)) @ O.MO.rot("Y", 1.2 * s(.033, 1))})      # badan tidak pernah tepat sama tiap langkah
        O.MO.gaze(sk, p, turn * s(.031, 0) + 3 * s(.083, 1), nod + 2 * s(.057, 2), .55)
        pasang_lengan(sk, p, axes, ph, f)
        P.append(p)
    P = O.MO.smooth(P, lambda m: .6)
    print("TAPAK", clip, O.MO.lock_feet(sk, P), flush=True)
    P = [(q, l - D * ((f + late) / L)) for f, (q, l) in enumerate(P)]
    low = min(sk.fk(p)[1][s + "ToeBase"].z for p in P[:L] for s in ("Left", "Right"))
    hip = sk.fk(P[0])[1]["Hips"]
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
    return V((hip.x, hip.y, low - .02)), (sk.rest["Hips"] @ D).length / L


def main():
    v = sys.argv[sys.argv.index("--") + 1:]
    O.ROOT = v[0]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    sc.render.fps = 24
    keep = []
    for i in range(len(O.WHO)):
        rig, parts, axes = O.person(i)
        for j, clip in enumerate(CLIPS[i]):
            r2, P2 = rig, parts
            if j == 0:
                r2 = rig.copy()
                r2.data = rig.data
                r2.animation_data_clear()
                P2 = []
                for o in parts:
                    c = o.copy()
                    c.parent = r2
                    for m in c.modifiers:
                        if m.type == "ARMATURE":
                            m.object = r2
                    P2.append(c)
            col = bpy.data.collections.new(f"jln_{i}{j}")
            sc.collection.children.link(col)
            for o in (r2, *P2):
                for c in list(o.users_collection):
                    c.objects.unlink(o)
                col.objects.link(o)
            bpy.context.view_layer.update()
            col.instance_offset, col["laju"] = walk(r2, clip, i * 10 + j, axes)
            keep.append(col)
        print("JALAN", i, [round(c["laju"] * 24, 2) for c in keep[-2:]], "m/dtk", flush=True)
    for img in bpy.data.images:
        if img.source == "FILE" and img.size[0]:
            O.small(img)
    if len(v) > 1:
        O.show(keep, v[1])
    bpy.data.libraries.write(O.ROOT + "/v5/jalan.blend", set(keep), fake_user=True, compress=True)
    print("DONE", len(keep))


main()
