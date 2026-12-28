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
STAND = Vector((.02, -8.03))
LIFT = 13                     # derajat tutup terangkat oleh tangan sebelum terlempar


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def lid_angle(f):
    """Sudut tutup (derajat) pada frame film f: terangkat tangan, lalu terlempar oleh cahaya."""
    q = f - OPEN
    lift = LIFT * ss(f, OPEN - 23, OPEN + 3) ** 1.25
    return lift + (0 if q < 0 else 95 * (1 - math.exp(-q / 4.5) * math.cos(q / 4.2)))


def build(root):
    import forest
    import hero
    import motion
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    sc.render.fps = 24
    chest_at = Vector((forest.ALTAR.x + forest.CHEST_DX, forest.ALTAR.y + .02, forest.TOP))

    def lid_edge(g):
        """Titik pegangan di tepi depan tutup (muka lis emas) dan sudut bukaannya."""
        a = math.radians(lid_angle(min(g, OPEN)))
        y, z = .690 * math.cos(a) - .010 * math.sin(a), .690 * math.sin(a) + .010 * math.cos(a)
        return chest_at + Vector((.30, -.33 + y, .44 + z)), math.degrees(a)
    hero.LOOP = lambda rig, n, total: motion.stop_and_open(rig, n, total, PRE, STOP, REACH, OPEN, STAND, lid_edge)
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


SMOOTH = {}


def follow(rig):
    """Jalur pinggul dan kepala yang dihaluskan untuk kamera, supaya ayunan langkah tetap terlihat di badan."""
    import numpy as np
    s = bpy.context.scene
    raw = {k: [] for k in ("Hips", "Head")}
    for g in range(CUTS[-1]):
        s.frame_set(PRE + 1 + g)
        for k in raw:
            raw[k].append((rig.matrix_world @ rig.pose.bones[k].matrix).translation[:])
    k = np.exp(-.5 * (np.arange(-21, 22) / 7) ** 2)
    k /= k.sum()
    for n, a in raw.items():
        a = np.pad(np.array(a), [(21, 21), (0, 0)], mode="reflect", reflect_type="odd")
        SMOOTH[n] = np.stack([np.convolve(a[:, i], k, "valid") for i in range(3)], 1)


def camera_at(rig, g):
    """Kamera per potongan: (posisi, sasaran, lensa, jarak fokus, bukaan)."""
    h, hd = (Vector(SMOOTH[k][g]) for k in ("Hips", "Head"))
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
    """Penyesuaian yang tidak butuh simulasi ulang: cahaya, kabut, tanah."""
    s = bpy.context.scene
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
    follow(rig)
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
