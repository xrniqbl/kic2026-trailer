"""Pembuka versi 5: tokoh berjalan ke altar di reruntuhan malam, membuka kotak di samping piala KIC, lalu kamera tersedot ke dalamnya.

Altar, kotak, dan piala diambil dari v3/intro.blend (hanya dibaca). Tokohnya Musashi dari v5/hero_kotak.blend, dibuat oleh gerak.py.
Pakai: blender -b v3/intro.blend --python v5/scripts/kotak.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> [awal akhir]
"""
import glob
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
v = sys.argv[sys.argv.index("--") + 1:]
ROOT = v[0]
sys.path[:0] = [HERE, os.path.join(ROOT, "v3", "scripts"), os.path.join(ROOT, "blender")]
import bpy
from mathutils import Matrix, Vector as V

import intro3d as I3
import kertas as K
import reruntuhan as RU
import tangkap as TK

N = I3.CUTS[-1]
PULL = I3.OPEN + 26        # kamera mulai tersedot
FOREST = ("grass_", "fern_", "nettle_", "fir_tree", "boulder", "island_tree", "dead_tree", "ground", "fog", "sun", "cape", "hood", "clasp", "Plane")
rnd = random.Random(8)
REDUP = float(os.environ.get("REDUP", "0"))
WAJAH = tuple(float(x) for x in os.environ.get("WAJAH", "17,3.5,30").split(","))      # cahaya utama, isi, tepi (watt) untuk potongan wajah


class Alur:
    """Deret per frame yang bisa dibaca di antara dua frame."""

    def __init__(self, a):
        self.a = a

    def __getitem__(self, g):
        g = min(max(g, 0), len(self.a) - 1)
        i = int(g)
        w = g - i
        p, q = self.a[i], self.a[min(i + 1, len(self.a) - 1)]
        return tuple(x * (1 - w) + y * w for x, y in zip(p, q))


def main():
    dst, width, samples, step = v[1], *(int(x) for x in v[2:5])
    q0, q1 = (int(v[5]), int(v[6])) if len(v) > 6 else (0, N)
    os.makedirs(dst, exist_ok=True)
    bpy.data.batch_remove([o for o in bpy.data.objects if o.name.startswith(FOREST) or o.type == "CAMERA"])
    s = K.setup(width, samples)
    s.eevee.volumetric_end = 80
    s.view_settings.exposure = .55
    RU.world(ROOT, 17, -17)
    old = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)      # hero lama diganti Musashi
    if old:
        bpy.data.batch_remove({old, *old.children_recursive, *(o for o in bpy.data.objects if any(m.type == "ARMATURE" and m.object == old for m in o.modifiers))})
    with bpy.data.libraries.load(ROOT + "/v5/hero_kotak.blend") as (src, dst_):
        dst_.collections = ["hero"]
    s.collection.children.link(dst_.collections[0])
    rig = next(o for o in dst_.collections[0].objects if o.type == "ARMATURE")
    cup = next(o for o in bpy.data.objects if o.name.startswith("trophy3d"))
    box = bpy.data.objects["chest"].matrix_world.translation.copy()
    turn = cup.rotation_euler.z
    I3.follow(rig)
    batu = bpy.data.materials["castle_wall_slates"].node_tree      # batu altar disamakan dengan malam kebiruan di sekitarnya
    p = next(k for k in batu.nodes if k.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    if p.links:
        h, x = batu.nodes.new("ShaderNodeHueSaturation"), batu.nodes.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", "MULTIPLY"
        x.inputs[0].default_value, x.inputs[7].default_value = 1, (.62, .72, .95, 1)
        h.inputs["Saturation"].default_value, h.inputs["Value"].default_value = .35, .80
        batu.links.new(p.links[0].from_socket, h.inputs["Color"])
        batu.links.new(h.outputs[0], x.inputs[6])
        batu.links.new(x.outputs[2], p)
    for n in list(I3.SMOOTH):
        I3.SMOOTH[n] = Alur(I3.SMOOTH[n])
    cam = K.link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
    cam.data.clip_end = 6000                       # bulan dan gunung terjauh ikut terlihat
    s.camera, cam.rotation_mode, cam.data.dof.use_dof = cam, "QUATERNION", True
    diam = []                                      # lampu tetap di dekat altar; dipadamkan saat wajah tampil dekat
    # piala dan tokoh: isi hangat dari depan, tepi biru dari bulan
    for loc, to, col, e, size in (((-2.6, -6.6, 2.4), cup.location + V((0, 0, .4)), (1, .84, .62), 70, 1.2), ((-3.2, -10.6, 2.6), box + V((-.4, 0, .4)), (.55, .72, 1), 130, 1.)):
        diam.append((RU.lamp("AREA", loc, to, col, e, size), e))
    key, rim = (RU.lamp("AREA", (0, 0, 3), (0, 0, 0), c, e, z) for c, e, z in (((1, .90, .80), 46, 2.4), ((.55, .72, 1), 55, 2.2)))
    isi = RU.lamp("AREA", (0, 0, 3), (0, 0, 0), (.80, .88, 1), 20, 2.2)      # isi lembut dari sisi lain supaya pipi tidak jatuh gelap
    # foto di dasar kotak: kamera berakhir di dalamnya, lalu flashback mulai dari foto ini
    goal, _ = TK.sheet(f"{ROOT}/assets/photos/{TK.PHOTO}.jpg", .50, "foto_tujuan")
    for b in goal.data.shape_keys.key_blocks:      # foto tujuan harus rata, tidak melengkung
        b.value = 0
    goal.location, goal.hide_render = box + V((0, 0, .235)), True      # hanya titik tujuan kamera
    goal.rotation_quaternion = Matrix(((-1, 0, 0), (0, 0, -1), (0, -1, 0))).to_quaternion()
    shine = next(q for q in goal.data.materials[0].node_tree.nodes if q.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
    core = bpy.data.objects["c_glow"].data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    lamp = next(o for o in bpy.data.objects if o.type == "LIGHT" and o.data.animation_data)

    bukan = bpy.data.collections.new("bukan tiang")    # lampu altar tidak memutihkan tiang batu di dekatnya
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.split(".")[0] == "tiang"]:
        bukan.objects.link(o)
    for c in bukan.collection_objects:
        c.light_linking.link_state = "EXCLUDE"
    for o in [*(o for o, _ in diam), key, rim, isi, bpy.data.objects["l.001"]]:
        o.light_linking.receiver_collection = bukan

    glow = []
    for g in range(N):
        s.frame_set(I3.PRE + 1 + g)
        glow.append((min(core.default_value, 5), min(lamp.data.energy, 90)))      # cahaya kotak tidak membakar gambar
    glow = Alur(glow)
    bpy.data.objects["c_glow"].data.materials[0].node_tree.animation_data_clear()      # tanpa ini Blender mengembalikan nilai lama saat render
    lamp.data.animation_data_clear()

    def frame(g):
        K.ke(s, I3.PRE + 1 + g)
        core.default_value, lamp.data.energy = glow[g]
        cup.rotation_euler.z = turn - .30 + g * .0022
        p, t, lens, d, fs = I3.camera_at(rig, g)
        q = max(0., min(1., (g - PULL) / (N - 1 - PULL)))
        e = .62 * q ** 2.3                             # pelan, lalu makin kencang
        p = p.lerp(goal.location + V((0, 0, .44)), e) + V((0, 0, .45 * math.sin(e * math.pi)))
        t = V(t).lerp(goal.location + V((0, 0, .12)), .85 * I3.ss(q, 0, .7))
        r = (t - p).to_track_quat("-Z", "Y")
        dim = 1 + 1.6 * I3.ss(q, .1, .8)
        core.default_value *= dim
        lamp.data.energy *= dim
        cam.location, cam.rotation_quaternion, cam.data.lens = p, r, lens - 13 * e
        cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = max(.3, (p - t).length if q > 0 else d), (6.3 if I3.CUTS[2] <= g < I3.CUTS[3] else fs * 1.8) + 5 * e
        h = V(I3.SMOOTH["Hips"][g])
        wajah = I3.CUTS[2] <= g < I3.CUTS[3]           # wajah dari dekat: satu cahaya utama dari samping, isi tipis, supaya kulit tidak memutih
        key.data.energy, isi.data.energy, rim.data.energy = WAJAH if wajah else (46, 20, 55)
        for o, e_ in diam:
            o.data.energy = e_ * (REDUP if wajah else 1)
        for o, off in ((key, V((-1.9, -1.5, 1.05)) if wajah else V((-1.0, -2.1, .95))), (isi, V((1.4, -1.8, .6))), (rim, V((1.5, 1.9, 1.5)))):
            o.location = h + off
            o.rotation_euler = (V((0, 0, .35)) - off).to_track_quat("-Z", "Y").to_euler()
        if os.environ.get("DEKAT"):                  # uji tangan dari dekat
            m = rig.matrix_world @ rig.pose.bones["RightHand"].matrix
            t = m.translation + V((0, -.06, 0))
            cam.location = t + (V((-.50, .42, .10)) if g % 2 == 0 else V((-.30, .30, -.42)))
            cam.rotation_quaternion, cam.data.lens = (t - cam.location).to_track_quat("-Z", "Y"), 50
            cam.data.dof.use_dof = False
    if os.environ.get("LACAK"):                      # letak kotak di layar untuk pusaran di film5.py
        import json
        from bpy_extras.object_utils import world_to_camera_view
        T = {}
        for g in range(N):
            frame(g)
            bpy.context.view_layer.update()
            c = world_to_camera_view(s, cam, box + V((0, 0, .42)))
            T[g] = (c.x, 1 - c.y)
        json.dump(T, open(dst + "/../lacak_kotak.json", "w"))
        return print("LACAK", T[0], T[I3.OPEN], T[N - 1])
    k = time.time()
    for g in K.urut(s, dst, q0, q1, step):
        K.buram(s, frame, g, I3.PRE + 1 + g, (cup,), I3.CUTS)
        bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk", len(bpy.data.objects))


main()
