"""LookDev & Realism Pass untuk Monas, SCBD, dan Tennis Indoor Senayan. Blender 4.2 - 4.5, Cycles.

CARA PAKAI: buka scene yang sudah berisi model, lalu Scripting > Open > Run Script. Tidak memulai render, dan aman dijalankan ulang.
Yang diatur: AgX, kabut volumetrik, langit Nishita dan matahari 12 derajat, kamera (DOF, motion blur), compositor (glare, lensa, butiran film), dan Cycles.
"""
import math

import bpy
from mathutils import Vector as V

METER = 1.0              # satuan Blender per meter; kabut dan glare mengikuti skala ini
ELEVASI = 12.0           # derajat matahari di atas cakrawala
ARAH = 222.0             # derajat putaran matahari
KABUT = 0.0015           # Density Principled Volume pada skala meter
ANISOTROPI = 0.6
EKSPOSUR = -0.35
FSTOP = 2.8
FOKUS = None             # nama objek yang difokuskan; None = pertahankan fokus kamera yang ada
SHUTTER = 0.5
GLARE = 1.5
LENSA = 0.008
BUTIRAN = 0.035          # kuat film grain
SAMPEL = 128


def warna(s, eksposur=EKSPOSUR):
    v = s.view_settings
    s.display_settings.display_device = "sRGB"
    v.view_transform = "AgX"
    v.look = "AgX - Medium High Contrast"
    v.exposure, v.gamma = eksposur, 1.0


def langit(s, elevasi=ELEVASI, arah=ARAH, kuat=.24, cakram=True):
    """Nishita. Cakram mataharinya sendiri yang memberi bayangan panjang dan kilau emas."""
    w = s.world or bpy.data.worlds.new("KIC | Langit senja")
    s.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    k = t.nodes.new("ShaderNodeTexSky")
    k.sky_type = "NISHITA"
    k.sun_disc, k.sun_elevation, k.sun_rotation = cakram, math.radians(elevasi), math.radians(arah)
    k.sun_size, k.sun_intensity = math.radians(.9), .9
    k.altitude, k.air_density, k.dust_density, k.ozone_density = 30.0, 1.35, 2.6, 1.6
    b = t.nodes.new("ShaderNodeBackground")
    b.inputs["Strength"].default_value = kuat
    o = t.nodes.new("ShaderNodeOutputWorld")
    t.links.new(k.outputs[0], b.inputs[0])
    t.links.new(b.outputs[0], o.inputs[0])
    b.location, o.location = (260, 0), (480, 0)
    try:
        w.cycles.sampling_method, w.cycles.sample_map_resolution = "MANUAL", 2048
    except (AttributeError, TypeError):
        pass
    return k


def kotak_kota(s, S):
    """Batas semua mesh dan kamera, supaya kabut menutup seluruh kota."""
    L = [o.matrix_world @ V(c) for o in s.objects if o.type == "MESH" and not o.hide_render and "Kabut" not in o.name for c in o.bound_box]
    if s.camera:
        L.append(s.camera.matrix_world.translation.copy())
    if not L:
        return V((-500 * S,) * 3), V((500 * S,) * 3)
    return V([min(p[i] for p in L) for i in range(3)]), V([max(p[i] for p in L) for i in range(3)])


def kabut(s, S=METER, rapat=KABUT, aniso=ANISOTROPI, tinggi=420.0, batas=None):
    """Principled Volume yang menipis ke atas. Density dibagi skala, jadi jarak pandangnya sama di scene mini maupun meter."""
    for o in [o for o in bpy.data.objects if o.name.startswith("KIC | Kabut")]:
        bpy.data.objects.remove(o)
    a, b = batas or kotak_kota(s, S)
    p = 60 * S
    me = bpy.data.meshes.new("KIC | Kabut kota")
    x0, y0, z0, x1, y1, z1 = a.x - p, a.y - p, a.z - 2 * S, b.x + p, b.y + p, a.z + tinggi * S
    me.from_pydata([(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = bpy.data.objects.new("KIC | Kabut kota", me)
    s.collection.objects.link(o)
    o.display_type, o.hide_select = "WIRE", True
    m = bpy.data.materials.get("KIC | Kabut") or bpy.data.materials.new("KIC | Kabut")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    g = t.nodes.new("ShaderNodeNewGeometry")
    q = t.nodes.new("ShaderNodeSeparateXYZ")
    r = t.nodes.new("ShaderNodeMapRange")
    r.interpolation_type = "SMOOTHERSTEP"
    for k, v in (("From Min", a.z), ("From Max", z1), ("To Min", rapat / S), ("To Max", 0.0)):
        r.inputs[k].default_value = v
    f = t.nodes.new("ShaderNodeVolumePrincipled")
    f.inputs["Color"].default_value, f.inputs["Anisotropy"].default_value = (.92, .90, .88, 1), aniso
    u = t.nodes.new("ShaderNodeOutputMaterial")
    for x, y in ((g.outputs["Position"], q.inputs[0]), (q.outputs[2], r.inputs["Value"]), (r.outputs[0], f.inputs["Density"]), (f.outputs[0], u.inputs["Volume"])):
        t.links.new(x, y)
    for i, n in enumerate((g, q, r, f, u)):
        n.location = (i * 220, 0)
    me.materials.append(m)
    return o


def kamera(s, fstop=FSTOP, fokus=FOKUS, shutter=SHUTTER, jaga_fokus=True):
    c = s.camera
    if not c:
        d = bpy.data.cameras.new("KIC | Kamera")
        d.lens = 35
        c = bpy.data.objects.new("KIC | Kamera", d)
        s.collection.objects.link(c)
        a, b = kotak_kota(s, METER)
        c.location = (a.x + (b.x - a.x) * .1, a.y - (b.y - a.y) * .3, 90 * METER)
        c.rotation_euler = ((a + b) / 2 - c.location).to_track_quat("-Z", "Y").to_euler()
        s.camera = c
    d = c.data.dof
    d.use_dof = True
    if fokus and bpy.data.objects.get(fokus):
        d.focus_object = bpy.data.objects[fokus]
    elif not d.focus_object and not (jaga_fokus and c.data.animation_data):
        a, b = kotak_kota(s, METER)
        d.focus_distance = max(1.0, ((a + b) / 2 - c.matrix_world.translation).length)
    if not (jaga_fokus and c.data.animation_data):       # f-stop yang sudah dianimasikan tidak ditimpa
        d.aperture_fstop = fstop
    d.aperture_blades, d.aperture_rotation = 9, math.radians(11)
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, shutter
    s.render.motion_blur_position = "CENTER"
    return c


def compositor(s, ambang=GLARE, lensa=LENSA, butiran=BUTIRAN):
    """Render > glare > distorsi lensa > butiran film > vinyet."""
    s.use_nodes = True
    s.render.use_compositing = True
    t = s.node_tree
    t.nodes.clear()
    x = [0]

    def n(jenis, **atur):
        q = t.nodes.new(jenis)
        q.location = (x[0], 0)
        x[0] += 220
        for k, v in atur.items():
            setattr(q, k, v)
        return q
    r = n("CompositorNodeRLayers")
    g = n("CompositorNodeGlare", glare_type="FOG_GLOW", quality="HIGH")
    if g.inputs.get("Threshold"):                         # 4.4 ke atas memakai soket
        g.inputs["Threshold"].default_value = ambang
        for k, v in (("Size", .55), ("Strength", .42), ("Saturation", 1.0)):
            if g.inputs.get(k):
                g.inputs[k].default_value = v
    else:
        g.threshold, g.size, g.mix = ambang, 8, -.62
    d = n("CompositorNodeLensdist")
    fit = d.inputs.get("Fit")
    if fit is not None:
        fit.default_value = True
    else:
        d.use_fit = True
    d.inputs["Distortion"].default_value, d.inputs["Dispersion"].default_value = lensa, lensa
    # butiran: derau baru tiap frame, sedikit lembut, paling terlihat di nada tengah
    tx = bpy.data.textures.get("KIC | Butiran film") or bpy.data.textures.new("KIC | Butiran film", "NOISE")
    u = n("CompositorNodeTexture", texture=tx)
    b = n("CompositorNodeBlur", filter_type="GAUSS")
    if b.inputs["Size"].type == "VECTOR":
        b.inputs["Size"].default_value = (1, 1)
    else:
        b.size_x = b.size_y = 1
    m = n("CompositorNodeMixRGB", blend_type="OVERLAY")
    m.inputs[0].default_value = butiran
    e = n("CompositorNodeEllipseMask")
    h = n("CompositorNodeBlur", filter_type="FAST_GAUSS")
    px = 250 * s.render.resolution_x * s.render.resolution_percentage / 192000
    if e.inputs.get("Size"):                              # 4.5 ke atas memakai soket
        e.inputs["Size"].default_value = (.92, .58)
    elif hasattr(e, "mask_width"):
        e.mask_width, e.mask_height = .92, .58
    else:
        e.width, e.height = .92, .58
    if h.inputs["Size"].type == "VECTOR":
        h.inputs["Size"].default_value = (px, px)
    else:
        h.size_x = h.size_y = round(px)
    k = n("CompositorNodeMixRGB", blend_type="MULTIPLY")
    k.inputs[0].default_value = .22
    c = n("CompositorNodeComposite")
    for a, z in ((r.outputs["Image"], g.inputs["Image"]), (g.outputs[0], d.inputs["Image"]), (d.outputs[0], m.inputs[1]), (u.outputs["Color"], b.inputs[0]), (b.outputs[0], m.inputs[2]),
                 (e.outputs[0], h.inputs[0]), (m.outputs[0], k.inputs[1]), (h.outputs[0], k.inputs[2]), (k.outputs[0], c.inputs[0])):
        t.links.new(a, z)


def cycles(s, sampel=SAMPEL):
    s.render.engine = "CYCLES"
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = sampel, True, .02
    c.use_denoising = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces = 8, 3, 4, 4, 1
    c.volume_step_rate, c.volume_max_steps = 2.0, 128
    c.sample_clamp_indirect, c.blur_glossy = 8.0, .4
    c.use_light_tree = True
    s.render.use_persistent_data = True


def denoiser(s):
    """OpenImageDenoise di GPU bila mesin mendukungnya, kalau tidak di CPU. OptiX tidak dipakai: gagal dibuat di Colab."""
    u = bpy.data.scenes.new("uji denoiser")
    c = bpy.data.objects.new("uji denoiser", bpy.data.cameras.new("uji denoiser"))
    u.collection.objects.link(c)
    u.camera = c
    u.render.engine, u.cycles.device, u.cycles.samples = "CYCLES", "GPU", 1
    u.render.resolution_x = u.render.resolution_y = 64
    hasil = "CPU"
    for x in (u, s):
        x.cycles.use_denoising, x.cycles.denoiser = True, "OPENIMAGEDENOISE"
    try:
        u.cycles.denoising_use_gpu = True
        bpy.ops.render.render(scene=u.name)
        hasil = "GPU"
    except (RuntimeError, AttributeError):
        pass
    if hasattr(s.cycles, "denoising_use_gpu"):
        s.cycles.denoising_use_gpu = hasil == "GPU"
    d = c.data
    bpy.data.objects.remove(c)
    bpy.data.cameras.remove(d)
    bpy.data.scenes.remove(u)
    return "OpenImageDenoise " + hasil


def gpu(jenis=("OPTIX", "CUDA")):
    """Hanya GPU; berhenti dengan pesan jelas bila tidak ada."""
    p = bpy.context.preferences.addons["cycles"].preferences
    for j in jenis:
        try:
            p.compute_device_type = j
        except TypeError:
            continue
        p.refresh_devices()
        d = [x for x in p.devices if x.type == j]
        if d:
            for x in p.devices:
                x.use = x.type == j
            bpy.context.scene.cycles.device = "GPU"
            return j, [x.name for x in d], "denoiser " + denoiser(bpy.context.scene)
    raise RuntimeError("GPU tidak terdeteksi")


def utama():
    s = bpy.context.scene
    cycles(s)
    warna(s)
    langit(s)
    kabut(s)
    kamera(s)
    compositor(s)
    print("LookDev selesai")


if __name__ == "__main__":
    utama()
