"""Panggung final dan gedung Tennis Indoor Senayan, keduanya model 3D buatan sendiri.

Pakai: blender -b --python venue3d.py -- <folder_proyek> <stage|hall> <keluaran> <lebar> <sampel> <langkah> [awal akhir]
stage: 180 frame, piala di podium. hall: 144 frame, gedung malam hari.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "blender")]
import bpy
from mathutils import Vector

import assets as A
import trophy3d

BEAT = .375 * 24


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def glow(name, color, strength):
    return A.mat(name, (0, 0, 0), 0, 1, color, strength)


def world(color, strength):
    s = bpy.context.scene
    s.world = s.world or bpy.data.worlds.new("w")
    s.world.use_nodes = True
    b = s.world.node_tree.nodes["Background"]
    b.inputs[0].default_value, b.inputs[1].default_value = (*color, 1), strength


def fog(size, loc, density, color=(.8, .85, 1)):
    o = A.cube("fog", size, loc, A.mat("fogm", (1, 1, 1)), 0)
    nt = o.data.materials[0].node_tree
    v = nt.nodes.new("ShaderNodeVolumeScatter")
    v.inputs["Density"].default_value, v.inputs["Anisotropy"].default_value = density, .35
    v.inputs["Color"].default_value = (*color, 1)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    for l in list(out.inputs["Surface"].links):
        nt.links.remove(l)
    nt.links.new(v.outputs[0], out.inputs["Volume"])


def spot(loc, to, color, energy, angle, blend=.25, size=.12):
    o = A.light("SPOT", loc, to, color, energy, 1, angle)
    o.data.spot_blend, o.data.shadow_soft_size = blend, size
    return o


def aim(o, to):
    o.rotation_euler = (Vector(to) - o.location).to_track_quat("-Z", "Y").to_euler()


def text(body, font, size, loc, material, extrude=.02, rot=(math.pi / 2, 0, 0)):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = body, size, extrude, "CENTER", "CENTER"
    cu.font = bpy.data.fonts.load(font)
    cu.materials.append(material)
    o = bpy.data.objects.new("txt", cu)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    return o


def led_wall(name, w, h, loc):
    """Layar LED dengan grafik gelombang biru-emas buatan sendiri, bergerak lewat nilai `t`."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    co = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (.55, 1.7, 1)
    mp.inputs["Rotation"].default_value = (0, 0, .5)
    wave = n.new("ShaderNodeTexNoise")
    wave.noise_dimensions = "4D"
    wave.inputs["Scale"].default_value, wave.inputs["Detail"].default_value, wave.inputs["Distortion"].default_value = 2.6, 3, 2.2
    r = n.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    e[0].position, e[0].color = .30, (.002, .006, .05, 1)
    e[1].position, e[1].color = .80, (1, .55, .10, 1)
    for p, c in ((.50, (.004, .05, .42, 1)), (.60, (.02, .30, .95, 1)), (.68, (.10, .02, .30, 1))):
        k = e.new(p)
        k.color = c
    em, out = n.new("ShaderNodeEmission"), n.new("ShaderNodeOutputMaterial")
    em.inputs["Strength"].default_value = 1.1
    l.new(co.outputs["Generated"], mp.inputs[0])
    l.new(mp.outputs[0], wave.inputs["Vector"])
    l.new(wave.outputs[0], r.inputs[0])
    l.new(r.outputs[0], em.inputs[0])
    l.new(em.outputs[0], out.inputs[0])
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return o, wave.inputs["W"], em.inputs["Strength"]


def crowd(root, n, xr, yr, kind, ok=lambda x, y: True, seed=3, z0=0.):
    """Penonton bertubuh manusia: mesh diganti tiap frame, jadi langkah dan soraknya hidup."""
    rnd = random.Random(seed)
    with bpy.data.libraries.load(root + "/v3/people.blend") as (a, b):
        b.meshes = sorted(m for m in a.meshes if m.startswith(kind))
        b.materials = ["people"]
    me, info = list(b.meshes), b.materials[0]
    cols = [A.mat(f"cloth{i}", c, 0, .8) for i, c in enumerate(((.012, .012, .018), (.05, .012, .016), (.012, .022, .060), (.045, .040, .036)))]
    sets = []
    for c in cols:
        q = []
        for m in me:
            k = m.copy()
            k.materials[0] = c
            q.append(k)
        sets.append(q)
    P, spots = [], []
    for _ in range(n * 30):
        x, y = rnd.uniform(*xr), rnd.uniform(*yr)
        if len(spots) < n and ok(x, y) and all((x - u) ** 2 + (y - v) ** 2 > .62 ** 2 for u, v in spots):
            spots.append((x, y))
            q = rnd.choice(sets)
            o = bpy.data.objects.new("fan", q[0])
            bpy.context.collection.objects.link(o)
            o.location, o.scale = (x, y, z0), (rnd.uniform(.93, 1.06),) * 3
            o.rotation_euler.z = math.pi + rnd.uniform(-.12, .12)
            P.append((o, q, rnd.randrange(len(me)) if kind == "walk" else rnd.randrange(4), y))
    v = info["stride"] / info["cycle"]

    def step(f):
        for o, q, p, y in P:
            o.data = q[(f + p) % len(q)]
            if kind == "walk":
                o.location.y = y + v * o.scale.x * f
            else:
                o.location.z = z0 + .07 * abs(math.sin(math.pi * (f + p) / 9))
    return step


def build_stage(root, view="stage"):
    world((.004, .006, .02), 1)
    floor = A.mat("floor", (.010, .011, .018), .1, .09, bump=.02, scale=3)
    if view == "stage":   # penonton berdiri di lantai bawah, di depan bibir panggung
        A.cube("floor", (60, 33.4, .2), (0, 13.3, -.1), floor, 0)
        A.cube("pit", (60, 30, .2), (0, -18.4, -1.25), A.mat("pit", (.01, .01, .014), 0, .7), 0)
        A.cube("lip", (60, .06, 1.15), (0, -3.42, -.6), A.mat("lipm", (.014, .014, .02), .4, .4), 0)
        A.cube("liplight", (60, .03, .04), (0, -3.46, -.06), glow("e0", (.10, .55, 1), 6), 0)
    else:
        A.cube("floor", (60, 60, .2), (0, 0, -.1), floor, 0)
    dark = A.mat("rig", (.018, .018, .024), .8, .38)
    font = root + "/assets/fonts/Anton-400.ttf"
    wall, w_t, w_e = led_wall("led", 17, 6.4, (0, 8.2, 4.4))
    for s in (-1, 1):
        o, t2, _ = led_wall(f"led{s}", 6, 5, (s * 11.6, 6.6, 3.7))
        o.rotation_euler.z = -s * .55
    white, gold = glow("tw", (1, .97, .92), 1.5), glow("tg", (1, .50, .08), 1.9)
    text("KIC 2026", font, 3.0, (0, 8.02, 5.0), gold)
    text("GRAND FINAL", font, .95, (0, 8.02, 3.05), white)
    for z, x in ((1.18, 8.8), (7.65, 8.8)):
        A.cube("edge", (x * 2, .10, .07), (0, 8.05, z), glow("e1", (.10, .60, 1), 9), 0)
    # panggung bertingkat dan tangga cahaya
    for i, (hw, y0) in enumerate(((7.4, 3.4), (6.4, 4.4), (5.4, 5.4))):
        z = .22 * (i + 1)
        A.cube("tier", (hw * 2, 9 - y0, .22), (0, (9 + y0) / 2, z - .11), dark, .01)
        A.cube("tierlight", (hw * 2, .03, .035), (0, y0 - .012, z - .035), glow("e2", (1, .55, .12) if i % 2 else (.10, .55, 1), 8), 0)
    for s in (-1, 1):
        A.cube("desk", (4.0, .7, .85), (s * 4.0, 4.9, .88), dark, .03)
        A.cube("desklight", (3.9, .02, .05), (s * 4.0, 4.54, 1.20), glow("e3", (.9, .12, .8), 8), 0)
        for k in range(5):
            A.cube("chair", (.42, .16, .95), (s * (2.45 + k * .78), 5.75, 1.25), dark, .07)
    # rangka lampu
    for y in (1.5, 6.5):
        A.cube("truss", (24, .22, .22), (0, y, 8.6), dark, .02)
    P = []
    for i in range(12):
        x = (i - 5.5) * 1.85
        col = (.12, .45, 1) if i % 2 else (1, .16, .62)
        P.append((spot((x, 6.3 if i % 2 else 1.7, 8.4), (x * .4, 0, 0), col, 2600, 9), i))
    if view == "desk":   # lorong 16 panji menuju panggung
        cloth = A.mat("banner", (.012, .022, .085), 0, .75, bump=.12, scale=120)
        for i in range(16):
            sx, y = (-1 if i % 2 == 0 else 1), -3.0 - (i // 2) * 2.3
            warm = i % 4 in (0, 3)
            edge = glow(f"b{int(warm)}", (1, .52, .12) if warm else (.10, .50, 1), 3.2)
            A.cube("cloth", (.05, 1.45, 4.3), (sx * 2.9, y, 2.75), cloth, .01)
            for dz in (0, 4.3):
                A.cube("bar", (.09, 1.55, .06), (sx * 2.9, y, .60 + dz), edge, 0)
            text(str(i + 1), font, 1.5, (sx * 2.86, y, 2.95), gold if warm else white, .015, (math.pi / 2, 0, -sx * math.pi / 2))
            A.light("AREA", (sx * 1.7, y + .5, 5.4), (sx * 2.9, y, 2.4), (1, .80, .60) if warm else (.55, .72, 1), 60, .6)
    # podium dan piala
    A.cube("pod", (1.5, 1.5, .62), (0, 0, .31), dark, .03)
    A.cube("podtop", (1.2, 1.2, .14), (0, 0, .69), dark, .02)
    for z, w in ((.10, 1.52), (.58, 1.52)):
        A.cube("podlight", (w, w, .022), (0, 0, z), glow("e4", (1, .58, .16), 10), 0)
    cup = trophy3d.build(root + "/assets/logo/kic.json")
    cup.location, cup.scale = (0, 0, .76), (1.15,) * 3
    A.light("AREA", (-2.4, -2.8, 2.9), (0, 0, 1.3), (1, .84, .62), 210, 1.0)
    A.light("AREA", (2.6, -2.2, 2.0), (0, 0, 1.3), (.70, .80, 1), 110, .8)
    A.light("AREA", (1.6, 2.6, 3.4), (0, 0, 1.4), (1, .70, .45), 260, .9)
    A.light("AREA", (-2.2, 2.2, 2.4), (0, 0, 1.3), (.45, .55, 1), 230, .9)
    fans = crowd(root, 0 if view == "desk" else 120, (-10, 10), (-11, -3.6), "cheer", lambda x, y: abs(x - (-2.6 + 2.2 * (y + 8.4) / 3.9)) > .55, 3, -1.15)
    fog((40, 40, 12), (0, 0, 5.9), .0075)
    cam = A.camera((0, -5, 1.5), (0, 0, 1.3), 40, 3.2)
    for o in bpy.data.objects:   # lampu piala tidak ikut menerangi kabut: itu bercak kotak di layar
        if o.type == "LIGHT" and o.data.type == "AREA":
            o.data.volume_factor = 0

    def frame(f):
        q = f / 24
        k = math.exp(-((f % BEAT) / BEAT) * 3.2)
        w_t.default_value = q * .22
        w_e.default_value = .42 + .22 * k
        cup.rotation_euler.z = -.55 + q * .30
        for o, i in P:
            a = math.sin(q * 1.1 + i * 1.3)
            aim(o, (o.location.x * .35 + a * 3.4, -2 + 3 * math.cos(q * .8 + i), 0))
            o.data.energy = 1500 + 2600 * k
        fans(f)
        e = ss(f, 0, 180)
        cam.location = (-2.6 + 2.2 * e, -8.4 + 3.9 * e, 1.75 - .35 * e)
        t = Vector((0, 0, 1.75 + .05 * e))
        if view == "desk":      # menyusuri meja tim
            u = f / 108
            cam.location = (-.5 + .5 * u, -21.5 + 9.5 * u, 1.35 + .25 * u)
            t = Vector((0, 0, 2.15))
        elif view == "prize":   # mengitari piala dari dekat
            u = f / 108
            a = -.95 + .75 * u
            cam.location = (2.7 * math.sin(a), -2.7 * math.cos(a), .95 + .55 * u)
            t = Vector((.55, 0, 1.40))
        aim(cam, t)
        cam.data.lens = 29 + 5 * e if view == "stage" else 32
        cam.data.dof.focus_distance = (cam.location - t).length
    return frame, 180


def build_hall(root):
    """Tennis Indoor Senayan: massa lengkung dengan selubung logam bergelombang, malam hari."""
    world((.006, .012, .040), 1)
    asphalt = A.mat("road", (.016, .017, .020), 0, .22, bump=.10, scale=1.4)
    A.cube("ground", (160, 160, .2), (0, 0, -.1), asphalt, 0)
    skin = A.mat("skin", (.42, .43, .45), .55, .42, bump=.10, scale=30)
    dark = A.mat("base", (.014, .014, .018), .3, .5)
    # denah lonjong; tinggi mengikuti busur, puncaknya di tengah muka depan
    N, a, b = 220, 25, 17
    v = []
    for j in range(2):
        for i in range(N):
            t = 2 * math.pi * i / N
            rib = 1 + .010 * abs(math.sin(i * math.pi / 2.0 * .5))
            x, y = a * math.cos(t) * rib, b * math.sin(t) * rib
            top = 7.5 + 7.2 * math.cos(min(1, abs(x) / (a * 1.04)) * math.pi / 2) ** .75
            v.append((x, y, 3.4 if j == 0 else top))
    o = A.mesh("skin", v, A.grid_faces(N, 1, True), skin, False)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = .12
    for i in range(0, N, 2):   # rusuk vertikal
        t = 2 * math.pi * i / N
        x, y = a * 1.012 * math.cos(t), b * 1.012 * math.sin(t)
        if y > 6:
            continue
        top = v[N + i][2]
        r = A.cube("rib", (.10, .34, top - 3.4), (x, y, (top + 3.4) / 2), skin, 0)
        r.rotation_euler.z = math.atan2(y / b, x / a) + math.pi / 2 + math.pi / 2
    A.lathe("core", [(.1, 3.3), (.1, 3.3)], dark)
    base = A.mesh("glass", [(a * .93 * math.cos(2 * math.pi * i / 90), b * .93 * math.sin(2 * math.pi * i / 90), z) for z in (0, 3.5) for i in range(90)],
                  A.grid_faces(90, 1, True), glow("lobby", (1, .58, .26), .55), False)
    for i in range(46):
        t = math.pi + math.pi * i / 45
        A.cube("col", (.42, .42, 3.5), (a * .97 * math.cos(t), b * .97 * math.sin(t), 1.75), dark, .02)
    A.cube("canopy", (11, 5, .35), (0, -b - 1.6, 3.7), dark, .04)
    gold = glow("sign", (1, .60, .18), 2.6)
    text("TENNIS INDOOR SENAYAN", root + "/assets/fonts/Anton-400.ttf", 1.45, (0, -b - 4.14, 4.72), gold, .05).data.space_character = 1.14
    # lampu fasad biru dan magenta dari bawah
    U = []
    for i in range(16):
        t = math.pi + math.pi * (i + .5) / 16
        x, y = (a + 2.6) * math.cos(t), (b + 2.6) * math.sin(t)
        l = spot((x, y, .3), (x * .86, y * .86, 11), (.08, .38, 1) if i % 2 else (1, .10, .62), 9000, 46, .8, .4)
        U.append((l, i))
    for x in (-4.2, -1.4, 1.4, 4.2):   # bagian tengah, dari atas kanopi
        U.append((spot((x, -b - 2.6, 4.0), (x * .9, -b * .86, 13), (.08, .38, 1) if abs(x) > 2 else (1, .10, .62), 9000, 52, .8, .4), int(x)))
    S = [(spot((sx * 15, 6, 13.5), (sx * 30, 10, 60), c, 60000, 4, .3, .2), sx * k) for sx in (-1, 1) for k, c in ((1, (.35, .6, 1)), (2, (1, .35, .8)))]
    for sx in (-1, 1):
        for k in range(4):
            x, y = sx * (12.5 + k * .4), -b - 5 - k * 7
            A.cube("pole", (.10, .10, 5.4), (x, y, 2.7), dark, 0)
            A.cube("lamp", (.55, .20, .08), (x - sx * .25, y, 5.4), glow("lamp", (1, .80, .52), 30), 0)
            A.light("SPOT", (x - sx * .25, y, 5.3), (x - sx * .9, y, 0), (1, .80, .52), 420, 1, 110)
    # pohon peneduh dari Poly Haven dan orang-orang yang datang
    import forest
    trees, _ = forest.fetch(root, "island_tree_02", ("island_tree_02_LOD1",))
    rnd = random.Random(2)
    for x, y, sc in ((-13, -23, 2.4), (13.5, -25, 2.6), (-17, -30, 2.8), (18, -32, 2.6), (-11.5, -36, 2.2), (12, -39, 2.3)):
        t = bpy.data.objects.new("tree", trees[0].data)
        bpy.context.collection.objects.link(t)
        t.location, t.scale, t.rotation_euler.z = (x, y, 0), (sc,) * 3, rnd.uniform(0, 6)
    fans = crowd(root, 48, (-6, 6), (-41, -21), "walk", lambda x, y: abs(x + 6.5) > 1.6, 8)
    fog((150, 150, 40), (0, 0, 19.5), .0045)
    cam = A.camera((-9, -44, 1.7), (0, -17, 6.5), 28, 5.6)

    def frame(f):
        q = f / 24
        k = math.exp(-((f % BEAT) / BEAT) * 3.0)
        for l, i in U:
            l.data.energy = 7000 + 7000 * k * (.5 + .5 * math.sin(q * 2 + i))
        for l, s in S:
            aim(l, (s * 16 + 18 * math.sin(q * .7 + s), 18 + 10 * math.cos(q * .5 + s), 60))
        fans(f)
        e = ss(f, 0, 144)
        cam.location = (-8.5 + 4.5 * e, -45 + 6 * e, 1.7 + 2.6 * e)
        t = Vector((0, -17, 6.4 + .4 * e))
        aim(cam, t)
        cam.data.dof.focus_distance = (cam.location - t).length
    return frame, 144


if __name__ == "__main__":
    import time

    import forest
    v = sys.argv[sys.argv.index("--") + 1:]
    root, which, out, width, samples, step = v[0], v[1], v[2], int(v[3]), int(v[4]), int(v[5])
    A.reset()
    s = forest.setup(samples, width, width * 9 // 16)
    s.eevee.volumetric_end = 120 if which == "hall" else 40
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 95
    s.render.use_persistent_data = True
    fn, n = build_hall(root) if which == "hall" else build_stage(root, which)
    n = 108 if which in ("desk", "prize") else n
    a, b = (int(v[6]), int(v[7])) if len(v) > 7 else (0, n)
    os.makedirs(out, exist_ok=True)
    k = time.time()
    for f in range(0, b):
        fn(f)
        if f >= a and (f - a) % step == 0:
            s.render.filepath = f"{out}/{f:04d}.jpg"
            if not os.path.exists(s.render.filepath):
                bpy.ops.render.render(write_still=True)
    print("DONE", round(time.time() - k), "dtk")
