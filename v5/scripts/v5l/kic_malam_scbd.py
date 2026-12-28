"""Malam Jakarta untuk scene SCBD + Tennis Indoor Senayan: jendela mikro, lobi, lantai basah, kabut malam, bara, dan color grading. Blender 4.2 - 5.x, Cycles.

CARA PAKAI: buka scene Anda, lalu Scripting > Open > berkas ini > Run Script. Tidak memulai render, aman dijalankan ulang.
SIMPAN SALINAN DULU: bahan kaca gedung, langit, letak gedung, dan compositor diganti.

NAMA BERBEDA?  Isi GEDUNG, STADION, BURUNG, dan kata kunci di bawah. Hasil pengenalan dicetak di konsol.
TERLALU GELAP / TERANG?
  seluruh gambar    EKSPOSUR   +0.4 lebih terang, -0.4 lebih gelap
  jendela gedung    TERANG     kuat lampu ruangan;  NYALA = bagian ruangan yang lampunya hidup
  lobi stadion      LOBI       watt tiap lampu pada skala meter
  langit malam      LANGIT     kabut: KABUT
  Garuda saja       CAHAYA_BURUNG
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector as V

GEDUNG = ("SCBD_Buildings",)                              # nama koleksi gedung
AWALAN_GEDUNG = ("Menara", "Gedung", "Tower", "Building")   # atau awalan nama objeknya
STADION = ("Tennis_Indoor_Senayan", "Tennis Indoor Senayan", "Tennis Indoor")
BURUNG = ("Hero_Garuda", "Hero_Bird", "Garuda")
KACA = ("kaca", "glass", "window", "jendela", "facade", "fasad")
LANTAI = ("plaza", "jalan", "aspal", "asphalt", "road", "paving", "trotoar", "tanah kota", "lantai plaza")
BARA = ("bara", "ember", "spark", "percik")
METER = None                 # satuan scene per meter; None = dihitung dari lebar stadion

JENDELA = 1.5                # lebar satu jendela, meter
TINGGI_LANTAI = 3.9
NYALA = 0.20                 # bagian ruangan yang lampunya hidup
TERANG = 1.1
MUNDUR = 60.0                # gedung digeser menjauh dari stadion, meter; 0 = tidak digeser
HURUF = 1.3                  # kuat tulisan stadion
LOBI = 420.0
BASAH = 0.5                  # luas genangan 0-1
KABUT = 0.0008               # per meter
WARNA_KABUT = (.30, .40, .58)
KABUT_LAMA = ("KIC | Kabut", "GBK udara", "Kabut", "Look haze", "Atmosfer", "Gelombang debu tipis")
GANTI_LANGIT = True
LANGIT = 1.8
CAHAYA_BURUNG = 1.0          # cahaya tepi dan isi yang hanya mengenai Garuda; 0 = mati
BARA_SISA = 0.45             # bagian bara yang dipertahankan
FSTOP = 2.8
BLUR_LATAR = 3.5             # blur gedung dalam piksel pada lebar 1920; None = murni FSTOP
EKSPOSUR = 0.0
SAMPEL = 256
NAMA = "KIC | Malam SCBD"
BENIH = 6


# ================================================================ alat bersama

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


# ================================================================ mengenali isi scene

def cari(nama, wajib=True):
    for n in nama:
        o = bpy.data.objects.get(n) or bpy.data.collections.get(n)
        if o:
            return o
    if wajib:
        raise RuntimeError("Tidak ditemukan: " + ", ".join(nama) + ". Isi daftar nama di atas skrip.")


def keluarga(o):
    return [x for x in (o.all_objects if isinstance(o, bpy.types.Collection) else (o, *o.children_recursive)) if x.type in ("MESH", "FONT", "CURVE")]


def kotak(o):
    """Batas dunia satu objek atau instans koleksi."""
    if o.type == "EMPTY" and o.instance_type == "COLLECTION" and o.instance_collection:
        L = [o.matrix_world @ (x.matrix_world @ V(b)) for x in o.instance_collection.all_objects if x.type == "MESH" for b in x.bound_box]
    else:
        L = [o.matrix_world @ V(b) for b in o.bound_box]
    P = np.array([tuple(p) for p in L]) if L else np.array([tuple(o.matrix_world.translation)])
    return P.min(0), P.max(0)


def kumpulan_gedung(s):
    L = {}
    for n in GEDUNG:
        k = bpy.data.collections.get(n)
        for o in k.all_objects if k else []:
            L[o.name] = o
    for o in s.objects:
        if o.name.startswith(AWALAN_GEDUNG) and (o.type == "MESH" or o.instance_type == "COLLECTION"):
            L[o.name] = o
    return [o for o in L.values() if not o.parent and (o.type == "MESH" or o.instance_type == "COLLECTION") and NAMA not in [c.name for c in o.users_collection]]


# ================================================================ 1. gedung

def bahan_gedung(S, penuh):
    """Jendela berskala mikro dari Brick Texture. penuh = bahan menutup seluruh gedung (ada pelat lantai dan atap beton)."""
    p = P("Malam | Fasad" if penuh else "Malam | Kaca panel")
    g = p.n("ShaderNodeNewGeometry").outputs
    pos = p.n("ShaderNodeVectorMath", {0: g["Position"], 1: (1 / S,) * 3}, operation="MULTIPLY").outputs[0]                    # meter, tidak terpengaruh skala objek
    n = p.pisah(g["True Normal"])
    t = p.n("ShaderNodeVectorMath", {0: p.n("ShaderNodeVectorMath", {0: (0, 0, 1), 1: g["True Normal"]}, operation="CROSS_PRODUCT").outputs[0]}, operation="NORMALIZE").outputs[0]
    u = p.n("ShaderNodeVectorMath", {0: pos, 1: t}, operation="DOT_PRODUCT").outputs["Value"]                                  # jarak mendatar di sepanjang dinding
    z = p.pisah(pos)[2]
    obj = p.n("ShaderNodeObjectInfo").outputs["Random"]
    W, H = p.h("MULTIPLY", JENDELA, p.h("MULTIPLY_ADD", obj, .35, .85)), TINGGI_LANTAI
    bata = p.n("ShaderNodeTexBrick", {"Vector": p.gabung(p.h("DIVIDE", u, W), p.h("DIVIDE", z, H)), "Scale": 1.0, "Mortar Size": .035, "Mortar Smooth": .1, "Brick Width": 1.0, "Row Height": 1.0,
                                      "Color1": (.86, .86, .86, 1), "Color2": (1, 1, 1, 1), "Mortar": (0, 0, 0, 1)}, offset=0.0, squash=1.0)
    rangka = bata.outputs["Fac"]                                                                                               # 1 di rangka aluminium
    ix, iz = p.h("FLOOR", p.h("DIVIDE", u, W)), p.h("FLOOR", p.h("DIVIDE", z, H))
    fz = p.h("FRACT", p.h("DIVIDE", z, H))
    muka = p.h("ADD", p.h("MULTIPLY", obj, 311.7), p.h("ADD", p.h("MULTIPLY", n[0], 3.1), p.h("MULTIPLY", n[1], 7.7)))

    def acak(a, b, c):
        return p.n("ShaderNodeTexWhiteNoise", {0: p.gabung(a, b, c)}, noise_dimensions="3D").outputs["Value"]
    r1, r2 = acak(ix, iz, muka), acak(iz, ix, p.h("ADD", muka, 5.3))
    ruang = acak(p.h("FLOOR", p.h("DIVIDE", ix, 4.0)), iz, p.h("ADD", muka, 9.1))                                               # satu ruangan = beberapa jendela berdampingan
    lantai = acak(iz, muka, 2.0)
    padat = p.halus(p.h("ABSOLUTE", n[2]), .45, .70)                                                                           # atap dan bidang datar
    spandrel = p.halus(fz, .20, .215, 1.0, 0.0) if penuh else 0.0                                                              # penutup pelat lantai
    kaca = p.h("MULTIPLY", p.h("SUBTRACT", 1.0, rangka), p.h("MULTIPLY", p.h("SUBTRACT", 1.0, padat), p.h("SUBTRACT", 1.0, spandrel)))
    # warna: kaca gelap, rangka aluminium gelap, beton di atap
    noda = p.derau(pos, .06, 8.0)
    ronak = p.campur(p.halus(obj, .2, .8), (.010, .016, .022), (.016, .024, .021))
    alu = p.campur(p.halus(obj, .3, .7), (.028, .030, .034), (.105, .108, .112))
    beton = p.campur(p.halus(noda, .36, .66), (.060, .058, .054), (.170, .162, .150))
    c = p.campur(spandrel, ronak, p.campur(p.halus(obj, .55, .75), (.034, .038, .044), beton))
    c = p.campur(rangka, c, alu)
    c = p.campur(padat, c, beton)
    # ruangan menyala: sebagian besar mati, sisanya campuran 3200K dan 5000K, tidak ada yang rata
    hidup = p.h("MAXIMUM", p.h("LESS_THAN", ruang, NYALA * .80), p.h("MAXIMUM", p.h("LESS_THAN", r1, NYALA * .22), p.h("LESS_THAN", lantai, NYALA * .10)))
    dalam = p.derau(p.gabung(p.h("MULTIPLY", u, 1.7), p.h("MULTIPLY", z, .9), muka), 1.0, 4.0)
    plafon = p.halus(fz, .35, .97, .30, 1.0)
    tirai = p.h("GREATER_THAN", fz, p.h("MULTIPLY", p.h("GREATER_THAN", r2, .72), p.h("MULTIPLY_ADD", r1, .6, .25)))            # tirai setengah turun di sebagian jendela
    e = p.h("MULTIPLY", p.h("MULTIPLY", hidup, p.h("MULTIPLY", plafon, p.h("MULTIPLY_ADD", dalam, 1.3, .10))), p.h("MULTIPLY", p.h("MULTIPLY_ADD", r2, .85, .25), p.h("MULTIPLY_ADD", tirai, .65, .35)))
    suhu = p.h("MULTIPLY_ADD", p.h("LESS_THAN", acak(p.h("FLOOR", p.h("DIVIDE", ix, 4.0)), iz, p.h("ADD", muka, 3.3)), .45), 1800.0, p.h("MULTIPLY_ADD", r1, 300.0, 3050.0))
    cahaya = p.n("ShaderNodeBlackbody", {0: suhu}).outputs[0]
    # tiap panel kaca miring sedikit berbeda, ditambah riak halus
    miring = p.h("ADD", p.h("MULTIPLY", p.h("SUBTRACT", p.h("FRACT", p.h("DIVIDE", u, W)), .5), p.h("SUBTRACT", r1, .5)), p.h("MULTIPLY", p.h("SUBTRACT", fz, .5), p.h("SUBTRACT", r2, .5)))
    b = p.n("ShaderNodeBump", {"Strength": .5, "Distance": S, "Height": p.h("MULTIPLY", p.h("ADD", p.h("MULTIPLY", p.derau(pos, .45, 2.0, .4), .018), p.h("MULTIPLY", miring, .010)), kaca)})
    b = p.n("ShaderNodeBump", {"Strength": .7, "Distance": .07 * S, "Height": p.h("ADD", rangka, p.h("MULTIPLY", padat, p.derau(pos, 2.0))), "Normal": b.outputs[0]})
    kasar = p.campur(kaca, p.campur(padat, (.36, .36, .36), (.85, .85, .85)), p.campur(r2, (.05, .05, .05), (.12, .12, .12)))
    return p.selesai(Base_Color=c, Metallic=p.h("MULTIPLY", rangka, .85), Roughness=kasar, IOR=1.52, Normal=b.outputs[0], Coat_Weight=p.h("MULTIPLY", kaca, .8), Coat_Roughness=.05, Coat_IOR=1.9,
                     Emission_Color=cahaya, Emission_Strength=p.h("MULTIPLY", p.h("MULTIPLY", e, kaca), TERANG))


def pasang_gedung(L, S):
    """Kaca saja yang diganti bila gedung punya beberapa bahan; gedung berbahan tunggal diganti seluruhnya."""
    fasad, panel = bahan_gedung(S, True), bahan_gedung(S, False)
    M, n = set(), [0, 0]
    for o in L:
        for x in ([o] if o.type == "MESH" else [q for q in o.instance_collection.all_objects if q.type == "MESH"]):
            if x.data in M:
                continue
            M.add(x.data)
            B = x.data.materials
            if len(B) <= 1:
                B.clear()
                B.append(fasad)
                n[0] += 1
                continue
            for i, m in enumerate(B):
                if m and (any(k in m.name.lower() for k in KACA) or m.name.startswith("Malam |")):
                    B[i] = panel
                    n[1] += 1
    return n


def lampu_pesawat(L, S):
    """Lampu merah kecil di titik tertinggi tiap gedung di atas 90 m."""
    m = P("Malam | Lampu pesawat").selesai(Base_Color=(0.0, 0.0, 0.0), Emission_Color=(1.0, .030, .015), Emission_Strength=22.0)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.42 * S)
    me = bpy.data.meshes.new("Malam lampu pesawat")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    ada, n = {}, 0
    for o in L:
        X = [o] if o.type == "MESH" else [q for q in o.instance_collection.all_objects if q.type == "MESH"]
        kunci = tuple(q.data.name for q in X)
        if kunci not in ada:                                         # titik puncak dihitung sekali per bentuk gedung
            if any(b and any(k in b.name.lower() for k in ("lampu pesawat", "aviation", "obstruction")) and not b.name.startswith("Malam |") for q in X for b in q.data.materials):
                ada[kunci] = []
            else:
                Q = []
                for q in X:
                    v = np.empty(len(q.data.vertices) * 3, "f4")
                    q.data.vertices.foreach_get("co", v)
                    A = np.array(q.matrix_world if o.type != "MESH" else [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
                    Q.append(v.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3])
                Q = np.concatenate(Q) if Q else np.zeros((1, 3))
                T = Q[Q[:, 2] > Q[:, 2].max() - .004 * max(1e-6, np.ptp(Q[:, 2]))]
                a = T[(T[:, 0] + T[:, 1]).argmax()]
                b = T[(T[:, 0] + T[:, 1]).argmin()]
                ada[kunci] = [a] if np.linalg.norm(a - b) < 3 * S else [a, b]
        lo, hi = kotak(o)
        if hi[2] - lo[2] < 90 * S:
            continue
        for q in ada[kunci]:
            w = o.matrix_world @ V(q)
            taruh("Lampu pesawat", me, None, (w.x, w.y, w.z + .3 * S))
            n += 1
    return n


def mundurkan(s, L, pusat, S, burung):
    """Geser gedung menjauh dari stadion. Gedung yang akan masuk ke jalur kamera atau burung dibiarkan di tempatnya."""
    for o in L:
        if "malam_asal" not in o:
            o["malam_asal"] = tuple(o.location)
        o.location = o["malam_asal"]
    if MUNDUR <= 0:
        return 0, 0
    bpy.context.view_layer.update()
    f0, T = s.frame_current, []
    K = {m.camera for m in s.timeline_markers if m.camera} | ({s.camera} if s.camera else set())
    b = max((o for o in keluarga(burung) if o.type == "MESH"), key=lambda o: len(o.data.vertices)) if burung else None
    r_b = .55 * max(b.dimensions) if b else 0
    bergerak = any(o and (o.animation_data or o.parent or o.constraints) for o in (*K, burung if isinstance(burung, bpy.types.Object) else None))
    for f in np.linspace(s.frame_start, s.frame_end, 90 if bergerak else 1):
        s.frame_set(int(f))
        T += [(*k.matrix_world.translation, 4 * S) for k in K]
        if b:
            c = sum((b.matrix_world @ V(q) for q in b.bound_box), V()) / 8
            T.append((*c, r_b))
    s.frame_set(f0)
    T = np.array(T).reshape(-1, 4)
    n = tetap = 0
    for o in L:
        lo, hi = kotak(o)
        c, jari = (lo + hi) / 2, float(np.hypot(*(hi - lo)[:2]) / 2)
        d = c[:2] - np.array(pusat[:2])
        j = np.linalg.norm(d)
        if j < 1e-6:
            continue
        g = d / j * MUNDUR * S
        baru = c[:2] + g
        if len(T) and ((np.hypot(T[:, 0] - baru[0], T[:, 1] - baru[1]) < jari + T[:, 3]) & (T[:, 2] - T[:, 3] < hi[2])).any():
            tetap += 1
            continue
        o.location.x += g[0]
        o.location.y += g[1]
        n += 1
    return n, tetap


# ================================================================ 2. stadion dan lantai

def lobi(st, S, pusat, atap):
    """Kaca tembus pandang, ruang lobi di belakangnya, dan lampu tersembunyi. Tulisan diredupkan."""
    L = keluarga(st)
    kaca = [o for o in L if o.type == "MESH" and any(k in o.name.lower() for k in ("kaca", "glass", "lobi", "lobby")) and "malam" not in o.name.lower()]
    redup = 0
    for o in L:
        huruf = o.type == "FONT" or any(k in o.name.lower() for k in ("papan nama", "huruf", "sign", "text", "logo"))
        for m in o.data.materials:
            if not m or not m.use_nodes or o in kaca:
                continue
            for n in m.node_tree.nodes:
                if n.type in ("BSDF_PRINCIPLED", "EMISSION"):
                    e = n.inputs["Emission Strength" if n.type == "BSDF_PRINCIPLED" else "Strength"]
                    batas = HURUF if huruf else 5.0
                    if not e.is_linked and e.default_value > batas:
                        e.default_value = batas
                        redup += 1
    if not kaca:
        print("PERIKSA: kaca lobi tidak dikenali; lampu lobi dilewati.")
        return redup, 0
    p = P("Malam | Kaca lobi")
    pos = p.n("ShaderNodeTexCoord").outputs["Object"]
    g = p.n("ShaderNodeBsdfPrincipled", {"Base Color": (.015, .022, .026, 1), "Roughness": .06, "IOR": 1.52, "Normal": p.n("ShaderNodeBump", {"Strength": .08, "Distance": .1 * S, "Height": p.derau(pos, .5, 2.0)}).outputs[0]})
    x = p.n("ShaderNodeMixShader", {0: p.h("ADD", p.h("MULTIPLY", p.n("ShaderNodeFresnel", {0: 1.52}).outputs[0], .9), .12, jepit=True), 1: p.n("ShaderNodeBsdfTransparent", {0: (.60, .66, .66, 1)}).outputs[0], 2: g.outputs[0]})
    p.n("ShaderNodeOutputMaterial", {0: x.outputs[0]})
    k = P("Malam | Interior lobi")
    pos = k.n("ShaderNodeVectorMath", {0: k.n("ShaderNodeNewGeometry").outputs["Position"], 1: (1 / S,) * 3}, operation="MULTIPLY").outputs[0]
    q = k.pisah(pos)
    s_ = k.h("ADD", q[0], q[1])
    panel = k.halus(k.h("PINGPONG", s_, 1.3), .0, .05, .30, 1.0)
    pintu = k.h("LESS_THAN", k.n("ShaderNodeTexWhiteNoise", {1: k.h("FLOOR", k.h("DIVIDE", s_, 5.2))}, noise_dimensions="1D").outputs["Value"], .35)
    interior = k.selesai(Base_Color=k.campur(k.h("MULTIPLY", pintu, .85), k.campur(panel, (.09, .06, .04), k.campur(k.derau(pos, .3, 4.0), (.36, .25, .16), (.56, .47, .37))), (.05, .045, .042)), Roughness=.55)
    n = 0
    for o in kaca:
        o.data.materials.clear()
        o.data.materials.append(p.m)
        o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
        lo, hi = kotak(o)
        if min(hi[0] - lo[0], hi[1] - lo[1]) < .5 * atap:            # hanya kaca yang mengelilingi gedung
            continue
        for skala, nama in ((.80, "Malam interior lobi"),):
            me = o.data.copy()
            me.materials.clear()
            me.materials.append(interior)
            c = o.matrix_world.inverted() @ V((pusat.x, pusat.y, (lo[2] + hi[2]) / 2))
            for v in me.vertices:
                v.co = V((c.x + (v.co.x - c.x) * skala, c.y + (v.co.y - c.y) * skala, v.co.z))
            taruh(nama, me).matrix_world = o.matrix_world.copy()
        N = max(10, round(2 * ((hi[0] - lo[0]) + (hi[1] - lo[1])) / (13 * S)))
        X = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])[:, :2] - np.array(pusat[:2])
        for i in range(N):                                           # lampu langit-langit, di antara kaca dan dinding dalam
            a = 2 * math.pi * i / N
            d = np.array([math.cos(a), math.sin(a)])
            r = .90 * float((X @ d)[(np.abs(X @ np.array([-d[1], d[0]])) < .09 * atap)].max(initial=.45 * atap))
            l = bpy.data.lights.new("Malam lampu lobi", "AREA")
            l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", 7 * S, 1.4 * S, LOBI * S * S, (1.0, .64, .34)
            l.volume_factor = .3
            taruh("Malam lampu lobi", l, None, (pusat.x + d[0] * r, pusat.y + d[1] * r, hi[2] - .25 * S)).rotation_euler.z = a + math.pi / 2
            n += 1
    return redup, n


def basahkan(s, S, gedung):
    """Genangan tipis di atas bahan lantai yang sudah ada: gelap, licin, dan memantul tajam."""
    M = {}
    bukan = {x.name for x in gedung}
    for o in s.objects:
        n = o.name.lower()
        if o.type == "MESH" and o.name not in bukan and any(k in n for k in LANTAI) and not any(k in n for k in ("pohon", "tree", "tiang", "lampu", "lamp", "rumput", "grass", "bak ")):
            for m in o.data.materials:
                if m and m.use_nodes:
                    M[m.name] = m
    n = 0
    for m in M.values():
        t = m.node_tree
        b = next((x for x in t.nodes if x.type == "BSDF_PRINCIPLED"), None)
        if not b or any(x.name.startswith("Malam") for x in t.nodes):
            continue

        def baru(jenis, k, **a):
            x = t.nodes.new(jenis)
            x.name = "Malam " + k
            for i, v in a.items():
                setattr(x, i, v)
            return x
        g, v, d, r = baru("ShaderNodeNewGeometry", "g"), baru("ShaderNodeVectorMath", "v", operation="MULTIPLY"), baru("ShaderNodeTexNoise", "d"), baru("ShaderNodeMapRange", "r", interpolation_type="SMOOTHSTEP")
        v.inputs[1].default_value = (1 / S,) * 3
        d.inputs["Scale"].default_value, d.inputs["Detail"].default_value, d.inputs["Roughness"].default_value = .075, 7.0, .55
        a = .64 - .28 * BASAH
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = a, a + .07
        t.links.new(g.outputs["Position"], v.inputs[0])
        t.links.new(v.outputs[0], d.inputs["Vector"])
        t.links.new(d.outputs[0], r.inputs["Value"])
        w = r.outputs[0]                                             # 0 lembap, 1 tergenang
        for soket, jenis, basah in (("Roughness", "FLOAT", .045), ("Base Color", "RGBA", (.42, .43, .46, 1))):
            i = b.inputs[soket]
            asal = i.links[0].from_socket if i.is_linked else None
            x = baru("ShaderNodeMix", soket, data_type=jenis)
            if jenis == "FLOAT":
                x.inputs[3].default_value = basah
                k = baru("ShaderNodeMath", "lembap", operation="MULTIPLY")           # seluruh lantai sedikit lebih licin daripada siang hari
                k.inputs[1].default_value = .72
                if asal:
                    t.links.new(asal, k.inputs[0])
                else:
                    k.inputs[0].default_value = i.default_value
                t.links.new(k.outputs[0], x.inputs[2])
                t.links.new(w, x.inputs[0])
                t.links.new(x.outputs[0], i)
            else:
                x.blend_type = "MULTIPLY"
                if asal:
                    t.links.new(asal, x.inputs[6])
                else:
                    x.inputs[6].default_value = i.default_value
                x.inputs[7].default_value = basah
                t.links.new(w, x.inputs[0])
                t.links.new(x.outputs[2], i)
        if not b.inputs["Coat Weight"].is_linked:
            t.links.new(w, b.inputs["Coat Weight"])
            b.inputs["Coat Roughness"].default_value, b.inputs["Coat IOR"].default_value = .03, 1.33
        n += 1
    return n, sorted(M)


# ================================================================ 3. langit, kabut, bara

def langit(s):
    """Langit malam kota: nyaris hitam kebiruan di atas, pendar polusi cahaya di cakrawala, dan bulan sebagai lampu tepi."""
    w = bpy.data.worlds.get("Malam | Langit") or bpy.data.worlds.new("Malam | Langit")
    s.world, w.use_nodes = w, True
    p = P.__new__(P)
    p.t = w.node_tree
    p.t.nodes.clear()
    z = p.pisah(p.n("ShaderNodeVectorMath", {0: p.n("ShaderNodeTexCoord").outputs["Generated"]}, operation="NORMALIZE").outputs[0])[2]
    n = p.derau(p.n("ShaderNodeTexCoord").outputs["Generated"], 2.4, 6.0)
    c = p.campur(p.halus(z, -.02, .55), (.052, .040, .034), (.0045, .0075, .017))
    c = p.campur(p.h("MULTIPLY", p.halus(n, .48, .72), p.halus(z, .0, .5, .45, .15)), c, (.040, .036, .038))                    # awan tipis memantulkan cahaya kota
    p.n("ShaderNodeOutputWorld", {0: p.n("ShaderNodeBackground", {0: c, 1: LANGIT}).outputs[0]})


def bulan(s, pusat, S, burung):
    """Cahaya biru dari belakang burung terhadap kamera, supaya siluetnya terbaca."""
    a = V((-.5, .8, 0))
    if s.camera:
        d = pusat - s.camera.matrix_world.translation
        a = V((d.x, d.y, 0)).normalized()
    a = (a + V((-a.y, a.x, 0)) * .55).normalized()
    l = bpy.data.lights.new("Malam bulan", "SUN")
    l.energy, l.color, l.angle = .9, (.52, .68, 1.0), math.radians(.6)
    o = taruh("Malam bulan", l, None, pusat + V((0, 0, 200 * S)))
    o.rotation_euler = (-(a + V((0, 0, .62)))).to_track_quat("-Z", "Y").to_euler()
    L = keluarga(burung) if burung else []
    if CAHAYA_BURUNG <= 0 or not L:
        return
    k = bpy.data.collections.get("Malam | Hanya burung") or bpy.data.collections.new("Malam | Hanya burung")
    for x in L:
        if x.name not in k.objects:
            k.objects.link(x)
    samping = V((-a.y, a.x, 0))
    for nama, arah, kuat, warna in (("Malam tepi burung", a + V((0, 0, .45)), 5.0, (.50, .68, 1.0)), ("Malam isi burung", -a * .8 - samping * .5 + V((0, 0, .55)), 2.4, (1.0, .74, .48))):
        l = bpy.data.lights.new(nama, "SUN")
        l.energy, l.color, l.angle, l.volume_factor = kuat * CAHAYA_BURUNG, warna, math.radians(6), 0.0
        o = taruh(nama, l, None, pusat + V((0, 0, 210 * S)))
        o.rotation_euler = (-arah).to_track_quat("-Z", "Y").to_euler()
        o.light_linking.receiver_collection = k


def kabut(s, S, dasar):
    for o in s.objects:
        if o.name.startswith(KABUT_LAMA) and NAMA not in [c.name for c in o.users_collection]:
            o.animation_data_clear()
            o.hide_render = o.hide_viewport = True
    X = [o.matrix_world.translation for o in s.objects if o.type == "MESH" and not o.hide_render and max(o.dimensions) < 3000 * S]
    lo, hi = (V([f(p[i] for p in X) for i in range(3)]) for f in (min, max))
    p = P("Malam | Haze")
    z = p.pisah(p.n("ShaderNodeNewGeometry").outputs["Position"])[2]
    v = p.n("ShaderNodeVolumePrincipled", {"Color": (*WARNA_KABUT, 1), "Anisotropy": .45, "Density": p.halus(z, dasar, dasar + 380 * S, KABUT / S, 0.0)})
    p.t.links.new(v.outputs[0], p.n("ShaderNodeOutputMaterial").inputs["Volume"])
    me = bpy.data.meshes.new("Malam haze")
    r = 120 * S
    me.from_pydata([(x, y, h) for h in (dasar - 3 * S, dasar + 380 * S) for x, y in ((lo.x - r, lo.y - r), (hi.x + r, lo.y - r), (hi.x + r, hi.y + r), (lo.x - r, hi.y + r))], [],
                   [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.materials.append(p.m)
    o = taruh("Malam haze", me)
    o.display_type, o.hide_select = "WIRE", True


def bara(s):
    """Bara lebih jarang dan ukurannya beragam: sebagian besar sangat kecil."""
    r, L = np.random.default_rng(BENIH), []
    lepas = [o for o in s.objects if any(k in o.name.lower() for k in BARA) and not o.name.startswith("Malam")]
    for o in lepas:
        q = o.data.attributes.get("besar") if o.type == "MESH" else None
        if q:                                                        # bara Geometry Nodes dengan atribut ukuran per titik
            n = len(q.data)
            x = np.empty(n, "f4")
            a = o.data.attributes.get("besar_asal")
            (a or q).data.foreach_get("value", x)
            if not a:
                a = o.data.attributes.new("besar_asal", "FLOAT", "POINT")
                a.data.foreach_set("value", x)
                q = o.data.attributes["besar"]
            y = float(np.median(x)) * np.clip(.42 * np.exp(r.normal(0, .62, n)), .12, 2.0)
            y[r.random(n) > BARA_SISA] = 0
            q.data.foreach_set("value", y.astype("f4"))
            L.append(o.name)
    for o in s.objects:
        for ps in o.particle_systems:
            if any(k in (ps.name + ps.settings.name + o.name).lower() for k in BARA):
                a = ps.settings
                a["malam_asal"] = a.get("malam_asal") or [a.count, a.particle_size]
                a.count, a.particle_size, a.size_random = max(1, int(a["malam_asal"][0] * BARA_SISA)), a["malam_asal"][1] * .6, .9
                L.append(ps.name)
    P_ = [o for o in lepas if o.name not in L and o.type == "MESH" and not o.modifiers and max(o.dimensions) > 0]
    if len(P_) > 20:                                                 # bara berupa ratusan objek terpisah
        for o in P_:
            o.delta_scale = (float(np.clip(.45 * math.exp(r.normal(0, .6)), .15, 1.6)),) * 3
            if r.random() > BARA_SISA:
                o.hide_render = o.hide_viewport = True
        L.append(f"{len(P_)} objek")
    return L


# ================================================================ 4. kamera

def kamera(s, burung, pusat, S):
    K = {m.camera for m in s.timeline_markers if m.camera} | ({s.camera} if s.camera else set())
    for c in K:
        d = c.data.dof
        d.use_dof, d.aperture_blades = True, 9
        if isinstance(burung, bpy.types.Object):
            d.focus_object = burung
        jauh = max(1e-3, ((burung.matrix_world.translation if isinstance(burung, bpy.types.Object) else pusat) - c.matrix_world.translation).length)
        if not d.focus_object:
            d.focus_distance = jauh
        if not (c.data.animation_data and c.data.animation_data.action):
            d.aperture_fstop = FSTOP if not BLUR_LATAR else (c.data.lens / 1000) ** 2 / (jauh * BLUR_LATAR / 1920 * .036)
    return len(K)


def utama():
    s = bpy.context.scene
    koleksi_baru()
    bpy.context.view_layer.update()
    st, burung = cari(STADION), cari(BURUNG, False)
    L = [o for o in keluarga(st) if o.type == "MESH"]
    A = [o for o in L if any(k in o.name.lower() for k in ("atap membran", "atap metal", "roof"))] or [o for o in L if "atap" in o.name.lower()] or L
    at = max(A, key=lambda o: o.dimensions.x * o.dimensions.y)
    S = METER or min(at.dimensions.x, at.dimensions.y) / 68
    lo, hi = kotak(at)
    pusat = V(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2]))
    dasar = min(kotak(o)[0][2] for o in L)
    G = kumpulan_gedung(s)
    if not G:
        print("PERIKSA: tidak ada gedung yang dikenali. Isi GEDUNG atau AWALAN_GEDUNG.")
    geser = mundurkan(s, G, pusat, S, burung)
    bpy.context.view_layer.update()
    print("GEDUNG", len(G), "| bahan diganti (utuh, panel kaca)", pasang_gedung(G, S), "| digeser", geser[0], "tetap di tempat", geser[1], "| lampu pesawat", lampu_pesawat(G, S))
    print("STADION (emisi diredupkan, lampu lobi)", lobi(st, S, pusat, min(at.dimensions.x, at.dimensions.y)))
    print("LANTAI BASAH", *basahkan(s, S, G))
    if GANTI_LANGIT:
        langit(s)
        for o in s.objects:                                          # matahari siang atau senja tidak ikut ke malam hari
            if o.type == "LIGHT" and o.data.type == "SUN" and not o.name.startswith("Malam"):
                o.hide_render = True
    bulan(s, pusat, S, burung)
    kabut(s, S, dasar)
    print("BARA", bara(s) or "tidak ditemukan", "| KAMERA", kamera(s, burung, pusat, S))
    cycles(s, SAMPEL, "AgX - Punchy", EKSPOSUR)
    compositor(s, 1.8, -.65, (.950, .985, 1.045), (1.050, 1.010, .935), None, .004, .2, .05)
    print(f"MALAM SCBD selesai: 1 m = {S:.3f} satuan")


if __name__ == "__main__":
    utama()
