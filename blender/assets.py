"""Model bersama untuk trailer: piala KIC, box, podium, panggung."""
import math
import bpy
from mathutils import Vector


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.render.resolution_x, s.render.resolution_y = 1920, 1080
    s.render.fps = 24
    s.eevee.taa_render_samples = 32
    s.eevee.use_raytracing = True
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (0.012, 0.010, 0.030, 1)
    bg.inputs[1].default_value = 1.0
    return s


def mat(name, color, metal=0.0, rough=0.5, emit=None, strength=0.0, bump=0.0, scale=40):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        u = nt.nodes.new("ShaderNodeBump")
        u.inputs["Strength"].default_value = bump
        nt.links.new(n.outputs[0], u.inputs["Height"])
        nt.links.new(u.outputs[0], b.inputs["Normal"])
    return m


def mesh(name, verts, faces, material, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(material)
    return o


def grid_faces(nu, nv, wrap=False):
    w = nu if wrap else nu + 1
    return [(j * w + i, j * w + (i + 1) % w, (j + 1) * w + (i + 1) % w, (j + 1) * w + i)
            for j in range(nv) for i in range(nu)]


def lathe(name, profile, material, seg=128, fn=None):
    v = []
    for r, z in profile:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            q = r * (fn(a, z) if fn else 1)
            v.append((q * math.cos(a), q * math.sin(a), z))
    return mesh(name, v, grid_faces(seg, len(profile) - 1, True), material)


def interp(pts, x):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            t = t * t * (3 - 2 * t)
            return y0 + (y1 - y0) * t
    return pts[-1][1]


CUP = [(0.20, 0.120), (0.30, 0.088), (0.40, 0.080), (0.52, 0.125), (0.66, 0.205), (0.80, 0.245), (0.92, 0.250), (1.05, 0.235)]


def trophy():
    """Piala setinggi 1 unit: kelopak emas berpilin, kaki putih, pita emas."""
    root = bpy.data.objects.new("trophy", None)
    bpy.context.collection.objects.link(root)
    gold = mat("gold", (1.0, 0.56, 0.13), 1, 0.20, bump=0.03, scale=60)
    groove = mat("goldline", (1.0, 0.72, 0.28), 1, 0.12)
    white = mat("ceramic", (0.86, 0.85, 0.82), 0, 0.28)
    parts = []
    parts.append(lathe("base", [(0, 0), (.150, 0), (.156, .006), (.156, .045), (.150, .050)], white))
    parts.append(lathe("ring", [(.150, .050), (.160, .053), (.160, .092), (.150, .096)], gold))
    parts.append(lathe("foot", [(.150, .096), (.143, .13), (.125, .19), (.100, .26), (.082, .33), (.07, .38)], white))

    petals = 8
    nu, nv = 28, 90
    for k in range(petals):
        a0 = 2 * math.pi * k / petals
        top = 1.0 if k % 2 == 0 else 0.90
        v = []
        for j in range(nv + 1):
            t = j / nv
            z = 0.20 + (top - 0.20) * t
            twist = 1.9 * (1 - t) ** 1.5
            half = math.pi / petals * (1.75 if t > .3 else 1.0 + .75 * (t / .3))
            taper = 1 if t < .62 else max(0.0, 1 - ((t - .62) / .38) ** 2.1)
            low = min(1, t / .14)
            for i in range(nu + 1):
                u = i / nu * 2 - 1
                w = half * (0.10 + 0.90 * taper) * (0.45 + .55 * low)
                lean = 0.30 * max(0, t - .5)
                a = a0 - twist + u * w + lean
                r = interp(CUP, z)
                overlap = 0.020 * u * min(1, t * 2.2)
                ridge = 0.006 * math.cos(u * math.pi * 1.5) * (1 - .5 * t)
                r += overlap + ridge + 0.03 * max(0, t - .8) * (1 - abs(u))
                v.append((r * math.cos(a), r * math.sin(a), z - 0.03 * abs(u) * max(0, t - .5)))
        p = mesh(f"petal{k}", v, grid_faces(nu, nv), gold)
        so = p.modifiers.new("s", "SOLIDIFY")
        so.thickness = 0.008
        bv = p.modifiers.new("b", "BEVEL")
        bv.width, bv.segments = 0.0025, 2
        parts.append(p)
        for off in (-.35, .3):
            cu = bpy.data.curves.new("line", "CURVE")
            cu.dimensions = "3D"
            cu.bevel_depth = 0.0016
            sp = cu.splines.new("POLY")
            idx = int((off + 1) / 2 * nu)
            rows = range(8, int(nv * .82))
            sp.points.add(len(rows) - 1)
            for n, j in enumerate(rows):
                x, y, z = v[j * (nu + 1) + idx]
                q = 1.022
                sp.points[n].co = (x * q, y * q, z, 1)
            o = bpy.data.objects.new("line", cu)
            bpy.context.collection.objects.link(o)
            cu.materials.append(groove)
            parts.append(o)
    for k in range(6):
        a = 2 * math.pi * k / 6
        v = []
        for j in range(25):
            t = j / 24
            z = .36 - .235 * t
            w = .30 * math.sin(math.pi * min(1, .25 + t * .75)) * (1 + .5 * math.sin(t * 9)) + .02
            r = interp([(.10, .152), (.13, .147), (.19, .129), (.26, .104), (.33, .086), (.38, .078)], z)
            for i in range(9):
                u = i / 8 * 2 - 1
                v.append(((r + .006 * (1 - u * u)) * math.cos(a + u * w * .5 + .5 * (1 - t)),
                          (r + .006 * (1 - u * u)) * math.sin(a + u * w * .5 + .5 * (1 - t)), z))
        parts.append(mesh(f"claw{k}", v, grid_faces(8, 24), gold))
    for p in parts:
        p.parent = root
    return root


def cube(name, size, loc, material, bevel=0.01, parent=None):
    x, y, z = (s / 2 for s in size)
    v = [(sx * x, sy * y, sz * z) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    o = mesh(name, v, f, material, smooth=False)
    o.location = loc
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, 3
    if parent:
        o.parent = parent
    return o


def box(w=1.0, d=0.68, h=0.46):
    """Peti berengsel. Mengembalikan (root, lid); putar lid.rotation_euler.x negatif untuk membuka."""
    root = bpy.data.objects.new("box", None)
    lid = bpy.data.objects.new("lid", None)
    for o in (root, lid):
        bpy.context.collection.objects.link(o)
    lid.parent = root
    lid.location = (0, d / 2, h)
    navy = mat("navy", (0.020, 0.030, 0.13), .75, .32, bump=.12, scale=18)
    trim = mat("trim", (1.0, .60, .18), 1, .22)
    core = mat("core", (0, 0, 0), 0, 1, (.42, .30, 1.0), 14)
    seam = mat("seam", (0, 0, 0), 0, 1, (1.0, .62, .22), 9)
    t = .035
    cube("bottom", (w, d, t), (0, 0, t / 2), navy, parent=root)
    for sy in (-1, 1):
        cube("wall", (w, t, h), (0, sy * (d - t) / 2, h / 2), navy, parent=root)
    for sx in (-1, 1):
        cube("wall", (t, d, h), (sx * (w - t) / 2, 0, h / 2), navy, parent=root)
    cube("core", (w - 2 * t, d - 2 * t, .01), (0, 0, h * .55), core, 0, root)
    cube("seam", (w * .985, d * .985, .012), (0, 0, h + .001), seam, 0, root)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cube("post", (.075, .075, h + .01), (sx * (w / 2 - .02), sy * (d / 2 - .02), h / 2), trim, .012, root)
    cube("band", (w + .05, d + .05, .04), (0, 0, .024), trim, .008, root)
    # tutup: lengkung setengah silinder rendah
    seg, rise = 24, .20
    v, f = [], []
    for x in (-w / 2, w / 2):
        for i in range(seg + 1):
            a = math.pi * i / seg
            v.append((x, -d / 2 - math.cos(a) * d / 2, .02 + math.sin(a) * rise))
    n = seg + 1
    f = [(i, i + 1, n + i + 1, n + i) for i in range(seg)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    top = mesh("lidtop", v, f, navy)
    top.data.polygons[-1].use_smooth = top.data.polygons[-2].use_smooth = False
    top.parent = lid
    for x in (-w / 2 + .02, -w * .2, w * .2, w / 2 - .02):
        vv = []
        for dx in (-.03, .03):
            for i in range(n):
                a = math.pi * i / seg
                vv.append((x + dx, -d / 2 - math.cos(a) * (d / 2 + .012), .02 + math.sin(a) * (rise + .014)))
        rib = mesh("rib", vv, [(i, i + 1, n + i + 1, n + i) for i in range(seg)], trim)
        rib.modifiers.new("s", "SOLIDIFY").thickness = .02
        rib.parent = lid
    cube("lidrim", (w + .02, d + .02, .035), (0, -d / 2, .022), trim, .008, lid)
    cube("lock", (.15, .04, .17), (0, -d - .012, -.02), trim, .015, lid)
    cube("gem", (.055, .03, .055), (0, -d - .034, -.02), mat("gem", (.1, .1, .3), 0, .1, (.45, .35, 1), 7), .012, lid).rotation_euler.y = math.pi / 4
    return root, lid


def light(kind, loc, target, color, energy, size=1.0, angle=40):
    d = bpy.data.lights.new("l", kind)
    d.energy, d.color = energy, color
    if kind == "AREA":
        d.size = size
    if kind == "SPOT":
        d.spot_size, d.spot_blend, d.shadow_soft_size = math.radians(angle), .5, size * .2
    o = bpy.data.objects.new("l", d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def camera(loc, target, lens=50, fstop=2.0, focus=None):
    c = bpy.data.cameras.new("cam")
    c.lens = lens
    c.dof.use_dof = True
    c.dof.aperture_fstop = fstop
    c.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    o = bpy.data.objects.new("cam", c)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    return o
