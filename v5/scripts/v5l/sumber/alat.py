LAMA = bpy.app.version < (5, 0, 0)


class P:
    """Pembuat simpul bahan."""

    def __init__(self, nama):
        self.m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()

    def n(self, jenis, masuk=None, **atur):
        x = self.t.nodes.new(jenis)
        k = len(self.t.nodes)
        x.location = (210 * (k % 12), -300 * (k // 12))
        for a, b in atur.items():
            setattr(x, a, b)
        for a, b in (masuk or {}).items():
            self.isi(x.inputs[a], b)
        return x

    def isi(self, s, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, s)
        else:
            s.default_value = (*v, 1.0) if isinstance(v, tuple) and len(v) == 3 and s.type == "RGBA" else v

    def h(self, op, *a, jepit=False):
        x = self.n("ShaderNodeMath", operation=op, use_clamp=jepit)
        for i, v in enumerate(a):
            self.isi(x.inputs[i], v)
        return x.outputs[0]

    def halus(self, v, a, b, c=0.0, d=1.0):
        x = self.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for k, q in (("Value", v), ("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            self.isi(x.inputs[k], q)
        return x.outputs[0]

    def campur(self, f, a, b, cara="MIX"):
        x = self.n("ShaderNodeMix", data_type="RGBA", blend_type=cara)
        for i, v in ((0, f), (6, a), (7, b)):
            self.isi(x.inputs[i], v)
        return x.outputs[2]

    def derau(self, pos, skala, detail=6.0, kasar=.6):
        return self.n("ShaderNodeTexNoise", {"Vector": pos, "Scale": skala, "Detail": detail, "Roughness": kasar}).outputs[0]

    def pisah(self, v):
        return self.n("ShaderNodeSeparateXYZ", {0: v}).outputs

    def gabung(self, x, y=0.0, z=0.0):
        return self.n("ShaderNodeCombineXYZ", {0: x, 1: y, 2: z}).outputs[0]

    def ao(self, jarak, contoh=6):
        return self.n("ShaderNodeAmbientOcclusion", {"Distance": jarak}, samples=contoh).outputs["AO"]

    def selesai(self, **masuk):
        b = self.n("ShaderNodeBsdfPrincipled", {k.replace("_", " "): v for k, v in masuk.items()})
        self.n("ShaderNodeOutputMaterial", {0: b.outputs[0]})
        return self.m


def koleksi_baru():
    """Koleksi hasil skrip ini, dikosongkan supaya skrip aman dijalankan ulang."""
    k = bpy.data.collections.get(NAMA)
    if k:
        D = [o.data for o in k.objects if o.data]
        bpy.data.batch_remove(list(k.objects))
        bpy.data.batch_remove([d for d in set(D) if not d.users])
    else:
        k = bpy.data.collections.new(NAMA)
        bpy.context.scene.collection.children.link(k)
    return k


def taruh(nama, data=None, induk=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(nama, data)
    bpy.data.collections[NAMA].objects.link(o)
    o.parent, o.location = induk, loc
    return o


def compositor(s, ambang, mix, lift, gain, kurva=None, dispersi=.005, vignet=.2, butiran=0.0):
    """Glare > Color Balance > RGB Curves > Lens Distortion > Vignette > Film Grain, ke Composite dan Viewer."""
    if LAMA:
        s.use_nodes = True
        t = s.node_tree
        t.nodes.clear()
        keluar = t.nodes.new("CompositorNodeComposite")
    else:                                                            # Blender 5: compositor berupa grup simpul
        t = bpy.data.node_groups.get(NAMA) or bpy.data.node_groups.new(NAMA, "CompositorNodeTree")
        t.nodes.clear()
        if not len(t.interface.items_tree):
            t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        s.compositing_node_group, keluar = t, t.nodes.new("NodeGroupOutput")
    L = []

    def n(jenis, label):
        x = t.nodes.new(jenis)
        x.label = label
        L.append(x)
        return x

    def isi(x, soket, nilai, jenis=None):
        for i in x.inputs:
            if i.name == soket and (jenis is None or i.type == jenis):
                i.default_value = nilai
                return True
        return False

    def campur(cara, kuat, a, b, label):
        x = n("CompositorNodeMixRGB" if LAMA else "ShaderNodeMix", label)
        if not LAMA:
            x.data_type = "RGBA"
        x.blend_type, x.inputs[0].default_value = cara, kuat
        i, o = ((1, 2), 0) if LAMA else ((6, 7), 2)
        t.links.new(a, x.inputs[i[0]])
        t.links.new(b, x.inputs[i[1]])
        return x.outputs[o]
    r = n("CompositorNodeRLayers", "Hasil render")
    r.scene = s
    g, b = n("CompositorNodeGlare", "Glare"), n("CompositorNodeColorBalance", "Color Balance")
    if LAMA:
        g.glare_type, g.quality, b.correction_method = "FOG_GLOW", "HIGH", "LIFT_GAMMA_GAIN"
    else:
        for x, k, v in ((g, "Type", "Fog Glow"), (g, "Quality", "High"), (b, "Type", "Lift/Gamma/Gain")):
            isi(x, k, v)
    if isi(g, "Threshold", ambang):                                  # 4.4 ke atas tidak punya Mix: -0.65 menjadi Strength 0.35
        isi(g, "Size", .25)
        isi(g, "Strength", max(0.0, 1 + mix))
    else:
        g.threshold, g.size, g.mix = ambang, 7, mix
    for k, v in (("Lift", lift), ("Gain", gain)):
        if not isi(b, k, (*v, 1.0), "RGBA"):
            setattr(b, k.lower(), v)
    t.links.new(r.outputs["Image"], g.inputs["Image"])
    t.links.new(g.outputs["Image"], b.inputs["Image"])
    akhir = b.outputs["Image"]
    if kurva:
        k = n("CompositorNodeCurveRGB", "Kurva S")
        k.mapping.use_clip, k.mapping.extend = False, "EXTRAPOLATED"
        c = k.mapping.curves[3]
        while len(c.points) > 2:
            c.points.remove(c.points[1])
        c.points[0].location, c.points[-1].location = kurva[0], kurva[-1]
        for q in kurva[1:-1]:
            c.points.new(*q)
        k.mapping.update()
        t.links.new(akhir, k.inputs["Image"])
        akhir = k.outputs["Image"]
    if dispersi:
        d = n("CompositorNodeLensdist", "Lensa")
        isi(d, "Dispersion", dispersi)
        if not isi(d, "Fit", True):
            d.use_fit = True
        t.links.new(akhir, d.inputs["Image"])
        akhir = d.outputs["Image"]
    if vignet:
        e, f = n("CompositorNodeEllipseMask", "Elips"), n("CompositorNodeBlur", "Blur vignette")
        w, h = .90, .90 * s.render.resolution_y / s.render.resolution_x * 1.12
        if not isi(e, "Size", (w, h)):
            q = ("mask_width", "mask_height") if hasattr(e, "mask_width") else ("width", "height")
            setattr(e, q[0], w)
            setattr(e, q[1], h)
        if LAMA:
            f.filter_type = "FAST_GAUSS"
        else:
            isi(f, "Type", "Fast Gaussian")
        px = 250 * s.render.resolution_x * s.render.resolution_percentage / 192000
        if f.inputs["Size"].type == "VECTOR":
            f.inputs["Size"].default_value = (px, px)
        else:
            f.size_x = f.size_y = round(px)
        t.links.new(e.outputs[0], f.inputs["Image"])
        akhir = campur("MULTIPLY", vignet, akhir, f.outputs[0], "Vignette")
    if butiran:
        if LAMA:
            q = n("CompositorNodeTexture", "Butiran")
            q.texture = bpy.data.textures.get("KIC | Butiran") or bpy.data.textures.new("KIC | Butiran", "NOISE")
        else:
            u, w, q = n("CompositorNodeImageCoordinates", "Piksel"), n("CompositorNodeSceneTime", "Frame"), n("ShaderNodeTexWhiteNoise", "Butiran")
            q.noise_dimensions = "4D"
            t.links.new(r.outputs["Image"], u.inputs["Image"])
            t.links.new(u.outputs["Pixel"], q.inputs["Vector"])
            t.links.new(w.outputs["Frame"], q.inputs["W"])
        akhir = campur("OVERLAY", butiran, akhir, q.outputs["Value"], "Film grain")
    lihat = n("CompositorNodeViewer", "Pratinjau")
    t.links.new(akhir, keluar.inputs[0])
    t.links.new(akhir, lihat.inputs[0])
    for i, x in enumerate(L):
        x.location = (230 * i, 0)
    keluar.location = (230 * len(L), 160)
    s.render.use_compositing = True


def cycles(s, sampel, look, eksposur=0.0):
    s.render.engine = "CYCLES"
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = sampel, True, .015
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces, c.transparent_max_bounces = 8, 3, 4, 4, 1, 8
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.use_light_tree = 6.0, True
    s.render.use_persistent_data = True
    v = s.view_settings
    v.view_transform = "AgX"
    for x in (look, "AgX - Medium High Contrast"):
        try:
            v.look = x
            break
        except TypeError:
            continue
    v.exposure, v.gamma = eksposur, 1.0
