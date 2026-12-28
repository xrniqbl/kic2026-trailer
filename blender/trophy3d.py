"""Piala KIC 3D utuh, dibuat mengikuti foto resmi. Tinggi 1 unit, alas di z=0, lambang menghadap -Y."""
import json
import math
import os

import bpy

import assets as A

PI = math.pi
# jari-jari cawan per ketinggian, diukur dari siluet piala asli
CUP = [(.16, .118), (.20, .100), (.26, .076), (.32, .064), (.38, .064), (.44, .078), (.50, .118), (.56, .158), (.62, .190),
       (.68, .222), (.74, .246), (.80, .262), (.86, .270), (.93, .272), (1.0, .268)]
FOOT = [(.028, .164), (.10, .150), (.15, .138), (.20, .117), (.25, .085), (.30, .066), (.36, .058)]


def lerp(pts, x):
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def smooth(pts, x, w=.022):
    return sum(lerp(pts, x + w * k) for k in (-1, -.5, 0, .5, 1)) / 5


def twist(z):
    return 1.75 * (1 - min(1, max(0, (z - .16) / .62))) ** 1.6


def polar(a, r, z):
    return r * math.cos(a), r * math.sin(a), z


def flat(contours, depth, bevel, material, name):
    """Kontur 2D (dengan lubang) menjadi pelat timbul."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = depth, bevel, 2, -bevel
    for c in contours:
        s = cu.splines.new("POLY")
        s.points.add(len(c) - 1)
        for p, (x, y) in zip(s.points, c):
            p.co = (x, y, 0, 1)
        s.use_cyclic_u = True
    cu.materials.append(material)
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    return o


def build(emblem_json, petals=11):
    root = bpy.data.objects.new("trophy3d", None)
    bpy.context.collection.objects.link(root)
    gold = A.mat("tgold", (.90, .60, .18), 1, .25)
    bright = A.mat("tbright", (.95, .70, .28), 1, .18)
    groove = A.mat("tgroove", (.36, .15, .02), 1, .42)
    white = A.mat("twhite", (.80, .78, .75), 0, .30)
    seam = A.mat("tseam", (.30, .28, .27), 0, .6)
    parts = [A.lathe("base", [(0, 0), (.158, 0), (.166, .008), (.165, .040), (.160, .046)], white),
             A.lathe("band", [(.158, .046), (.167, .049), (.165, .092), (.157, .096)], gold),
             A.lathe("foot", [(smooth(FOOT, z), z) for z in [.094 + .27 * i / 40 for i in range(41)]], white),
             A.lathe("inside", [(smooth(CUP, z) - .022, z) for z in [.40 + .40 * i / 40 for i in range(41)]] + [], gold)]

    nu, nv = 26, 110
    for k in range(petals):
        a0 = 2 * PI * k / petals - PI / 2 - .12
        half = PI / petals * 1.32

        def point(u, t, lift=0.0):
            q = (u + 1) / 2
            top = .795 + .205 * (1 - q ** 1.7)          # gigi miring: runcing di kiri, turun melengkung ke kanan
            if k % 2:
                top -= .030 * (1 - q)
            z = .165 + (top - .165) * t
            high = max(0, z - .76)
            narrow = min(1, .42 + z * 1.1)
            a = a0 + PI / petals * u * 1.32 * narrow - twist(z) - high * (1 - q) * .85 + high * .25
            r = smooth(CUP, z) - .026 * u * min(1, .30 + 1.1 * z) + .010 * math.cos(u * PI * 1.0) + .0035 * math.cos(u * PI * 4) * max(0, 1 - z / .62)
            r += high * .10 * (1 - q) + lift
            return polar(a, r, z)

        v = [point(i / nu * 2 - 1, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
        p = A.mesh(f"petal{k}", v, A.grid_faces(nu, nv), gold)
        s = p.modifiers.new("s", "SOLIDIFY")
        s.thickness, s.offset = .010, -1
        b = p.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method = .0028, 2, "ANGLE"
        parts.append(p)
        # guratan bergaya sirkuit seperti di piala asli
        for path in ([(-.55, .62), (-.55, .78), (-.38, .82), (-.38, .95)], [(-.15, .50), (-.15, .72), (.02, .76), (.02, .93)],
                     [(.35, .56), (.35, .70), (.20, .74), (.20, .84)]):
            pts = []
            for (u0, t0), (u1, t1) in zip(path, path[1:]):
                n = 14
                pts += [(u0 + (u1 - u0) * i / n, t0 + (t1 - t0) * i / n) for i in range(n)]
            cu = bpy.data.curves.new("line", "CURVE")
            cu.dimensions, cu.bevel_depth = "3D", .0011
            sp = cu.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for q, (u, t) in zip(sp.points, pts):
                q.co = (*point(u, t, .0002), 1)
            cu.materials.append(groove)
            o = bpy.data.objects.new("line", cu)
            bpy.context.collection.objects.link(o)
            parts.append(o)

    # cakar hias di kaki putih
    W = [(0, .42), (.12, .34), (.24, .40), (.34, .62), (.42, 1.0), (.47, .70), (.56, .60), (.64, .74), (.72, .50), (.80, .24), (.90, .11), (1, .02)]
    for k in range(6):
        a0 = 2 * PI * k / 6 - PI / 2
        nu2, nv2 = 16, 70
        v = []
        for j in range(nv2 + 1):
            s = j / nv2
            z = .335 - .225 * s
            r0 = smooth(FOOT, z)
            w = .036 * lerp(W, s)
            for i in range(nu2 + 1):
                u = i / nu2 * 2 - 1
                dome = (1 - u * u) ** .5 * .013 + .0035 * math.cos(u * PI * 2.5) * (.25 < s < .75) * (1 - abs(u))
                a = a0 + u * w / r0 - .55 * (1 - min(1, s / .55)) ** 2
                v.append(polar(a, r0 + dome * (1 - .5 * s) - .002, z))
        parts.append(A.mesh(f"claw{k}", v, A.grid_faces(nu2, nv2), bright))
        g = A.mesh(f"gem{k}", [], [], bright)
        bpy.data.objects.remove(g)
    for k in range(36):
        a = 2 * PI * (k + .5) / 36
        cu = bpy.data.curves.new("rib", "CURVE")
        cu.dimensions, cu.bevel_depth = "3D", .0007
        sp = cu.splines.new("POLY")
        sp.points.add(12)
        for i, q in enumerate(sp.points):
            z = .098 + .17 * i / 12
            q.co = (*polar(a, smooth(FOOT, z), z), 1)
        cu.materials.append(seam)
        o = bpy.data.objects.new("rib", cu)
        bpy.context.collection.objects.link(o)
        parts.append(o)

    # tulisan timbul di pita, melingkar penuh
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = "CHAMPIONSHIP   HONOR OF KINGS   " * 2
    cu.font = bpy.data.fonts.load(os.path.join(os.path.dirname(emblem_json), "..", "fonts", "Anton-400.ttf"))
    cu.size, cu.extrude, cu.space_character = .040, .002, 1.12
    tmp = bpy.data.objects.new("txt", cu)
    bpy.context.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    width = max(c.co.x for c in me.vertices)
    for c in me.vertices:
        x, y, z = c.co
        c.co = polar(-PI / 2 - .62 + x / width * 2 * PI * .99, .1665 + z, .0555 + y)
    me.materials.clear()
    me.materials.append(bright)
    bpy.data.objects.remove(tmp)
    t = bpy.data.objects.new("bandtext", me)
    bpy.context.collection.objects.link(t)
    parts.append(t)

    # lambang KIC di depan cawan
    E = json.load(open(emblem_json))
    # pelat dilengkungkan mengikuti dinding cawan supaya menempel dari semua sudut
    k, z0 = .225, .655
    back = flat([E["outline"]], .020 / k, .003 / k, gold, "plate")
    front = flat(E["shapes"], .005 / k, .0018 / k, bright, "relief")
    bpy.context.view_layer.update()
    for o, lift in ((back, .012), (front, .036)):
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        for c in me.vertices:
            x, y, d = (v * k for v in c.co)
            z = z0 + y * .91
            q = smooth(CUP, z) + lift + d
            c.co = polar(-PI / 2 + x / (smooth(CUP, z0) + .03), q, z)
        bpy.data.objects.remove(o)
        n = bpy.data.objects.new("emblem", me)
        bpy.context.collection.objects.link(n)
        parts.append(n)
    for p in parts:
        p.parent = root
    return root
