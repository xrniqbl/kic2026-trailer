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


def picture(name, layers, strength):
    """Bahan layar LED dari satu atau dua gambar bertumpuk. Mengembalikan bahan, kekuatan, dan geseran latar."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    em, out = n.new("ShaderNodeEmission"), n.new("ShaderNodeOutputMaterial")
    em.inputs["Strength"].default_value = strength
    uv, mp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping")
    l.new(uv.outputs["UV"], mp.inputs[0])
    t = [n.new("ShaderNodeTexImage") for _ in layers]
    for q, f in zip(t, layers):
        q.image, q.extension = bpy.data.images.load(f, check_existing=True), "EXTEND"
    l.new((mp if len(layers) > 1 else uv).outputs[0 if len(layers) > 1 else "UV"], t[0].inputs[0])
    src = t[0].outputs[0]
    if len(layers) > 1:
        l.new(uv.outputs["UV"], t[1].inputs[0])
        x = n.new("ShaderNodeMix")
        x.data_type = "RGBA"
        l.new(t[1].outputs["Alpha"], x.inputs[0])
        l.new(src, x.inputs[6])
        l.new(t[1].outputs[0], x.inputs[7])
        src = x.outputs[2]
    h = n.new("ShaderNodeHueSaturation")
    h.inputs["Saturation"].default_value = 1.25
    l.new(src, h.inputs["Color"])
    l.new(h.outputs[0], em.inputs[0])
    l.new(em.outputs[0], out.inputs[0])
    return m, em.inputs["Strength"], mp.inputs["Location"]


def screen(name, m, quad, flip=False):
    """Bidang layar; quad = kiri bawah, kanan bawah, kanan atas, kiri atas dilihat dari penonton."""
    o = A.mesh(name, quad, [(0, 1, 2, 3)], m, False)
    uv = o.data.uv_layers.new(name="uv")
    for q, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        q.uv = (1 - c[0], c[1]) if flip else c
    return o


def sign(path, w, loc, strength):
    """Logo putih menyala berlatar transparan."""
    m, _, _ = picture("sign", [path], strength)
    n, l = m.node_tree.nodes, m.node_tree.links
    im = next(k for k in n if k.type == "TEX_IMAGE")
    im.extension = "CLIP"
    tr, mx = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader")
    l.new(im.outputs["Alpha"], mx.inputs[0])
    l.new(tr.outputs[0], mx.inputs[1])
    l.new(next(k for k in n if k.type == "EMISSION").outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], next(k for k in n if k.type == "OUTPUT_MATERIAL").inputs[0])
    h = w * im.image.size[1] / im.image.size[0]
    x, y, z = loc
    return screen("sign", m, [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)])


def beam(lamp, length, color, power):
    """Kerucut cahaya lembut: terang di pangkal, memudar ke ujung dan ke tepi."""
    r = math.tan(lamp.data.spot_size / 2) * length
    key = f"beam{color}{power}{length}"
    m = bpy.data.materials.get(key)
    if not m:
        m = bpy.data.materials.new(key)
        m.use_nodes, m.surface_render_method, m.use_backface_culling = True, "BLENDED", True
        n, l = m.node_tree.nodes, m.node_tree.links
        n.clear()
        c, s, f = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeLayerWeight")
        e, t, a, o = n.new("ShaderNodeEmission"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeAddShader"), n.new("ShaderNodeOutputMaterial")
        k = [n.new("ShaderNodeMath") for _ in range(6)]
        for q, op, v in zip(k, ("MULTIPLY_ADD", "POWER", "SUBTRACT", "POWER", "MULTIPLY", "MULTIPLY"), ((0, 1 / length, 1), (0, 1.7, 0), (1, 0, 0), (0, 2.2, 0), (0, 0, 0), (0, power, 0))):
            q.operation, q.use_clamp = op, op != "MULTIPLY"
            for i, x in enumerate(v):
                q.inputs[i].default_value = x
        f.inputs["Blend"].default_value = .5
        l.new(c.outputs["Object"], s.inputs[0])
        l.new(s.outputs["Z"], k[0].inputs[0])      # ruang lampu: sumbu -Z = arah berkas
        l.new(k[0].outputs[0], k[1].inputs[0])
        l.new(f.outputs["Facing"], k[2].inputs[1])
        l.new(k[2].outputs[0], k[3].inputs[0])
        l.new(k[1].outputs[0], k[4].inputs[0])
        l.new(k[3].outputs[0], k[4].inputs[1])
        l.new(k[4].outputs[0], k[5].inputs[0])
        e.inputs[0].default_value = (*color, 1)
        l.new(k[5].outputs[0], e.inputs[1])
        l.new(e.outputs[0], a.inputs[0])
        l.new(t.outputs[0], a.inputs[1])
        l.new(a.outputs[0], o.inputs[0])
    N = 40
    v = [(q * math.cos(2 * math.pi * i / N), q * math.sin(2 * math.pi * i / N), z) for q, z in ((.05, -.05), (r, -length)) for i in range(N)]
    o = A.mesh("beam", v, [(i, N + i, N + (i + 1) % N, (i + 1) % N) for i in range(N)], m)
    o.parent, o.visible_shadow = lamp, False
    return o


def pool(x, y, rx, ry, color, power):
    """Genangan cahaya sorot di lantai mengilap, bertepi lembut."""
    m = bpy.data.materials.new("pool")
    m.use_nodes, m.surface_render_method = True, "BLENDED"
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    c, g, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeVectorMath"), n.new("ShaderNodeMapRange")
    e, t, a, o = n.new("ShaderNodeEmission"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeAddShader"), n.new("ShaderNodeOutputMaterial")
    g.operation, r.interpolation_type = "LENGTH", "SMOOTHSTEP"
    for k, v in (("From Min", 1.), ("From Max", .72), ("To Min", 0.), ("To Max", power)):
        r.inputs[k].default_value = v
    e.inputs[0].default_value = (*color, 1)
    l.new(c.outputs["Object"], g.inputs[0])
    l.new(g.outputs["Value"], r.inputs["Value"])
    l.new(r.outputs[0], e.inputs[1])
    l.new(e.outputs[0], a.inputs[0])
    l.new(t.outputs[0], a.inputs[1])
    l.new(a.outputs[0], o.inputs[0])
    d = A.mesh("pool", [(math.cos(2 * math.pi * i / 64), math.sin(2 * math.pi * i / 64), 0) for i in range(64)], [tuple(range(64))], m, False)
    d.location, d.scale, d.visible_shadow = (x, y, .004), (rx, ry, 1), False


def ball(r):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=r)
    o = bpy.context.object
    m = o.data
    bpy.data.objects.remove(o)
    return m


def bar(a, b, r, m):
    """Batang neon lurus dari a ke b."""
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=r, depth=(b - a).length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(m)
    return o


def many(o, places):
    """Salin objek ke banyak tempat memakai mesh yang sama: (letak, putaran z)."""
    for loc, rz in places:
        c = o.copy()
        bpy.context.collection.objects.link(c)
        c.location, c.rotation_euler.z = loc, rz
    bpy.data.objects.remove(o)


def join(parts, name):
    with bpy.context.temp_override(active_object=parts[0], object=parts[0], selected_editable_objects=parts, selected_objects=parts):
        bpy.ops.object.convert(target="MESH")
        bpy.ops.object.join()
    parts[0].name = name
    return parts[0]


def blinder(body, lamp):
    """Lampu ambar enam mata, menghadap penonton."""
    q = [A.cube("bl", (.44, .10, .32), (0, 0, 0), body, .015)]
    for x in (-.13, 0, .13):
        for z in (-.07, .07):
            q.append(A.cube("bl", (.105, .02, .115), (x, -.056, z), lamp, .012))
    return join(q, "blinder")


def movinghead(body, lamp):
    """Lampu sorot bergerak: alas, garpu, kepala, lensa."""
    q = [A.cube("mh", (.30, .26, .10), (0, 0, .05), body, .02)]
    for sx in (-1, 1):
        q.append(A.cube("mh", (.045, .12, .30), (sx * .135, 0, .24), body, .012))
    for r, d, y, m in ((.10, .28, .02, body), (.078, .012, -.126, lamp)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=d, location=(0, y, .30), rotation=(math.pi / 2, 0, 0))
        o = bpy.context.object
        o.data.materials.append(m)
        q.append(o)
    return join(q, "movinghead")


def chair(black, white, lamp):
    """Kursi gaming menghadap penonton: sandaran bersayap, bantal kepala, lampu kecil."""
    prof = [(.20, 0), (.25, .10), (.27, .28), (.24, .42), (.31, .52), (.29, .66), (.20, .74), (.17, .90), (.13, .97)]
    q = []
    for k, y, m in ((1., 0., black), (.72, -.055, white)):
        v = [(x * k, y, z * (1 if k == 1 else .92) + .03) for x, z in prof] + [(-x * k, y, z * (1 if k == 1 else .92) + .03) for x, z in reversed(prof)]
        o = A.mesh("ch", v, [tuple(range(len(v)))], m, False)
        a = o.modifiers.new("s", "SOLIDIFY")
        a.thickness, a.offset = .09 if k == 1 else .012, 0
        a = o.modifiers.new("b", "BEVEL")
        a.width, a.segments = .012, 2
        q.append(o)
    q.append(A.cube("ch", (.19, .06, .13), (0, -.075, .80), black, .02))
    q.append(A.cube("ch", (.055, .012, .055), (0, -.108, .81), lamp, .01))
    q.append(A.cube("ch", (.52, .50, .12), (0, -.24, -.02), black, .03))
    return join(q, "chair")


def truss(x0, x1, y, z, m, s=.32):
    """Rangka aluminium: empat pipa dan silang."""
    q = [bar((x0, y + a * s / 2, z + b * s / 2), (x1, y + a * s / 2, z + b * s / 2), .022, m) for a in (-1, 1) for b in (-1, 1)]
    n = int((x1 - x0) / s)
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        k = 1 if i % 2 else -1
        q.append(bar((a, y - s / 2, z - k * s / 2), (b, y - s / 2, z + k * s / 2), .011, m))
    return join(q, "truss")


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
    """Panggung KIC 2026 mengikuti klip lagu temanya: layar lebar, dek neon toska, tangga ambar, dua meja tim."""
    world((.004, .006, .02), 1)
    art = root + "/assets/stage/"
    floor = A.mat("floor", (.008, .009, .014), .1, .13, bump=.018, scale=2.2)
    LIP = -6.2                       # bibir depan panggung
    if view == "stage":              # penonton berdiri di lantai bawah, di depan bibir panggung
        A.cube("floor", (60, 40, .2), (0, 20 + LIP, -.1), floor, 0)
        A.cube("pit", (60, 30, .2), (0, LIP - 15, -1.25), A.mat("pit", (.01, .01, .014), 0, .7), 0)
        A.cube("lip", (60, .06, 1.15), (0, LIP - .02, -.6), A.mat("lipm", (.014, .014, .02), .4, .4), 0)
        for i in range(-11, 12):     # pita LED biru elektrik di bibir, bersambung tiap 2 meter
            A.cube("liplight", (1.96, .05, .055), (i * 2, LIP - .05, -.05), bpy.data.materials.get("e0") or glow("e0", (.08, .55, 1.0), 3.0), 0)
        apron_m = A.mat("apron_frame", (.016, .020, .030), .55, .32)
        apron_led = glow("apron_led", (.10, .58, 1.0), 2.4)
        A.cube("apron_center", (4.6, .09, .92), (0, LIP - .03, -.56), apron_m, .015)
        A.cube("apron_bar_top", (4.7, .04, .03), (0, LIP - .075, -.11), apron_led, 0)
        A.cube("apron_bar_bot", (4.7, .04, .03), (0, LIP - .075, -.99), apron_led, 0)
        for sx in (-1, 1):
            A.cube("apron_bar_side", (.03, .04, .91), (sx * 2.32, LIP - .075, -.55), apron_led, 0)
    else:
        A.cube("floor", (60, 70, .2), (0, -5, -.1), floor, 0)
    seam = A.mat("seam", (.002, .002, .003), 0, .8)
    for i in range(-7, 8):           # sambungan papan lantai
        A.cube("seam", (.012, 16, .004), (i * 1.95, 1.8, .0005), seam, 0)
    for i in range(5):
        A.cube("seam", (30, .012, .004), (0, LIP + 2.4 * (i + 1), .0005), seam, 0)
    dark, black = A.mat("rig", (.018, .018, .024), .8, .38), A.mat("blackm", (.010, .010, .014), .2, .45)
    font = root + "/assets/fonts/Anton-400.ttf"
    cyan, amber = glow("neon", (.05, .52, 1.0), 2.3), glow("amber", (.06, .38, 1.0), 2.8)
    stair_trim = glow("stairtrim", (.18, .66, 1.0), 2.2)
    blind, warm, lens_c, lens_m = glow("blind", (.82, .90, 1.0), 2.8), glow("warm", (1, .62, .30), 5), glow("lensc", (.12, .85, 1), 9), glow("lensm", (1, .05, .65), 9)
    DECK, YD, YW = 1.95, 6.2, 9.0    # tinggi dek, muka dek, layar

    # layar utama
    mw, w_e, w_loc = picture("wall", [art + "wall_bg.png", art + "wall_fg.png"], 1.)
    WW, WH, z0 = 21.0, 4.2, DECK + .10
    screen("wall", mw, [(-WW / 2, YW, z0), (WW / 2, YW, z0), (WW / 2, YW, z0 + WH), (-WW / 2, YW, z0 + WH)])
    A.cube("wallback", (WW + 2.4, .3, WH + 1.7), (0, YW + .25, z0 + WH / 2 + .1), black, .02)
    sign(art + "sign.png", 3.4, (0, YW - .30, z0 + WH + .98), 2.2)
    # lampu ambar enam mata: satu baris di atas layar, satu lajur di tiap sisi
    many(blinder(dark, blind), [((-10.2 + 20.4 * i / 17, YW - .22, z0 + WH + .30), 0) for i in range(18)]
         + [((sx * (WW / 2 + .55), YW - .22, z0 + .45 + .74 * i), 0) for sx in (-1, 1) for i in range(6)])

    # dek atas bertepi dua garis neon, muka dek berlayar
    mp, p_e, _ = picture("panel", [art + "panel.png"], .75)
    IN_T, IN_B, OUT = 2.25, 3.05, 10.6      # bukaan tangga melebar ke bawah
    for sx in (-1, 1):
        q = lambda x, y, z, sx=sx: (sx * x, y, z)
        top = [q(IN_T, YD, DECK), q(OUT, YD, DECK), q(OUT + 1.3, YD + 1.4, DECK), q(OUT + 1.3, YW, DECK), q(IN_T, YW, DECK)]
        n = len(top)
        v = top + [(x, y, z - .10) for x, y, z in top]
        A.mesh("deck", v, [tuple(range(n))] + [tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], black, False)
        for z in (DECK + .015, DECK - .13):
            bar(q(IN_T, YD - .03, z), q(OUT, YD - .03, z), .020, cyan)
            bar(q(OUT, YD - .03, z), q(OUT + 1.3, YD + 1.37, z), .020, cyan)
        a, b, c, d = q(OUT - .15, YD + .30, .42), q(IN_B + .35, YD + .30, .42), q(IN_T + .55, YD + .04, DECK - .22), q(OUT, YD + .04, DECK - .22)
        screen("panel", mp, [a, b, c, d] if sx < 0 else [b, a, d, c], flip=sx > 0)
        A.cube("under", (OUT - IN_B + 1.0, .1, .5), (sx * (OUT + IN_B + .6) / 2, YD + .42, .25), black, 0)
        for k in (0, .16):           # neon miring di tepi bukaan tangga
            bar(q(IN_T + k, YD - .03, DECK - .13 * (k > 0)), q(IN_B + k, YD - .03, .12), .020, cyan)
        side = [q(IN_T, YD, DECK), q(IN_B, YD, 0), q(IN_B, YW, 0), q(IN_T, YW, DECK)]
        A.mesh("cheek", side, [(0, 1, 2, 3)], black, False)

        # meja tim di atas alas rendah
        cx, dw = sx * 6.55, 4.9
        A.cube("plinth", (8.0, 2.4, .20), (sx * 7.0, 4.7, .10), black, .015)
        w1, w2 = q(11.0, 3.5, .10), q(13.4, 4.4, .16)
        A.mesh("wing", [q(11.0, 3.5, 0), q(13.4, 4.4, 0), q(13.4, 5.9, 0), q(11.0, 5.9, 0), q(11.0, 3.5, .2), q(13.4, 4.4, .2), q(13.4, 5.9, .2), q(11.0, 5.9, .2)],
               [(0, 1, 5, 4), (4, 5, 6, 7), (1, 2, 6, 5)], black, False)
        bar(q(3.0, 3.48, .06), q(11.0, 3.48, .06), .016, cyan)
        bar(q(11.0, 3.48, .06), q(13.4, 4.38, .10), .016, cyan)
        A.cube("desk", (dw + .16, .85, .92), (cx, 4.45, .20 + .46), black, .02)
        A.cube("desktop", (dw + .30, 1.0, .05), (cx, 4.45, 1.145), dark, .01)
        A.cube("deskline", (dw + .26, .012, .014), (cx, 3.945, 1.15), glow("deskl", (.55, .80, 1), 2.4), 0)
        md = bpy.data.materials.get("deskart") or picture("deskart", [art + "desk.png"], 1.05)[0]
        h = dw * 360 / 2000
        screen("deskart", md, [(cx - dw / 2, 4.015, .24), (cx + dw / 2, 4.015, .24), (cx + dw / 2, 4.015, .24 + h), (cx - dw / 2, 4.015, .24 + h)])
        for x in (3.9, 5.75, 7.9, 10.2):      # lampu putih hangat di kaki alas
            A.cube("flood", (.40, .12, .17), (sx * x, 3.40, .125), dark, .02)
            A.cube("floodlamp", (.32, .014, .105), (sx * x, 3.335, .13), warm, .01)
            A.light("AREA", (sx * x, 3.28, .20), (sx * x, -3, .0), (1, .74, .44), 16, .3).data.use_shadow = False
    many(chair(black, A.mat("chairw", (.42, .47, .55), .1, .35), glow("chl", (.85, .95, 1), 5)), [((sx * 6.55 + (i - 2) * .95, 5.35, .52), 0) for sx in (-1, 1) for i in range(5)])

    # tangga biru elektrik dari lantai ke dek (mengikuti referensi stage KIC)
    N = 11
    for i in range(N):
        t = i / N
        z, y = DECK * (i + 1) / N, YD - .55 + (YW - YD + .2) * t
        w = IN_B - .12 + (IN_T - IN_B) * (i + 1) / N
        A.cube("step", (2 * w, (YW - YD + .2) / N + .03, DECK / N), (0, y + .13, z - DECK / N / 2), black, 0)
        A.cube("steplight", (2 * w - .42, .014, .022), (0, y - .034, z - .030), amber, 0)
        for sx in (-1, 1):           # aksen tipis biru es di kedua sisi tangga
            x = sx * (w - .14)
            A.cube("zig", (.025, .014, DECK / N), (x, y - .036, z - DECK / N / 2), stair_trim, 0)
            A.cube("zig", (.11, .014, .022), (x + sx * .01, y - .036, z), stair_trim, 0)

    # rangka atap dan lampu sorot
    for y, z in ((3.0, 8.0), (7.6, 8.2)):
        truss(-13, 13, y, z, dark)
    P, heads = [], []
    for i in range(16):              # berkas toska dari rangka, menyebar ke luar
        x = -11.6 + 23.2 * i / 15
        o = spot((x, 7.4, 7.85), (x * 1.5, 0, 0), (.06, .75, 1), 2600, 7, .18, .05)
        o.data.use_shadow = False
        P.append((o, "top", i))
        heads.append(((x, 7.45, 7.62), math.pi))
    for i, x in enumerate((-12.2, -11.4, 11.4, 12.2)):      # dari sisi layar
        o = spot((x, 8.4, 3.0 + .9 * (i % 2)), (x * 2, -2, 6), (.06, .70, 1), 2200, 8, .18, .05)
        o.data.use_shadow = False
        P.append((o, "side", i))
        heads.append(((x, 8.45, 2.75 + .9 * (i % 2)), 0))
    for i, x in enumerate((-10.9, -3.4, 3.4, 10.9)):        # dari alas meja ke atas
        o = spot((x, 3.55, .55), (x * .8, 6, 6), (.05, .85, 1), 1500, 9, .2, .05)
        o.data.use_shadow = False
        P.append((o, "low", i))
        heads.append(((x, 3.65, .20), 0))
    many(movinghead(dark, lens_c), heads)
    for o, kind, _ in P:             # berkas cahaya: kerucut lembut yang ikut arah lampunya
        beam(o, {"top": 9.5, "side": 9, "low": 7}[kind], (.0, .50, .80), {"top": .55, "side": .75, "low": .60}[kind])
    for x, w in ((-4.5, .9), (4.5, .55)):      # rona ungu di atas layar
        o = spot((x, 6.6, 9.6), (x * 1.3, 9.4, 5.2), (.55, .05, .9), 5200, 95, 1, .3)
        o.data.use_shadow = False
        beam(o, 5.5, (.42, .02, .62), .10 * w)
    for x in (-5.6, 5.8):            # dua lampu merah muda di dek
        A.mesh("mg", *(lambda b: ([tuple(v.co) for v in b.vertices], [tuple(p.vertices) for p in b.polygons]))(ball(.085)), lens_m).location = (x, YD + .1, DECK + .20)
        o = spot((x, YD, DECK + .25), (x * .75, -3.5, 0), (1, .06, .75), 2400, 52, .9, .1)
        o.data.use_shadow = False
    for x, e in ((0, 5200), (-6.2, 1500), (6.2, 1500)):     # genangan cahaya di lantai
        o = spot((x * .8, .5, 7.8), (x, -.6 if x == 0 else 1.4, 0), (.10, .95, .90) if x == 0 else (.75, 1, .85), e, 34 if x == 0 else 17, .25, .08)
        o.data.use_shadow = x == 0
    pool(0, -.5, 3.3, 2.9, (.0, .62, .62), .20)
    for sx in (-1, 1):
        pool(sx * 6.1, 1.6, 1.5, 1.0, (.62, .95, .72), .30)
    white, gold = glow("tw", (1, .97, .92), 1.5), glow("tg", (1, .50, .08), 1.9)
    if view == "desk":   # lorong 16 panji menuju panggung
        cloth = A.mat("banner", (.012, .022, .085), 0, .75, bump=.12, scale=120)
        for i in range(16):
            sx, y = (-1 if i % 2 == 0 else 1), -4.4 - (i // 2) * 2.3
            wm = i % 4 in (0, 3)
            edge = glow(f"b{int(wm)}", (1, .52, .12) if wm else (.03, .75, .95), 3.2)
            A.cube("cloth", (.05, 1.45, 4.3), (sx * 2.9, y, 2.75), cloth, .01)
            for dz in (0, 4.3):
                A.cube("bar", (.09, 1.55, .06), (sx * 2.9, y, .60 + dz), edge, 0)
            text(str(i + 1), font, 1.5, (sx * 2.86, y, 2.95), gold if wm else white, .015, (math.pi / 2, 0, -sx * math.pi / 2))
            A.light("AREA", (sx * 1.7, y + .5, 5.4), (sx * 2.9, y, 2.4), (1, .80, .60) if wm else (.55, .72, 1), 60, .6)
    # alas piala: balok hitam mengilap seperti di klip
    pm, pg, pl = A.mat("podm", (.008, .008, .011), .3, .12), A.mat("podgold", (.62, .40, .14), .95, .26), glow("e4", (.60, .75, 1), 1.6)
    A.cube("pod", (1.9, 1.5, .07), (0, 0, .625), pm, .012)                 # papan atas
    A.cube("pod", (1.72, 1.32, .47), (0, 0, .355), pm, .02)                # badan
    A.cube("pod", (2.04, 1.64, .12), (0, 0, .06), pm, .02)                 # alas
    for z, w, d in ((.578, 1.80, 1.40), (.132, 1.80, 1.40)):               # lis emas
        A.cube("podlis", (w, d, .022), (0, 0, z), pg, .006)
    A.cube("podline", (1.86, .010, .010), (0, -.752, .640), pl, 0)
    A.cube("podline", (2.00, .010, .012), (0, -.822, .035), glow("e5", (.05, .62, .95), 2.4), 0)
    for sx in (-1, 1):
        A.cube("podline", (.012, .010, .36), (sx * .78, -.664, .355), pl, 0)
        A.cube("podline", (.010, 1.46, .010), (sx * .952, 0, .640), pl, 0)
    text("KIC 2026", font, .27, (0, -.668, .352), pg, .010)
    cup = trophy3d.build(root + "/assets/logo/kic.json")
    cup.location, cup.scale = (0, 0, .66), (1.15,) * 3
    A.light("AREA", (-2.4, -2.8, 2.9), (0, 0, 1.3), (1, .84, .62), 520, 2.0)
    A.light("AREA", (2.6, -2.2, 2.0), (0, 0, 1.3), (1, .90, .78), 300, 1.8)
    A.light("AREA", (1.6, 2.6, 3.4), (0, 0, 1.4), (1, .70, .45), 260, .9)
    A.light("AREA", (-2.2, 2.2, 2.4), (0, 0, 1.3), (.45, .55, 1), 230, .9)
    fans = crowd(root, 0 if view == "desk" else 120, (-11, 11), (-14, -6.9), "cheer", lambda x, y: abs(x - (-2.2 + 1.8 * (y + 14) / 9)) > .75, 3, -1.15)
    fog((40, 44, 12), (0, -2, 5.9), .0046)
    cam = A.camera((0, -5, 1.5), (0, 0, 1.3), 40, 3.2)
    for o in bpy.data.objects:   # lampu piala tidak ikut menerangi kabut: itu bercak kotak di layar
        if o.type == "LIGHT" and o.data.type == "AREA":
            o.data.volume_factor = 0

    def frame(f):
        q = f / 24
        k = math.exp(-((f % BEAT) / BEAT) * 3.2)
        w_loc.default_value = (.012 * math.sin(q * .7), .010 * math.sin(q * .9 + 1), 0)
        w_e.default_value = .92 + .16 * k
        p_e.default_value = .62 + .22 * k
        cup.rotation_euler.z = -.55 + q * .30
        for o, kind, i in P:
            a = math.sin(q * 1.1 + i * .55)
            x = o.location.x
            aim(o, {"top": (x * 1.35 + a * 1.8, -1.5 + 2 * math.cos(q * .8 + i * .4), 0), "side": (x * 2.1, -3 + 2 * a, 5.5 + 1.5 * a), "low": (x * (.72 + .1 * a), 9, 7 + a)}[kind])
            o.data.energy = {"top": 1500, "side": 1700, "low": 900}[kind] * (.75 + .75 * k)
        fans(f)
        e = ss(f, 0, 180)
        cam.location = (-2.2 + 1.8 * e, -14.0 + 9.0 * e, 2.75 - 1.15 * e)
        t = Vector((0, 2.6 * (1 - e), 2.35 - .91 * e))
        if view == "desk":      # menyusuri meja tim
            u = f / 108
            cam.location = (-.5 + .5 * u, -22.8 + 9.5 * u, 1.35 + .25 * u)
            t = Vector((0, 0, 2.35))
        elif view == "prize":   # mengitari piala dari dekat
            u = f / 108
            a = -.95 + .75 * u
            cam.location = (2.7 * math.sin(a), -2.7 * math.cos(a), .95 + .55 * u)
            t = Vector((.55, 0, 1.40))
        aim(cam, t)
        cam.data.lens = 26 if view == "stage" else 32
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
