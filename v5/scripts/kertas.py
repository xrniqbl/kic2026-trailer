"""Bahan dan benda kertas untuk versi 5: awan megamendung berlapis, lentera Kongming, langit, bulan."""
import math
import os

import bpy


def link(o):
    bpy.context.collection.objects.link(o)
    return o


def nodes(m):
    return m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def paper(name, color, glow=0.):
    """Kertas berserat dengan warna cat air yang tidak rata. glow > 0 = ikut menyala lembut."""
    m = bpy.data.materials.new(name)
    n, l, b = nodes(m)
    b.inputs["Roughness"].default_value = .95
    b.inputs["Specular IOR Level"].default_value = .1
    b.inputs["Sheen Weight"].default_value = .3
    c, t, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Distortion"].default_value = 1.4, 7, 1.5
    e = r.color_ramp.elements
    e[0].position, e[1].position = .30, .72
    e[0].color, e[1].color = (*(k * .72 for k in color), 1), (*(min(1, k * 1.22) for k in color), 1)
    l.new(c.outputs["Object"], t.inputs["Vector"])
    l.new(t.outputs[0], r.inputs[0])
    l.new(r.outputs[0], b.inputs["Base Color"])
    f, u = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
    f.inputs["Scale"].default_value, f.inputs["Detail"].default_value = 60, 8
    u.inputs["Strength"].default_value, u.inputs["Distance"].default_value = .4, .01
    l.new(c.outputs["Object"], f.inputs["Vector"])
    l.new(f.outputs[0], u.inputs["Height"])
    l.new(u.outputs[0], b.inputs["Normal"])
    if glow:
        l.new(r.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = glow
    return m


def lantern_skin(name="kulit"):
    """Kertas lentera yang diterangi api dari dalam: kuning terang di bawah, jingga tua di atas."""
    m = bpy.data.materials.new(name)
    n, l, b = nodes(m)
    c, s, r, t, x = (n.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ValToRGB", "TexNoise", "Mix"))
    e = r.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0, (1, .50, .12, 1), 1, (.30, .030, .012, 1)
    for p, k in ((.22, (1, .30, .045, 1)), (.60, (.78, .11, .018, 1))):
        e.new(p).color = k
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = 3, 6
    x.data_type, x.blend_type = "RGBA", "MULTIPLY"
    x.inputs[0].default_value = .45
    l.new(c.outputs["Generated"], s.inputs[0])
    l.new(s.outputs["Z"], r.inputs[0])
    l.new(c.outputs["Object"], t.inputs["Vector"])
    l.new(r.outputs[0], x.inputs[6])
    l.new(t.outputs[0], x.inputs[7])
    l.new(x.outputs[2], b.inputs["Emission Color"])
    b.inputs["Base Color"].default_value, b.inputs["Emission Strength"].default_value = (.35, .09, .03, 1), 1.5
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .95, .05
    return m


def light(name, color, strength):
    m = bpy.data.materials.new(name)
    b = nodes(m)[2]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*color, 1), strength
    return m


def loop(points, radius, mat, cyclic=True):
    cu = bpy.data.curves.new("garis", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", radius, 2
    s = cu.splines.new("POLY")
    s.points.add(len(points) - 1)
    s.use_cyclic_u = cyclic
    for p, q in zip(s.points, points):
        p.co = (*q, 1)
    cu.materials.append(mat)
    return link(bpy.data.objects.new("garis", cu))


def cloud(shape, mats, loc, size, flip=1, step=.05, edge=None):
    """Satu awan megamendung: enam lembar kertas bertumpuk, makin ke depan makin kecil dan terang."""
    root = link(bpy.data.objects.new("awan", None))
    root.location = loc
    if edge:      # garis emas tipis di tepi luar awan
        for c in shape[0]:
            loop([(x * size * flip, 0, y * size) for x, y in c], .0065 * size, edge).parent = root
    for k, level in enumerate(shape):
        cu = bpy.data.curves.new("awan", "CURVE")
        cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth, cu.bevel_resolution = "2D", "BOTH", .010, .004, 1
        for c in level:
            s = cu.splines.new("POLY")
            s.points.add(len(c) - 1)
            s.use_cyclic_u = True
            for p, (x, y) in zip(s.points, c):
                p.co = (x * size * flip, y * size, 0, 1)
        cu.materials.append(mats[k])
        o = link(bpy.data.objects.new("lembar", cu))
        o.parent, o.rotation_euler.x, o.location.y = root, math.pi / 2, step * size * k
    return root


def squircle(r, z, K):
    out = []
    for i in range(K):
        a = 2 * math.pi * i / K
        q = (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** -.2
        out.append((r * q * math.cos(a), r * q * math.sin(a), z))
    return out


def lantern(skin, frame, flame, photo=None, h=.9):
    """Lentera Kongming: badan kertas mengembung, rangka bambu, api kecil; foto tercetak di sisi yang menghadap kamera."""
    prof, K = [(.30, 0), (.36, .18), (.43, .45), (.46, .72), (.42, .92), (.26, 1.0)], 32
    v = [p for r, z in prof for p in squircle(r * h, z * h, K)]
    f = [(j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i) for j in range(len(prof) - 1) for i in range(K)]
    f.append(tuple((len(prof) - 1) * K + i for i in range(K)))
    me = bpy.data.meshes.new("lentera")
    me.from_pydata(v, [], f)
    me.materials.append(skin)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    o = link(bpy.data.objects.new("lentera", me))
    o.modifiers.new("s", "SUBSURF").render_levels = 1
    for r, z in ((.31, 0.), (.468, .72)):
        loop(squircle(r * h, z * h, K), .010 * h, frame).parent = o
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=.05 * h, location=(0, 0, .04 * h))
    s = bpy.context.object
    s.scale.z = 1.7
    s.data.materials.append(flame)
    s.parent = o
    if photo:
        img = bpy.data.images.load(photo, check_existing=True)
        asp = img.size[0] / img.size[1]
        w = min(.72, .50 * asp) * h
        ph, y, z = w / asp, .478 * h, .50 * h
        m = bpy.data.materials.new("foto")
        n, l, b = nodes(m)
        t = n.new("ShaderNodeTexImage")
        t.image = img
        l.new(t.outputs[0], b.inputs["Emission Color"])
        b.inputs["Base Color"].default_value, b.inputs["Emission Strength"].default_value = (0, 0, 0, 1), 1.
        b.inputs["Specular IOR Level"].default_value = 0
        me = bpy.data.meshes.new("foto")
        U = 14
        me.from_pydata([(w / 2 - w * i / U, y + .3, z - ph / 2 + ph * j / U) for j in range(U + 1) for i in range(U + 1)], [],
                       [(j * (U + 1) + i, j * (U + 1) + i + 1, (j + 1) * (U + 1) + i + 1, (j + 1) * (U + 1) + i) for j in range(U) for i in range(U)])
        me.materials.append(m)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        uv = me.uv_layers.new(name="uv")
        for q, li in zip(uv.data, me.loops):
            q.uv = (li.vertex_index % (U + 1) / U, li.vertex_index // (U + 1) / U)
        p = link(bpy.data.objects.new("foto", me))
        p.parent = o
        d = p.modifiers.new("tempel", "SHRINKWRAP")      # foto mengikuti lengkung kertas lentera
        d.target, d.wrap_method, d.use_project_y, d.use_negative_direction, d.use_positive_direction = o, "PROJECT", True, True, False
        d.offset = .012 * h
    return o


def sky(y, stops, strength=.8):
    """Lembar langit bergradasi; stops = [(tinggi 0..1, warna)]."""
    m = bpy.data.materials.new("langit")
    n, l, b = nodes(m)
    c, s, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1)
    e[1].position, e[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, k in stops[1:-1]:
        e.new(p).color = (*k, 1)
    l.new(c.outputs["Generated"], s.inputs[0])
    l.new(s.outputs["Z"], r.inputs[0])
    l.new(r.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value, b.inputs["Base Color"].default_value = strength, (0, 0, 0, 1)
    me = bpy.data.meshes.new("langit")
    me.from_pydata([(-70, y, -5), (70, y, -5), (70, y, 36), (-70, y, 36)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    return link(bpy.data.objects.new("langit", me))


def fog(center, size, density, color):
    m = bpy.data.materials.new("kabut")
    nt = m.node_tree
    v, out = nt.nodes.new("ShaderNodeVolumeScatter"), next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
    v.inputs["Color"].default_value, v.inputs["Density"].default_value, v.inputs["Anisotropy"].default_value = (*color, 1), density, .5
    for l in list(out.inputs["Surface"].links):
        nt.links.remove(l)
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    bpy.context.object.scale = size
    bpy.context.object.data.materials.append(m)


GESER = float(os.environ.get("GESER", "0"))      # .5 = gambar di antara dua frame, untuk film 48 gambar per detik


def ke(s, x):
    """Pindah ke waktu x; boleh pecahan."""
    s.frame_set(math.floor(x), subframe=x - math.floor(x))


def urut(s, dst, q0, q1, step):
    """Gambar yang harus dirender: (berkas, waktu dalam frame 24fps). Yang sudah ada atau sudah terunduh dilewati."""
    if not os.environ.get("FILM60"):
        J = [(f"{dst}/{f:04d}.jpg", f + GESER) for f in range(q0, q1, step)]
    else:
        s.render.motion_blur_shutter = .22           # setengah lama tampil satu gambar di 60 gambar per detik
        a, b = (math.ceil(q * 2.5 - 1e-6) for q in (q0, q1))
        J = [(f"{dst}/{j:05d}.jpg", round(j * .4, 4)) for j in sorted(range(a, b, step), key=lambda j: (j % 5 != 0, j)) if os.environ.get("FASE") != "1" or j % 5 == 0]      # kerangka dulu, lalu sisanya; FASE=1 hanya kerangka
    sudah = set()
    if os.environ.get("SUDAH") and os.path.exists(os.environ["SUDAH"]):
        sudah = set(open(os.environ["SUDAH"]).read().split())
    n = os.path.basename(os.path.normpath(dst))
    for p, x in J:
        if f"{n}/{os.path.basename(p)}" not in sudah and not os.path.exists(p):
            s.render.filepath = p
            yield x


def buram(s, frame, f, waktu, benda=(), potong=()):
    """Jalankan frame(f) dengan kunci sesaat di sekitarnya, supaya kamera dan benda yang digerakkan skrip mendapat blur gerak.
    potong = awal tiap potongan kamera; blur tidak pernah melintasi potongan."""
    cam = s.camera
    for o in (cam, cam.data, *benda):
        o.animation_data_clear()
    a = max([c for c in potong if c <= f], default=-1e9)
    b = min([c for c in potong if c > f], default=1e9)
    for d in (-.25, .25, 0):
        if not a <= f + d < b:
            continue
        frame(f + d)
        for o in (cam, *benda):
            o.keyframe_insert("location", frame=waktu + d)
            o.keyframe_insert("rotation_quaternion" if o.rotation_mode == "QUATERNION" else "rotation_euler", frame=waktu + d)
        cam.data.keyframe_insert("lens", frame=waktu + d)
        cam.data.dof.keyframe_insert("focus_distance", frame=waktu + d)


def gpu(s, samples):
    """Pindah ke Cycles bila MESIN=cycles. Di Colab wajib memakai GPU: berhenti dengan pesan jelas kalau tidak terdeteksi."""
    if os.environ.get("MESIN") != "cycles":
        return
    s.render.engine, s.cycles.samples, s.cycles.volume_bounces = "CYCLES", samples, 1
    s.cycles.use_denoising = s.cycles.use_adaptive_sampling = True
    s.cycles.transparent_max_bounces = 24
    p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        p.compute_device_type = t
        p.refresh_devices()
        if any(d.type == t for d in p.devices):
            for d in p.devices:
                d.use = d.type == t
            s.cycles.device = "GPU"
            print("CYCLES GPU", t, [d.name for d in p.devices if d.use], flush=True)
            return
    p.compute_device_type = "NONE"
    if os.environ.get("WAJIB_GPU"):
        raise SystemExit("GPU TIDAK TERDETEKSI")
    print("CYCLES CPU", flush=True)


def setup(width, samples):
    """Pengaturan render: EEVEE di laptop, Cycles + GPU bila MESIN=cycles."""
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples, s.eevee.use_raytracing = samples, True
    s.eevee.volumetric_tile_size, s.eevee.volumetric_samples, s.eevee.volumetric_end = "8", 48, 90
    s.eevee.shadow_pool_size = "1024"
    s.eevee.shadow_ray_count, s.eevee.shadow_step_count = 3, 8      # bayangan halus, tanpa bintik di kulit
    gpu(s, samples)
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    s.render.resolution_x, s.render.resolution_y = width, width * 9 // 16
    s.render.film_transparent, s.render.use_persistent_data = False, True
    s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 97
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .3
    return s
