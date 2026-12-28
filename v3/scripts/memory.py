"""Lorong kenangan: hero berjalan di aula berlengkung, foto komunitas beterbangan, kamera mengitarinya.

Semua dalam satu adegan 3D, jadi foto dan hero ikut terpantul di lantai.
Pakai: blender -b v3/hero_test.blend --python memory.py -- <folder_proyek> <keluaran> <lebar> <sampel> <langkah> [bab,bab]
"""
import glob
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "blender")]
import bpy
from mathutils import Euler, Matrix, Vector

import assets as A

F0, N = 42, 252          # frame hero pertama, panjang tiap bab
BAR = 36                 # satu bar lagu = 36 frame
HALF, STEP, SPRING, TOP = 5.6, 4.0, 4.3, 7.4   # setengah lebar aula, jarak kolom, tinggi awal lengkung, puncak
FEAT = (("kis31_18", "kis8_22", "kis31_27", "kis8_16", "kis31_37", "kis8_24", "kis31_25"),
        ("kct_42", "kct_10", "kctcam2_25", "kct_37", "kct_44", "kctcam2_28", "kctwin_02"),
        ("bkc_29", "bkc2_14", "bkc_41", "bkc2_03", "bkc_43", "bkc_45", "bkcall_03"))
POOL = ("kis", "kct", "bkc")
MOOD = (dict(win=(1.0, .50, .20), low=(1.5, .52, .14), high=(.10, .07, .32), cloud=(1.25, .50, .34), end=(1.0, .66, .34), rim=(.50, .42, 1.0), fog=(.90, .74, .86)),
        dict(win=(.20, .45, 1.0), low=(.22, .62, 1.5), high=(.03, .05, .26), cloud=(.62, .24, .62), end=(.62, .80, 1.0), rim=(1.0, .26, .22), fog=(.62, .76, 1.0)),
        dict(win=(1.0, .62, .22), low=(1.7, .80, .20), high=(.22, .07, .10), cloud=(1.5, .78, .34), end=(1.0, .80, .46), rim=(1.0, .60, .26), fog=(1.0, .84, .64)))


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def out(x):
    x = min(1., max(0., x))
    return 1 - (1 - x) ** 4


def merge(name, parts, material):
    v, f = [], []
    for pv, pf in parts:
        k = len(v)
        v += pv
        f += [tuple(i + k for i in q) for q in pf]
    return A.mesh(name, v, f, material)


def turned(profile, x, y, seg=28):
    v = [(x + r * math.cos(2 * math.pi * i / seg), y + r * math.sin(2 * math.pi * i / seg), z) for r, z in profile for i in range(seg)]
    return v, A.grid_faces(seg, len(profile) - 1, True)


def sweep(path, frame, section):
    """Tarik penampang (daftar titik 2D) sepanjang lintasan; frame(i) memberi dua sumbu penampang."""
    v = []
    for i, p in enumerate(path):
        a, b = frame(i)
        v += [tuple(p + a * s + b * t) for s, t in section]
    n = len(section)
    return v, A.grid_faces(n, len(path) - 1, True)


def box(w, h):
    return [(-w, -h), (w, -h), (w, h), (-w, h)]


def stone(name, color, rough, scale, bump):
    m = A.mat(name, color, 0, rough)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    c, t, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Distortion"].default_value = scale, 9, .8
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .35, .72
    r.color_ramp.elements[0].color = (*(k * .55 for k in color), 1)
    r.color_ramp.elements[1].color = (*(min(1, k * 1.5) for k in color), 1)
    u = n.new("ShaderNodeBump")
    u.inputs["Strength"].default_value, u.inputs["Distance"].default_value = bump, .02
    l.new(c.outputs["Object"], t.inputs["Vector"])
    l.new(t.outputs[0], r.inputs[0])
    l.new(r.outputs[0], b.inputs["Base Color"])
    l.new(t.outputs[0], u.inputs["Height"])
    l.new(u.outputs[0], b.inputs["Normal"])
    return m


def floor_material():
    """Marmer gelap mengilap dengan garis emas di sambungan ubin."""
    m = stone("m_floor", (.020, .019, .026), .10, 1.3, .02)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket
    c, k = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexBrick")
    k.offset, k.squash = 0, 1
    for key, v in (("Scale", 1), ("Mortar Size", .012), ("Mortar Smooth", 0), ("Brick Width", 2), ("Row Height", 2)):
        k.inputs[key].default_value = v
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[7].default_value = (.70, .42, .14, 1)
    l.new(c.outputs["Object"], k.inputs["Vector"])
    l.new(k.outputs["Fac"], mix.inputs[0])
    l.new(src, mix.inputs[6])
    l.new(mix.outputs[2], b.inputs["Base Color"])
    l.new(k.outputs["Fac"], b.inputs["Metallic"])
    return m


def hall(y0, y1):
    """Aula sepanjang y0..y1: kolom, lengkung, lis emas, jendela bercahaya, lantai marmer."""
    wall = stone("m_stone", (.115, .100, .098), .62, 1.7, .35)
    gold = A.mat("m_gold", (.78, .47, .15), 1, .28)
    cols, trims, ribs, lines = [], [], [], []
    ys = [y0 + STEP * i for i in range(int((y1 - y0) / STEP) + 1)]
    body = [(.44, 0), (.44, .30), (.36, .36), (.30, .46), (.27, 2.0), (.255, SPRING - .55), (.30, SPRING - .42), (.38, SPRING - .20), (.46, SPRING - .12), (.46, SPRING)]
    ring = lambda r, z, h=.035: [(r - .03, z - h), (r + .02, z - h * .6), (r + .02, z + h * .6), (r - .03, z + h)]
    m = 40
    for y in ys:
        for sx in (1, -1):
            cols.append(turned(body, sx * HALF, y))
            for r, z in ((.40, .34), (.30, .50), (.29, SPRING - .50), (.47, SPRING - .06)):
                trims.append(turned(ring(r, z), sx * HALF, y))
        path = [Vector((HALF * math.cos(math.pi * i / m), y, SPRING + (TOP - SPRING) * math.sin(math.pi * i / m))) for i in range(m + 1)]
        nor = lambda i, p=path: Vector((p[i].x / HALF ** 2, 0, (p[i].z - SPRING) / (TOP - SPRING) ** 2 + 1e-6)).normalized()
        ribs.append(sweep(path, lambda i, g=nor: (g(i), Vector((0, 1, 0))), box(.17, .24)))
        for dy in (-.17, .17):
            trims.append(sweep([p - nor(i) * .175 + Vector((0, dy, 0)) for i, p in enumerate(path)], lambda i, g=nor: (g(i), Vector((0, 1, 0))), box(.016, .022)))
    # lengkung samping di antara kolom, dengan dinding di atasnya
    k = 20
    face, bars, rise = [], [], 1.25
    for y in ys[:-1]:
        for sx in (1, -1):
            w = STEP / 2 - .30
            arc = [Vector((sx * HALF, y + STEP / 2 - w * math.cos(math.pi * i / k), SPRING - .10 + rise * math.sin(math.pi * i / k))) for i in range(k + 1)]
            v = [tuple(p) for p in arc] + [(p.x, p.y, TOP) for p in arc]
            f = [(i, i + 1, k + 2 + i, k + 1 + i) for i in range(k)]
            face.append((v, f))
            trims.append(sweep(arc, lambda i, s=sx, a=arc, c=y + STEP / 2: (Vector((s, 0, 0)), (a[i] - Vector((a[i].x, c, SPRING - .10))).normalized()), box(.10, .035)))
            # kisi jendela: dua tiang, dua palang, dan cincin di puncak
            x, c = sx * (HALF + .32), y + STEP / 2
            for dy in (-w / 3, w / 3):
                top = SPRING - .10 + rise * math.sqrt(1 - (dy / w) ** 2)
                bars.append(sweep([Vector((x, c + dy, 0)), Vector((x, c + dy, top))], lambda i: (Vector((1, 0, 0)), Vector((0, 1, 0))), box(.05, .035)))
            for z in (1.35, SPRING - .10):
                bars.append(sweep([Vector((x, c - w, z)), Vector((x, c + w, z))], lambda i: (Vector((1, 0, 0)), Vector((0, 0, 1))), box(.05, .035)))
            hoop = [Vector((x, c + .40 * math.cos(math.pi * i / 16), SPRING + .42 + .40 * math.sin(math.pi * i / 16))) for i in range(33)]
            bars.append(sweep(hoop, lambda i, a=hoop, o=Vector((x, c, SPRING + .42)): (Vector((1, 0, 0)), (a[i] - o).normalized()), box(.045, .03)))
    # langit-langit
    v = [(HALF * 1.01 * math.cos(math.pi * i / m), y, SPRING + (TOP + .12 - SPRING) * math.sin(math.pi * i / m)) for y in (y0, y1) for i in range(m + 1)]
    merge("columns", cols, wall)
    merge("ribs", ribs, wall).data.polygons.foreach_set("use_smooth", [False] * (len(ys) * m * 4))
    merge("spandrel", face, wall)
    merge("vault", [(v, [(i, i + 1, m + 2 + i, m + 1 + i) for i in range(m)])], stone("m_vault", (.085, .075, .095), .8, 1.2, .3))
    merge("trims", trims, gold)
    merge("bars", bars, A.mat("m_bars", (.030, .024, .022), .6, .45))
    A.mesh("floor", [(-12, y0, 0), (12, y0, 0), (12, y1, 0), (-12, y1, 0)], [(0, 1, 2, 3)], floor_material(), False)
    # cahaya di balik lengkung samping
    win = bpy.data.materials.new("m_win")
    win.use_nodes = True
    n, l = win.node_tree.nodes, win.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Specular IOR Level"].default_value = 0
    c, sp, h = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeMapRange")
    h.inputs["From Max"].default_value = 6.5
    mp, cl, cr = n.new("ShaderNodeMapping"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
    mp.inputs["Scale"].default_value = (1, .16, .42)
    cl.inputs["Scale"].default_value, cl.inputs["Detail"].default_value, cl.inputs["Distortion"].default_value = 1.5, 8, .6
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = .44, .68
    grad, mix, low = n.new("ShaderNodeMix"), n.new("ShaderNodeMix"), n.new("ShaderNodeRGB")
    grad.data_type = mix.data_type = "RGBA"
    grad.name, mix.name, low.name = "sky", "cloud", "low"
    l.new(c.outputs["Object"], sp.inputs[0])
    l.new(sp.outputs["Z"], h.inputs["Value"])
    l.new(c.outputs["Object"], mp.inputs[0])
    l.new(mp.outputs[0], cl.inputs["Vector"])
    l.new(cl.outputs[0], cr.inputs[0])
    l.new(h.outputs[0], grad.inputs[0])
    l.new(low.outputs[0], grad.inputs[6])
    l.new(cr.outputs[0], mix.inputs[0])
    l.new(grad.outputs[2], mix.inputs[6])
    l.new(mix.outputs[2], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    for sx in (1, -1):
        A.mesh("win", [(sx * 9, y0, 0), (sx * 9, y1, 0), (sx * 9, y1, 7), (sx * 9, y0, 7)], [(0, 1, 2, 3)], win, False)
    # gerbang cahaya di kedua ujung
    end = A.mat("m_end", (0, 0, 0), 0, 1, (1, .7, .4), 2.2)
    for y in (y0 + .1, y1 - .1):
        v = [(HALF * math.cos(math.pi * i / m), y, SPRING + (TOP - SPRING) * math.sin(math.pi * i / m)) for i in range(m + 1)] + [(-HALF, y, 0), (HALF, y, 0)]
        A.mesh("end", v, [tuple(range(m + 3))], end, False)
    return win, end


def photo_object(path, height):
    img = bpy.data.images.load(path, check_existing=True)
    asp = img.size[0] / img.size[1]
    if asp < 1:
        height *= 1.28
    w, h, b = height * asp / 2, height / 2, height * .018
    name = "ph_" + os.path.basename(path)[:-4]
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        n, l = m.node_tree.nodes, m.node_tree.links
        q, t, g = n["Principled BSDF"], n.new("ShaderNodeTexImage"), n.new("ShaderNodeGamma")
        t.image = img
        g.inputs[1].default_value = 1.08
        l.new(t.outputs[0], g.inputs[0])
        l.new(g.outputs[0], q.inputs["Emission Color"])
        q.inputs["Base Color"].default_value = (0, 0, 0, 1)
        q.inputs["Emission Strength"].default_value = 1.05
        q.inputs["Specular IOR Level"].default_value = 0      # foto tidak memantulkan lampu
    nx = 8                       # sedikit melengkung seperti kertas
    bend = lambda x: .07 * height * (x / w) ** 2
    v = [(-w + 2 * w * i / nx, -bend(-w + 2 * w * i / nx), z) for z in (-h, h) for i in range(nx + 1)]
    f = [(i, i + 1, nx + 2 + i, nx + 1 + i) for i in range(nx)]
    W = w + b
    k = len(v)
    v += [(-W + 2 * W * i / nx, .012 - bend(min(w, max(-w, -W + 2 * W * i / nx))), z) for z in (-h - b, h + b) for i in range(nx + 1)]
    f += [(k + i, k + i + 1, k + nx + 2 + i, k + nx + 1 + i) for i in range(nx)]
    o = A.mesh("photo", v, f, m)
    gold = bpy.data.materials.get("m_frame") or A.mat("m_frame", (.42, .27, .10), .9, .48, (1, .62, .24), .16)
    o.data.materials.append(gold)
    uv = o.data.uv_layers.new(name="uv")
    for p in o.data.polygons:
        p.material_index = int(p.vertices[0] >= k)
        for li in p.loop_indices:
            c = o.data.vertices[o.data.loops[li].vertex_index].co
            uv.data[li].uv = ((c.x + w) / (2 * w), (c.z + h) / (2 * h))
    return o


def flow(q):
    """Jarak tempuh foto (meter) pada frame q: arus tetap ditambah dorongan di setiap ketukan."""
    b = q / 9
    n = math.floor(b)
    return q * .105 + .62 * (n + out(b - n))


def camera(ch, q, h):
    """Posisi, sasaran, dan kemiringan kamera pada frame bab q; h = pinggul hero yang dihaluskan."""
    u = q / (N - 1)
    e = .35 * u + .65 * ss(u)
    if ch == 0:         # dari belakang, logo di jubah terlihat, lalu naik perlahan
        a, d, z = math.radians(207 - 40 * e), 4.9 - .75 * e, -.42 + .85 * e
    elif ch == 1:       # memimpin di depan hero
        a, d, z = math.radians(-34 + 62 * e), 4.0 + .15 * math.sin(math.pi * u), .12 - .30 * e
    else:               # mengitari dari belakang samping ke depan
        a, d, z = math.radians(152 - 126 * e), 4.35 - .35 * math.sin(math.pi * u), -.25 + .45 * e
    hand = Vector((math.sin(q * .047), math.sin(q * .061 + 1), math.sin(q * .053 + 2))) * .022
    p = h + Vector((math.sin(a) * d, -math.cos(a) * d, z)) + hand
    return p, h + Vector((0, 0, .30)), math.radians(1.3 * math.sin(q * .021 + ch))


def main():
    v = sys.argv[sys.argv.index("--") + 1:]
    root, dst, width, samples, step = v[0], v[1], *(int(x) for x in v[2:5])
    chapters = [int(x) for x in v[5].split(",")] if len(v) > 5 else [0, 1, 2]
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples, s.eevee.use_raytracing = samples, True
    s.eevee.volumetric_tile_size, s.eevee.volumetric_samples = "8", 48
    s.eevee.shadow_resolution_scale = .5
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = width, width * 9 // 16, 100
    s.render.film_transparent = False
    s.render.use_persistent_data = True
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 95
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .45
    for o in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA") or o.name.startswith("Plane")]:
        bpy.data.objects.remove(o)
    w = s.world or bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .045, .08, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .30
    q = bpy.data.materials["h_hair"].node_tree.nodes["Principled BSDF"]
    q.inputs["Roughness"].default_value, q.inputs["Specular IOR Level"].default_value = .52, .16
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")

    def hip(f):
        s.frame_set(f)
        return (rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation.copy()
    P, Q = hip(F0), hip(F0 + N - 1)
    z = (P.z + Q.z) / 2
    path = lambda q: Vector((*P.lerp(Q, q / (N - 1)).xy, z))
    print("JALAN", [round(x, 2) for x in P], [round(x, 2) for x in Q])
    y1 = math.ceil((P.y + 34) / STEP) * STEP
    win, end = hall(y1 - STEP * math.ceil((y1 - Q.y + 38) / STEP), y1)
    fogm = A.mat("m_fog", (1, 1, 1))
    nt = fogm.node_tree
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Density"].default_value, vol.inputs["Anisotropy"].default_value = .0075, .45
    o = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    for l in list(o.inputs["Surface"].links):
        nt.links.remove(l)
    nt.links.new(vol.outputs[0], o.inputs["Volume"])
    A.cube("fog", (20, 90, 9), (0, (P.y + Q.y) / 2, 4.4), fogm, 0)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.lens = 26
    cam.data.dof.use_dof, cam.data.dof.aperture_fstop = True, 2.4
    lights = []
    for i in range(6):          # berkas cahaya dari lengkung samping
        sx = 1 if i % 2 else -1
        y = P.y - 2 - i * 4.0 + STEP / 2
        o = A.light("SPOT", (sx * 8.6, y + 1.2, 6.0), (-sx * .6, y - .6, 0), (1, 1, 1), 4200, 1, 24)
        o.data.spot_blend, o.data.shadow_soft_size = .35, .10
        lights.append(o)
    ups = []
    for i in range(7):          # cahaya hangat dari lis atas menyapu langit-langit
        y = P.y + 14 - i * 8
        o = A.light("AREA", (0, y, SPRING - .6), (0, y, 9), (1, 1, 1), 420, 1)
        o.data.shape, o.data.size, o.data.size_y = "RECTANGLE", 7.5, 7.5
        o.data.use_shadow, o.data.volume_factor = False, 0
        ups.append(o)
    key = A.light("AREA", (0, 0, 3), (0, 0, 1), (1, .88, .74), 130, 1.3)
    rim = A.light("AREA", (0, 0, 3), (0, 0, 1), (1, 1, 1), 330, 1.2)
    rim2 = A.light("AREA", (0, 0, 3), (0, 0, 1), (1, 1, 1), 200, 1.2)
    for o in (key, rim, rim2):      # lampu hero tidak menerangi kabut
        o.data.volume_factor = 0
    key.data.energy = 190
    files = {os.path.basename(f)[:-4]: f for f in sorted(glob.glob(root + "/assets/photos/*.jpg"))}
    began = time.time()
    for ch in chapters:
        for o in [o for o in bpy.data.objects if o.name.startswith("photo")]:
            bpy.data.objects.remove(o)
        md = MOOD[ch]
        k = win.node_tree.nodes
        k["low"].outputs[0].default_value = (*md["low"], 1)
        k["sky"].inputs[7].default_value, k["cloud"].inputs[7].default_value = (*md["high"], 1), (*md["cloud"], 1)
        end.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*md["end"], 1)
        vol.inputs["Color"].default_value = (*md["fog"], 1)
        for i, o in enumerate(lights):
            o.data.color = md["win"] if ch != 1 or i % 2 else md["rim"]
        for o in ups:
            o.data.color = [.5 + .5 * c for c in md["win"]]
        rim.data.color, rim2.data.color = md["rim"], md["win"]
        rnd = random.Random(11 + ch)
        names = [n for n in files if n.startswith(POOL[ch])]
        side_cam = -1 if ch == 2 else 0
        fly = []
        for i in range(48):
            sx = 1 if i % 2 else -1
            near = ch == 2
            x = sx * rnd.uniform(1.9 if not near else 2.3, 4.6)
            fly.append((photo_object(files[names[(i * 7) % len(names)]], rnd.uniform(.62, 1.05)), x, -40 + i / 48 * 76 + rnd.uniform(-.6, .6),
                        rnd.uniform(.75, 3.9), rnd.uniform(-.35, .35), rnd.uniform(-.14, .14), rnd.random() * 6))
        feat = [photo_object(files[n], .98) for n in FEAT[ch]]
        cams = {}
        for q in range(-1, N + 1):
            f = F0 + q
            h = path(q)
            p, t, roll = camera(ch, q, h)
            m = (t - p).to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(roll, 3, "Z")
            m = Matrix.LocRotScale(p, m.to_quaternion(), None)
            cams[q] = m
            cam.location = p
            turn = m.to_quaternion()      # kuaternion: sudut Euler melompat 180 derajat saat kamera tegak lurus
            if cam.rotation_mode == "QUATERNION" and cam.rotation_quaternion.dot(turn) < 0:
                turn.negate()
            cam.rotation_mode, cam.rotation_quaternion = "QUATERNION", turn
            cam.data.dof.focus_distance = (h - p).length
            cam.data.dof.keyframe_insert("focus_distance", frame=f)
            for k in ("location", "rotation_quaternion"):
                cam.keyframe_insert(k, frame=f)
            view = (t - p).normalized()
            left = Vector((0, 0, 1)).cross(view).normalized()
            for o, off in ((key, -view * 2.6 + left * 1.7 + Vector((0, 0, 1.5))), (rim, view * 2.2 - left * 2.0 + Vector((0, 0, 1.6))), (rim2, view * 1.8 + left * 2.3 + Vector((0, 0, 1.1)))):
                o.location = h + off
                face(o, (Vector((0, 0, .35)) - off).to_track_quat("-Z", "Y").to_euler())
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("rotation_euler", frame=f)
            fl = flow(q)
            for o, x, y, zz, yaw, tilt, ph in fly:
                c = Vector((h.x + x, h.y + y + fl, zz + .10 * math.sin(q * .05 + ph)))
                d = p - c
                ry = math.atan2(d.y, d.x) + math.pi / 2
                local = m.inverted() @ c
                near = -local.z
                a = ss(near, .9, 1.7) if near > 0 else 0
                if near > 0 and near < (h - p).length + .4 and abs(local.x) < .30 * near + .55 * o.dimensions.x * .5:
                    a = min(a, 0.)      # jangan menutupi hero
                key_photo(o, f, c, (.08 * math.sin(q * .04 + ph), tilt, ry + yaw + .16 * math.sin(q * .035 + ph)), max(.001, a))
            for i, o in enumerate(feat):
                k = q / BAR - i
                if not -.75 < k < 2.0:
                    key_photo(o, f, Vector((0, 0, -9)), (0, 0, 0), .001)
                    continue
                sx = -1 if (i + ch) % 2 == 0 else 1
                inn, go = out((k + .45) / .62), ss(k, .84, 1.40) ** 1.5
                if ch == 0:
                    dep = 3.45 + 13 * (1 - inn) - 2.75 * go
                    x, yy = sx * (1.40 + .4 * (1 - inn) + 1.1 * go), -.06 + .5 * (1 - inn) + .15 * go
                else:
                    dep = 3.45 - 1.2 * (1 - inn) + 9.5 * go
                    x, yy = sx * (1.40 + 2.6 * (1 - inn) + 2.6 * go), -.06 + .1 * (1 - inn) + 1.9 * go
                dep -= .06 * max(0, k)
                c = m @ Vector((x, yy + .02 * math.sin(q * .08), -dep))
                d = p - c
                ry = math.atan2(d.y, d.x) + math.pi / 2
                turn = sx * (.16 + 1.5 * (1 - inn) - .5 * go)
                key_photo(o, f, c, (.03 * math.sin(q * .07), sx * .018, ry + turn), max(.001, min(1, inn * 1.8) * (1 - ss(k, 1.34, 1.42) if ch == 0 else 1 - .9 * ss(k, 1.4, 1.9))))
        os.makedirs(f"{dst}/c{ch}", exist_ok=True)
        for q in range(0, N, step):
            s.render.filepath = f"{dst}/c{ch}/{q:04d}.jpg"
            if os.path.exists(s.render.filepath):
                continue
            s.frame_set(F0 + q)
            bpy.ops.render.render(write_still=True)
            if q // step % 21 == 0:
                print("FRAME", ch, q, round(time.time() - began), "dtk", flush=True)
    print("DONE", round(time.time() - began), "dtk")


def face(o, e):
    """Pasang rotasi yang menyambung dari frame sebelumnya; tanpa ini sudut melompat 360 derajat dan motion blur memutar gambar."""
    e = Euler(e)
    if "last" in o:
        e.make_compatible(Euler(o["last"]))
    o.rotation_euler, o["last"] = e, e[:]


def key_photo(o, f, loc, rot, size):
    o.location, o.scale = loc, (size,) * 3
    face(o, rot)
    for k in ("location", "rotation_euler", "scale"):
        o.keyframe_insert(k, frame=f)


main()
