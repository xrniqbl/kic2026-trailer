"""Color grading Teal & Golden Hour untuk semua adegan: awan, Monas, SCBD, Tennis Indoor Senayan, dan stage. Blender 4.2 - 5.x.

CARA PAKAI: Scripting > Open > berkas ini > Run Script, lalu buka tab Compositing untuk melihat Backdrop.
Compositor lama diganti. Jalankan skrip ini paling akhir. Tidak memulai render, dan aman dijalankan ulang.

INGIN LEBIH GELAP / TERANG?
  seluruh gambar      EKSPOSUR   -0.3 lebih gelap, +0.3 lebih terang
  bayangan saja       KURVA      turunkan angka kedua titik (0.06, ...) untuk lebih pekat, naikkan untuk membuka detail gelap
  tepi gambar         VIGNET     0 = tanpa, 0.4 = tepi gelap
  pendaran emas       GLARE      threshold naik = pendar lebih sedikit; mix mendekati 0 = pendar lebih kuat
"""
import bpy

SEMUA_SCENE = False                      # True = pasang di semua scene dalam berkas ini
LOOK = "AgX - Medium High Contrast"      # atau "AgX - Punchy" (lebih pekat dan jenuh)
EKSPOSUR = 0.0
GAMMA = 1.0

GLARE = dict(threshold=1.2, size=7, mix=-0.6)
LIFT = (0.96, 0.99, 1.04)                # bayangan: biru dingin. Semua angka turun = bayangan lebih gelap
MIDTONE = (1.01, 1.00, 0.98)             # nada tengah: sedikit hangat. Semua angka naik = lebih terang
GAIN = (1.06, 1.02, 0.94)                # cahaya: emas. Semua angka turun = sorotan lebih redup
KURVA = ((0.0, 0.0), (0.06, 0.054), (0.18, 0.18), (0.55, 0.572), (1.0, 1.0))      # S halus; 0.18 adalah abu-abu tengah
DISPERSI = 0.006
VIGNET = 0.25
VIGNET_BLUR = 250                        # piksel pada lebar 1920
BUTIRAN = 0.05                           # film grain; 0 = mati

LAMA = bpy.app.version < (5, 0, 0)


def isi(n, soket, nilai, properti=None, jenis=None):
    """Isi soket bernama `soket` (jenis RGBA / VALUE bila namanya kembar); versi lama memakai properti node."""
    for i in n.inputs:
        if i.name == soket and not i.is_linked and (jenis is None or i.type == jenis):
            i.default_value = nilai
            return True
    if properti and hasattr(n, properti):
        setattr(n, properti, nilai)
        return True
    raise RuntimeError(f"{n.bl_idname}: pengaturan {soket} tidak ditemukan")


def warna(s):
    s.display_settings.display_device = "sRGB"
    v = s.view_settings
    v.view_transform, v.look = "AgX", LOOK
    v.exposure, v.gamma = EKSPOSUR, GAMMA


def pohon(s):
    """Node tree kosong dan node keluarannya."""
    if LAMA:
        s.use_nodes = True
        t = s.node_tree
        t.nodes.clear()
        return t, t.nodes.new("CompositorNodeComposite")
    t = bpy.data.node_groups.get("KIC | Grading") or bpy.data.node_groups.new("KIC | Grading", "CompositorNodeTree")
    t.nodes.clear()
    if not len(t.interface.items_tree):
        t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    s.compositing_node_group = t
    return t, t.nodes.new("NodeGroupOutput")


def campur(t, cara, kuat, a, b):
    if LAMA:
        m = t.nodes.new("CompositorNodeMixRGB")
        m.blend_type, m.inputs[0].default_value = cara, kuat
        t.links.new(a, m.inputs[1])
        t.links.new(b, m.inputs[2])
        return m, m.outputs[0]
    m = t.nodes.new("ShaderNodeMix")
    m.data_type, m.blend_type = "RGBA", cara
    m.inputs[0].default_value = kuat
    t.links.new(a, m.inputs[6])
    t.links.new(b, m.inputs[7])
    return m, m.outputs[2]


def grading(s):
    t, keluar = pohon(s)
    skala = s.render.resolution_x * s.render.resolution_percentage / 100 / 1920
    L = []

    def n(jenis, label):
        x = t.nodes.new(jenis)
        x.label = label
        L.append(x)
        return x
    r = n("CompositorNodeRLayers", "Hasil render")
    r.scene = s
    # a. pendaran emas
    g = n("CompositorNodeGlare", "a. Pendaran")
    if LAMA:
        g.glare_type, g.quality = "FOG_GLOW", "HIGH"
    else:
        isi(g, "Type", "Fog Glow")
        isi(g, "Quality", "High")
    if g.inputs.get("Threshold"):                                # 4.4 ke atas: ukuran 0-1, dan mix menjadi kekuatan
        isi(g, "Threshold", GLARE["threshold"])
        isi(g, "Size", min(1.0, 2.0 ** (GLARE["size"] - 9)))
        isi(g, "Strength", max(0.0, 1.0 + GLARE["mix"]))
    else:
        g.threshold, g.size, g.mix = GLARE["threshold"], GLARE["size"], GLARE["mix"]
    # b. bayangan dingin, cahaya emas
    b = n("CompositorNodeColorBalance", "b. Lift / Gamma / Gain")
    if LAMA:
        b.correction_method = "LIFT_GAMMA_GAIN"
    else:
        isi(b, "Type", "Lift/Gamma/Gain")
    for nama, nilai in (("Lift", LIFT), ("Gamma", MIDTONE), ("Gain", GAIN)):
        if any(i.name == nama and i.type == "RGBA" for i in b.inputs):
            isi(b, nama, (*nilai, 1.0), None, "RGBA")
        else:
            setattr(b, nama.lower(), nilai)
    # c. kurva S pada kanal gabungan
    k = n("CompositorNodeCurveRGB", "c. Kurva S")
    m = k.mapping
    m.use_clip, m.extend = False, "EXTRAPOLATED"                 # cahaya di atas 1.0 diteruskan, tidak dipotong
    c = m.curves[3]
    while len(c.points) > 2:
        c.points.remove(c.points[1])
    c.points[0].location, c.points[-1].location = KURVA[0], KURVA[-1]
    for p in KURVA[1:-1]:
        c.points.new(*p)
    m.update()
    # d. aberasi warna tipis di tepi
    d = n("CompositorNodeLensdist", "d. Lensa")
    isi(d, "Distortion", 0.0)
    isi(d, "Dispersion", DISPERSI)
    isi(d, "Fit", True, "use_fit")
    for x, y in ((r, g), (g, b), (b, k), (k, d)):
        t.links.new(x.outputs["Image"], y.inputs["Image"])
    akhir = d.outputs["Image"]
    # e. vignette
    if VIGNET > 0:
        e, f = n("CompositorNodeEllipseMask", "e. Elips"), n("CompositorNodeBlur", "e. Blur 250")
        lebar, tinggi = .92, .92 * s.render.resolution_y / s.render.resolution_x * 1.12       # tinggi diukur terhadap lebar gambar
        if e.inputs.get("Size"):
            isi(e, "Size", (lebar, tinggi))
        elif hasattr(e, "mask_width"):
            e.mask_width, e.mask_height = lebar, tinggi
        else:
            e.width, e.height = lebar, tinggi
        if LAMA:
            f.filter_type = "FAST_GAUSS"
        else:
            isi(f, "Type", "Fast Gaussian")
        px = VIGNET_BLUR * skala
        if f.inputs["Size"].type == "VECTOR":
            isi(f, "Size", (px, px))
        else:
            f.size_x = f.size_y = round(px)
        t.links.new(e.outputs[0], f.inputs["Image"])
        x, akhir = campur(t, "MULTIPLY", VIGNET, akhir, f.outputs[0])
        x.label = "e. Vignette"
        L.append(x)
    # f. butiran film, berubah tiap frame
    if BUTIRAN > 0:
        if LAMA:
            tx = bpy.data.textures.get("KIC | Butiran") or bpy.data.textures.new("KIC | Butiran", "NOISE")
            q = n("CompositorNodeTexture", "f. Butiran")
            q.texture = tx
            sumber = q.outputs["Value"]
        else:
            u, w, q = n("CompositorNodeImageCoordinates", "f. Piksel"), n("CompositorNodeSceneTime", "f. Frame"), n("ShaderNodeTexWhiteNoise", "f. Butiran")
            q.noise_dimensions = "4D"
            t.links.new(r.outputs["Image"], u.inputs["Image"])
            t.links.new(u.outputs["Pixel"], q.inputs["Vector"])
            t.links.new(w.outputs["Frame"], q.inputs["W"])
            sumber = q.outputs["Value"]
        x, akhir = campur(t, "OVERLAY", BUTIRAN, akhir, sumber)
        x.label = "f. Film grain"
        L.append(x)
    lihat = n("CompositorNodeViewer", "Pratinjau")
    t.links.new(akhir, keluar.inputs[0])
    t.links.new(akhir, lihat.inputs[0])
    for i, x in enumerate(L):
        x.location = (240 * i, 0 if i % 2 == 0 else -60)
    keluar.location = (240 * len(L), 160)
    s.render.use_compositing = True
    return t


def backdrop():
    """Nyalakan Backdrop di setiap editor Compositor yang terbuka."""
    for layar in bpy.data.screens:
        for a in layar.areas:
            for q in a.spaces:
                if q.type == "NODE_EDITOR" and q.tree_type == "CompositorNodeTree":
                    q.show_backdrop = True


def utama():
    for s in (bpy.data.scenes if SEMUA_SCENE else [bpy.context.scene]):
        warna(s)
        grading(s)
        print("GRADING selesai:", s.name)
    backdrop()


if __name__ == "__main__":
    utama()
