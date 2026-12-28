"""Tennis Indoor Senayan: model, bahan PBR, plaza, jalan, pepohonan, cahaya senja, dan color grading. Blender 4.2 - 5.x, Cycles.

CARA PAKAI: buka berkas Blender baru, lalu Scripting > Open > berkas ini > Run Script. Skala meter. Tidak memulai render, aman dijalankan ulang.
Modelnya berada di bawah objek "Tennis_Indoor_Senayan"; pindahkan atau skalakan objek itu untuk memindahkan seluruh gedung.

DARI MANA BENTUKNYA
  Atap bertingkat, arah rusuk, bibir gelap, dan kisi dinding mengikuti foto udara gedung aslinya.
  Lantai dasar (kaca, kolom, tangga, kanopi) tidak terlihat di foto itu, jadi bagian tersebut perkiraan.
  Denah di OpenStreetMap sekitar 74 x 66 m. Untuk ukuran itu pakai PANJANG, LEBAR = 74.0, 66.0.

INGIN LEBIH TERANG / GELAP?  EKSPOSUR (+0.3 / -0.3). Matahari: MATAHARI. Bayangan: LANGIT. Kabut: KABUT.
"""
import math
import random

import bpy
from mathutils import Vector as V

PANJANG, LEBAR, TINGGI = 90.0, 70.0, 22.0       # meter
SUDUT = 17.0                 # jari-jari sudut membulat
JARAK_SIRIP = 0.42           # jarak antar-bilah fasad
CELAH = 0.70                 # celah gelap antara bilah dan dinding
TINGKAT = 1.7                # tinggi tingkat atap di tengah
LINGKUNGAN = True            # plaza, jalan, pepohonan, lampu jalan
PENCAHAYAAN = True           # langit, kabut, kamera, render, compositor. False = hanya membangun gedung
POHON = 46
ELEVASI, ARAH = 14.0, 228.0  # matahari, derajat
MATAHARI, LANGIT = 0.75, 0.24
KABUT = 0.001                # per meter
EKSPOSUR = 0.0
SAMPEL = 192
NAMA = "KIC | Tennis Indoor"
BENIH = 4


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


# ================================================================ bentuk

A, B_ = PANJANG / 2, LEBAR / 2
XS = .50 * A                                    # batas panel atap tengah dan panel samping
TX, TY, LANDAI = .50 * A, .45 * B_, 2.6         # setengah ukuran tingkat atap, lebar bidang miringnya
Z_ATAP = TINGGI - TINGKAT - .9                  # puncak atap bawah


class Jaring:
    """Kumpulan bidang untuk satu mesh. m = nomor bahan, arah = arah rusuk (0 sejajar Y, 1 sejajar X)."""

    def __init__(self):
        self.v, self.f, self.m, self.a = [], [], [], []

    def tambah(self, v, f, m=0, arah=0):
        k = len(self.v)
        self.v += [tuple(p) for p in v]
        self.f += [tuple(i + k for i in q) for q in f]
        self.m += [m] * len(f)
        self.a += [arah] * len(f)

    def kotak(self, c, s, m=0):
        x, y, z = (k / 2 for k in s)
        self.tambah([(c[0] + a * x, c[1] + b * y, c[2] + d * z) for d in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                    [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)

    def lapis(self, P_, m=0, tutup=(False, False), putar=False):
        """Sambungkan beberapa cincin titik. putar = cincin terakhir bertemu lagi dengan yang pertama."""
        n, k = len(P_[0]), len(P_)
        f = [(j * n + i, j * n + (i + 1) % n, ((j + 1) % k) * n + (i + 1) % n, ((j + 1) % k) * n + i) for j in range(k if putar else k - 1) for i in range(n)]
        self.tambah([p for c in P_ for p in c], f + [tuple(range(n - 1, -1, -1))] * tutup[0] + [tuple(range((k - 1) * n, k * n))] * tutup[1], m)

    def pita(self, titik, samping, lebar, tinggi, m=0, arah=0):
        """Batang tipis di atas permukaan, mengikuti titik-titiknya."""
        w = samping * (lebar / 2)
        up = V((0, 0, tinggi))
        v = [q for p in titik for q in (p - w, p + w, p + w * .6 + up, p - w * .6 + up)]
        e = 4 * (len(titik) - 1)
        self.tambah(v, [(4 * i + a, 4 * i + 4 + a, 4 * i + 4 + (a + 1) % 4, 4 * i + (a + 1) % 4) for i in range(len(titik) - 1) for a in range(4)] + [(0, 1, 2, 3), (e + 3, e + 2, e + 1, e)], m, arah)

    def pipa(self, titik, jari, m=0, n=7):
        T = [V(p) for p in titik]
        r = jari if isinstance(jari, (list, tuple)) else [jari] * len(T)
        P_ = []
        for i, p in enumerate(T):
            q = (T[min(len(T) - 1, i + 1)] - T[max(0, i - 1)]).to_track_quat("Z", "Y")
            P_.append([p + q @ V((r[i] * math.cos(2 * math.pi * k / n), r[i] * math.sin(2 * math.pi * k / n), 0)) for k in range(n)])
        self.lapis(P_, m, (True, True))

    def objek(self, nama, bahan, induk, halus=False):
        me = bpy.data.meshes.new(nama)
        me.from_pydata(self.v, [], self.f)
        for b in bahan:
            me.materials.append(b)
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", [halus] * len(self.f))
        me.attributes.new("arah", "FLOAT", "FACE").data.foreach_set("value", [float(x) for x in self.a])
        return taruh(nama, me, induk)


def bulat(a, b, r, z, n=14):
    """Persegi panjang bersudut membulat, berlawanan arah jarum jam."""
    return [V((cx + r * math.cos(math.radians(t + 90 * i / n)), cy + r * math.sin(math.radians(t + 90 * i / n)), z))
            for cx, cy, t in ((a - r, -b + r, -90), (a - r, b - r, 0), (-a + r, b - r, 90), (-a + r, -b + r, 180)) for i in range(n + 1)]


def tepi(u, a, b, r):
    """Setengah bentang ke arah b pada jarak u dari tengah, untuk persegi bersudut membulat."""
    e = max(0.0, abs(u) - (a - r))
    return b - r + math.sqrt(max(0.0, r * r - e * e))


def tinggi(x, y):
    """Permukaan atap: bidang bawah melandai ke tepi, lalu satu tingkat yang lebih tinggi di tengah."""
    bawah = Z_ATAP - .038 * max(0.0, abs(y)) - .045 * max(0.0, abs(x) - XS)
    dasar = Z_ATAP - .038 * TY
    miring = min(TX - abs(x), TY - abs(y)) / LANDAI
    return max(bawah, min(dasar + .1 + TINGKAT * miring, dasar + TINGKAT + .030 * (TY - abs(y)))) if miring > 0 else bawah


def keliling(a, b, r, jarak):
    """Titik berjarak sama di keliling, dengan arah singgung dan normal ke luar."""
    T = bulat(a, b, r, 0, 40)
    L = [(T[(i + 1) % len(T)] - T[i]).length for i in range(len(T))]
    n = round(sum(L) / jarak)
    out, i, s0 = [], 0, 0.0
    for k in range(n):
        s = sum(L) * k / n
        while s > s0 + L[i]:
            s0 += L[i]
            i += 1
        p, q = T[i], T[(i + 1) % len(T)]
        t = (q - p).normalized()
        out.append((p + t * (s - s0), t, V((t.y, -t.x, 0))))
    return out


def gedung(I, M):
    r = SUDUT
    zt = TINGGI - TINGKAT - 1.0                                      # bibir atap
    z0 = 4.7                                                         # dasar kisi fasad
    # dinding dalam yang gelap, langit-langit teras, dan rangka mendatar di belakang bilah
    j = Jaring()
    d = .25 + CELAH
    z_tepi = tinggi(A - .3 * r, B_ - .3 * r) - .15                    # titik atap terendah, di sudut; dinding berhenti di bawahnya
    j.lapis([bulat(A - d, B_ - d, r - d, z) for z in (z0 - .2, z_tepi)], 0, (True, False))
    for k in range(7):
        z = z0 + .15 + (zt - z0 - .5) * k / 6
        j.lapis([bulat(A - x, B_ - x, r - x, q) for x, q in ((.34, z), (.20, z), (.20, z + .14), (.34, z + .14))], 1, putar=True)
    j.objek("Tennis dinding dalam", [M["gelap"], M["rangka"]], I)
    # bilah vertikal; kedalamannya bergelombang pelan supaya cahaya senja membentuk pola
    j = Jaring()
    for i, (p, t, n) in enumerate(keliling(A, B_, r, JARAK_SIRIP)):
        w, q = t * .035, n * (.20 + .055 * math.sin(i * .52) + .03 * math.sin(i * .17))
        P_ = []
        for u in (0, .5, 1):
            c = p - n * (.10 - .10 * math.sin(math.pi * u)) + V((0, 0, z0 + (zt - .15 - z0) * u))
            P_.append([c - w - n * .16, c + w - n * .16, c + w + q, c - w + q])
        j.lapis(P_, 0, (True, True))
    j.objek("Tennis fasad bilah", [M["bilah"]], I)
    # atap bawah: satu bidang bersudut membulat, dipotong di tiap garis lipatnya
    import bmesh
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(p) for p in bulat(A - .5, B_ - .5, r - .5, 0, 24)])
    for no, k in [((1, 0, 0), x) for x in (-XS, XS)] + [((0, 1, 0), 0.0)] + [((1, 0, 0), x) for x in (-TX + LANDAI, TX - LANDAI)] + [((0, 1, 0), y) for y in (-TY, TY)]:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=V(no) * k, plane_no=no)
    bm.faces.ensure_lookup_table()
    j = Jaring()
    for f in bm.faces:
        c = f.calc_center_median()
        v = [(p.co.x, p.co.y, Z_ATAP - .038 * abs(p.co.y) - .045 * max(0.0, abs(p.co.x) - XS)) for p in f.verts]
        if f.normal.z < 0:
            v.reverse()
        j.tambah(v, [tuple(range(len(v)))], 0, 1 if abs(c.x) > XS else 0)
    bm.free()
    # tingkat atap di tengah: sisi miring dan dua bidang atas yang bertemu di bubungan
    z1 = Z_ATAP - .038 * TY + .1
    x1, y1, zz = TX - LANDAI, TY - LANDAI, z1 - .1 + TINGKAT + .030 * LANDAI
    zr = z1 - .1 + TINGKAT + .030 * TY
    xr = TX - LANDAI * (zr - z1) / TINGKAT
    x1 = TX - LANDAI * (zz - z1) / TINGKAT
    y1 = TY - LANDAI * (zz - z1) / TINGKAT
    v = [(-TX, -TY, z1), (TX, -TY, z1), (TX, TY, z1), (-TX, TY, z1), (-x1, -y1, zz), (x1, -y1, zz), (x1, y1, zz), (-x1, y1, zz), (-xr, 0, zr), (xr, 0, zr)]
    j.tambah(v, [(0, 1, 5, 4), (2, 3, 7, 6), (4, 5, 9, 8), (6, 7, 8, 9)], 0, 0)
    j.tambah(v, [(1, 2, 6, 9, 5), (3, 0, 4, 8, 7)], 0, 1)
    j.tambah([p for a in ((-TX, -TY), (TX, -TY), (TX, TY), (-TX, TY)) for p in ((*a, z1), (*a, z1 - .7))], [(2 * i, 2 * i + 1, (2 * i + 3) % 8, (2 * i + 2) % 8) for i in range(4)], 1, 0)
    j.objek("Tennis atap metal", [M["atap"], M["rangka"]], I)
    # rusuk lembaran atap sungguhan tiap meter; gelombang halus di antaranya dari bump
    j = Jaring()
    for i in range(int(-XS) + 1, int(XS)):
        e = tepi(i, A - .5, B_ - .5, r - .5) - .05
        Y = sorted({-e, e, 0.0, *(k * q for k in (-1, 1) for q in (TY, TY - .0001, y1, TY - LANDAI) if abs(i) < TX)})
        j.pita([V((i, y, tinggi(i, y) + .005)) for y in Y], V((1, 0, 0)), .075, .055)
    for k in (-1, 1):
        for i in range(int(-B_) + 1, int(B_)):
            e = tepi(i, B_ - .5, A - .5, r - .5) - .05
            if e > XS + .5:
                j.pita([V((k * x, i, tinggi(k * x, i) + .005)) for x in (XS + .15, e)], V((0, 1, 0)), .075, .055, 0, 1)
    j.objek("Tennis rusuk", [M["atap"]], I)
    # nok putih di setiap garis lipat atap
    j = Jaring()
    for k in (-1, 1):
        e = tepi(XS, A - .5, B_ - .5, r - .5) - .1
        for a, b in ((-e, -TY), (TY, e)):
            j.pita([V((k * XS, y, tinggi(k * XS, y) + .02)) for y in (a, b)], V((1, 0, 0)), .55, .10)
        j.pita([V((k * xr, 0, zr + .02)), V((k * x1, y1, zz + .02)), V((k * TX, TY, z1 + .02))], V((1, 0, 0)), .45, .09)
        j.pita([V((k * xr, 0, zr + .02)), V((k * x1, -y1, zz + .02)), V((k * TX, -TY, z1 + .02))], V((1, 0, 0)), .45, .09)
        j.pita([V((x, k * y1, zz + .02)) for x in (-x1, x1)], V((0, 1, 0)), .40, .08)
        j.pita([V((x, k * TY, z1 + .02)) for x in (-TX, TX)], V((0, 1, 0)), .50, .09)
        for q in (-1, 1):                                            # jurai di tiap sudut
            c, a = V((k * XS, q * TY, 0)), V((k * (A - r), q * (B_ - r), 0)) + V((k, q, 0)).normalized() * (r - .6)
            u = (a - c).normalized()
            j.pita([V((*p.xy, tinggi(p.x, p.y) + .02)) for p in (c, a)], V((-u.y, u.x, 0)), .45, .09)
    j.pita([V((x, 0, zr + .03)) for x in (-xr, xr)], V((0, 1, 0)), .55, .10)
    j.objek("Tennis nok", [M["nok"]], I)
    # bibir gelap yang membingkai atap
    j = Jaring()
    j.lapis([bulat(A + x, B_ + x, r + x, z) for x, z in ((-.70, z_tepi - .2), (-.45, z_tepi - .2), (-.45, zt - .35), (.34, zt - .35), (.42, zt - .25), (.42, zt + .62), (.30, zt + .72), (-.62, zt + .72), (-.70, zt + .62))], 0, putar=True)
    j.objek("Tennis parapet", [M["rangka"]], I)
    # lantai dasar (perkiraan): kaca menjorok ke dalam, kolom miring, dan tangga masuk di sisi depan (-Y)
    j = Jaring()
    j.lapis([bulat(A - 4.2, B_ - 4.2, r - 4, z) for z in (.75, z0 - .2)], 0)
    j.objek("Tennis kaca lobi", [M["kaca"]], I)
    j = Jaring()
    j.lapis([bulat(A - 11, B_ - 11, r - 10, z) for z in (.7, z0 - .2)], 0, (False, False))
    j.lapis([bulat(A - .6, B_ - .6, r - .6, z) for z in (0.0, .74)], 1, (True, True))
    for p, t, n in keliling(A - 4.15, B_ - 4.15, r - 4, 2.0):
        c = p + V((0, 0, (z0 + .5) / 2))
        w, q = t * .05, n * .07
        j.lapis([[c + V((0, 0, h)) + a for a in (-w - q, w - q, w + q, -w + q)] for h in (-(z0 - .95) / 2, (z0 - .95) / 2)], 2, (True, True))
    for p, t, n in keliling(A - 1.6, B_ - 1.6, r - 1.5, 7.2):
        P_ = [[p + n * (k + y) + t * x + V((0, 0, z)) for x, y in ((-w, -.40), (w, -.40), (w, .40), (-w, .40))] for z, k, w in ((.0, -1.2, .42), (2.4, -.6, .34), (z0 - .1, .9, .60))]
        j.lapis(P_, 1, (True, True))
    j.kotak((0, -B_ - 3.4, z0 + .05), (26, 8.4, .5), 1)
    for x in (-12, -6, 6, 12):
        j.kotak((x, -B_ - 6.8, z0 / 2), (.5, .5, z0), 1)
    for i in range(5):
        j.kotak((0, -B_ - 1.6 - .42 * i, .37 - .075 * i), (24, .9, .74 - .15 * i), 1)
    j.objek("Tennis lantai dasar", [M["interior"], M["beton"], M["rangka"]], I)
    d_ = bpy.data.curves.new("Tennis papan nama", "FONT")
    d_.body, d_.size, d_.extrude, d_.align_x, d_.align_y, d_.space_character = "TENNIS INDOOR SENAYAN", 1.7, .10, "CENTER", "CENTER", 1.1
    d_.materials.append(M["huruf"])
    taruh("Tennis papan nama", d_, I, (0, -B_ - 7.72, z0 + 1.15)).rotation_euler.x = math.pi / 2
    for i, (p, t, n) in enumerate(keliling(A - 7.4, B_ - 7.4, r - 6.8, 14.0)):      # cahaya lobi dari lampu tersembunyi, bukan kaca yang menyala
        d_ = bpy.data.lights.new("Lampu lobi", "AREA")
        d_.shape, d_.size, d_.size_y, d_.energy, d_.color = "RECTANGLE", 9.0, 1.2, 260.0, (1.0, .70, .42)
        o = taruh("Lampu lobi", d_, I, p + V((0, 0, z0 - .35)))
        o.rotation_euler.z = math.atan2(t.y, t.x)


# ================================================================ bahan

def bahan():
    M = {}
    # atap: lembaran metal putih keabuan, kotor di sudut tingkatan, bergelombang rapat
    p = P("Tennis | Atap metal")
    pos = p.n("ShaderNodeTexCoord").outputs["Object"]
    q = p.pisah(pos)
    a = p.n("ShaderNodeAttribute", attribute_name="arah").outputs["Fac"]
    u = p.h("ADD", p.h("MULTIPLY", q[0], p.h("SUBTRACT", 1.0, a)), p.h("MULTIPLY", q[1], a))          # melintang rusuk
    w = p.h("ADD", p.h("MULTIPLY", q[1], p.h("SUBTRACT", 1.0, a)), p.h("MULTIPLY", q[0], a))          # sepanjang rusuk
    ombak = p.n("ShaderNodeTexWave", {"Vector": p.gabung(u), "Scale": 1.0 / .20 / 3.1831, "Distortion": 0.0}, wave_type="BANDS", bands_direction="X", wave_profile="SIN").outputs["Fac"]
    n1 = p.derau(pos, .09, 9.0)
    alir = p.derau(p.gabung(p.h("MULTIPLY", u, 1.5), p.h("MULTIPLY", w, .07), a), 1.0, 7.0)            # bekas hujan searah lembaran
    lembar = p.n("ShaderNodeTexWhiteNoise", {0: p.gabung(p.h("FLOOR", u), p.h("FLOOR", p.h("DIVIDE", w, 11.0)), a)}, noise_dimensions="3D").outputs["Value"]
    kotor = p.h("MAXIMUM", p.h("MULTIPLY", p.halus(n1, .44, .70), .42), p.h("MAXIMUM", p.h("MULTIPLY", p.halus(alir, .52, .74), .40), p.halus(p.ao(1.8), .45, .97, .72, 0.0)))
    c = p.campur(p.h("MULTIPLY_ADD", lembar, .6, .2), (.62, .635, .645), (.74, .745, .74))
    c = p.campur(kotor, c, (.27, .255, .225))
    sambung = p.halus(p.h("PINGPONG", w, 5.5), .0, .05, 1.0, 0.0)
    c = p.campur(p.h("MULTIPLY", sambung, .35), c, (.32, .32, .31))
    b = p.n("ShaderNodeBump", {"Strength": .55, "Distance": .035, "Height": p.h("ADD", ombak, p.h("MULTIPLY", sambung, .4))})
    b = p.n("ShaderNodeBump", {"Strength": .16, "Distance": .06, "Height": p.derau(pos, .45, 4.0), "Normal": b.outputs[0]})
    M["atap"] = p.selesai(Base_Color=c, Metallic=.25, Roughness=p.h("ADD", p.halus(p.derau(pos, .7, 7.0), .3, .7, .35, .55), p.h("MULTIPLY", kotor, .12)), Normal=b.outputs[0])
    # bilah fasad: aluminium doff, rona tiap bilah sedikit berbeda
    p = P("Tennis | Bilah aluminium")
    pos = p.n("ShaderNodeTexCoord").outputs["Object"]
    acak = p.n("ShaderNodeNewGeometry").outputs["Random Per Island"]
    n1 = p.derau(pos, .22, 7.0)
    c = p.campur(acak, (.330, .345, .360), (.455, .465, .475))
    c = p.campur(p.h("MULTIPLY", p.halus(n1, .42, .70), .38), c, (.225, .230, .232))
    q = p.pisah(pos)
    noda = p.h("MULTIPLY", p.halus(p.derau(p.gabung(p.h("MULTIPLY", q[0], 1.1), p.h("MULTIPLY", q[1], 1.1), p.h("MULTIPLY", q[2], .06)), 1.0), .50, .74), p.halus(q[2], 8.0, TINGGI, .15, .60))
    c = p.campur(noda, c, (.150, .142, .128))
    M["bilah"] = p.selesai(Base_Color=c, Metallic=.65, Roughness=p.h("ADD", p.halus(p.derau(pos, 3.0), .3, .7, .33, .47), p.h("MULTIPLY", noda, .2)))
    for k, nama, rona, kasar, lg in (("nok", "Nok putih", (.72, .73, .73), .48, .15), ("rangka", "Rangka gelap", (.085, .090, .098), .46, .60), ("gelap", "Dinding gelap", (.018, .019, .021), .85, 0.0)):
        p = P("Tennis | " + nama)
        pos = p.n("ShaderNodeTexCoord").outputs["Object"]
        d = p.h("MAXIMUM", p.h("MULTIPLY", p.halus(p.derau(pos, .6, 7.0), .46, .72), .35), p.halus(p.ao(.6), .3, .9, .5, 0.0))
        M[k] = p.selesai(Base_Color=p.campur(d, rona, tuple(.38 * x for x in rona)), Metallic=lg, Roughness=p.h("MULTIPLY_ADD", d, .25, kasar))
    p = P("Tennis | Beton")
    pos = p.n("ShaderNodeTexCoord").outputs["Object"]
    d = p.h("MAXIMUM", p.h("MULTIPLY", p.halus(p.derau(pos, .5, 9.0), .42, .70), .5), p.halus(p.ao(1.2), .3, .92, .7, 0.0))
    M["beton"] = p.selesai(Base_Color=p.campur(d, (.40, .385, .36), (.13, .118, .10)), Roughness=.82, Normal=p.n("ShaderNodeBump", {"Strength": .3, "Distance": .02, "Height": p.derau(pos, 5.0, 9.0)}).outputs[0])
    # kaca lobi: memantul di permukaan, tembus ke ruangan yang diterangi lampu
    p = P("Tennis | Kaca lobi")
    pos = p.n("ShaderNodeTexCoord").outputs["Object"]
    g = p.n("ShaderNodeBsdfPrincipled", {"Base Color": (.02, .03, .034, 1), "Roughness": .05, "IOR": 1.52, "Normal": p.n("ShaderNodeBump", {"Strength": .08, "Distance": .1, "Height": p.derau(pos, .5, 2.0)}).outputs[0]})
    x = p.n("ShaderNodeMixShader", {0: p.h("ADD", p.h("MULTIPLY", p.n("ShaderNodeFresnel", {0: 1.52}).outputs[0], .92), .10, jepit=True), 1: p.n("ShaderNodeBsdfTransparent", {0: (.66, .72, .72, 1)}).outputs[0], 2: g.outputs[0]})
    p.n("ShaderNodeOutputMaterial", {0: x.outputs[0]})
    M["kaca"] = p.m
    p = P("Tennis | Interior lobi")
    pos = p.n("ShaderNodeTexCoord").outputs["Object"]
    q = p.pisah(pos)
    panel = p.halus(p.h("PINGPONG", p.h("ADD", q[0], q[1]), 1.6), .0, .05, .35, 1.0)
    M["interior"] = p.selesai(Base_Color=p.campur(panel, (.10, .07, .05), p.campur(p.derau(pos, .3, 4.0), (.42, .30, .20), (.58, .50, .41))), Roughness=.6)
    M["huruf"] = P("Tennis | Huruf").selesai(Base_Color=(.75, .70, .60), Emission_Color=(1.0, .78, .50), Emission_Strength=1.3)
    # paving dan aspal: genangan tipis yang datar dan memantul
    for k, nama in (("paving", "Paving plaza"), ("aspal", "Aspal")):
        p = P("Tennis | " + nama)
        pos = p.n("ShaderNodeNewGeometry").outputs["Position"]
        basah = p.halus(p.derau(pos, .075 if k == "paving" else .05, 7.0, .55), .53, .60)
        lembap = p.halus(basah, 0.0, .55)
        if k == "paving":
            bt = p.n("ShaderNodeTexBrick", {"Vector": pos, "Scale": 1.0, "Mortar Size": .010, "Brick Width": .8, "Row Height": .4, "Color1": (.20, .19, .175, 1), "Color2": (.285, .27, .245, 1), "Mortar": (.06, .055, .048, 1)})
            c, tg, kering = bt.outputs[0], p.h("SUBTRACT", p.h("MULTIPLY", p.derau(pos, 9.0, 8.0), .5), bt.outputs["Fac"]), p.halus(p.derau(pos, 2.0), .3, .7, .55, .82)
        else:
            butir = p.derau(pos, 36.0, 3.0)
            c = p.campur(p.halus(p.derau(pos, .10, 8.0), .36, .66), (.026, .026, .028), (.066, .064, .060))
            c, tg, kering = p.campur(p.h("MULTIPLY", p.halus(butir, .55, .75), .25), c, (.17, .165, .155)), butir, p.halus(p.derau(pos, .8), .3, .7, .62, .88)
        c = p.campur(p.halus(p.ao(1.2, 4), .35, .95, .65, 0.0), c, (.045, .040, .032))
        c = p.campur(1.0, c, p.campur(lembap, (1.0, 1.0, 1.0), (.45, .46, .48)), "MULTIPLY")
        r = p.h("ADD", p.h("MULTIPLY", kering, p.h("SUBTRACT", 1.0, lembap)), p.h("MULTIPLY", p.h("ADD", .035, p.h("MULTIPLY", p.derau(pos, 1.1), .07)), lembap))
        nb = p.n("ShaderNodeBump", {"Strength": .5, "Distance": .012, "Height": p.h("MULTIPLY", tg, p.h("SUBTRACT", 1.0, p.h("MULTIPLY", basah, .97)))})
        M[k] = p.selesai(Base_Color=c, Roughness=r, Normal=nb.outputs[0], Coat_Weight=p.h("MULTIPLY", basah, .8), Coat_Roughness=.03, Coat_IOR=1.33)
    M["marka"] = P("Tennis | Marka jalan").selesai(Base_Color=(.62, .62, .58), Roughness=.6)
    p = P("Tennis | Rumput")
    pos = p.n("ShaderNodeNewGeometry").outputs["Position"]
    M["rumput"] = p.selesai(Base_Color=p.campur(p.halus(p.derau(pos, .9, 9.0), .35, .68), (.030, .052, .013), (.090, .118, .034)), Roughness=.95)
    M["kulit"] = P("Tennis | Kulit pohon").selesai(Base_Color=(.115, .085, .060), Roughness=.92)
    p = P("Tennis | Daun")
    c = p.campur(p.n("ShaderNodeNewGeometry").outputs["Random Per Island"], (.016, .042, .009), (.070, .125, .022))
    c = p.campur(p.h("MULTIPLY", p.n("ShaderNodeObjectInfo").outputs["Random"], .35), c, (.10, .12, .03))
    x = p.n("ShaderNodeMixShader", {0: .34, 1: p.n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .48}).outputs[0], 2: p.n("ShaderNodeBsdfTranslucent", {0: c}).outputs[0]})
    p.n("ShaderNodeOutputMaterial", {0: x.outputs[0]})
    M["daun"] = p.m
    M["bohlam"] = P("Tennis | Bohlam").selesai(Base_Color=(0.0, 0.0, 0.0), Emission_Color=(1.0, .68, .38), Emission_Strength=9.0)
    return M


# ================================================================ lingkungan

def pohon(i):
    """Satu pohon rindang: dahan dan ribuan daun, dalam meter."""
    r, j = random.Random(40 + i), Jaring()
    t = r.uniform(2.6, 3.6)
    d = V((r.uniform(-.3, .3), r.uniform(-.3, .3), t))
    j.pipa([(0, 0, -.5), d * .5, d], [.34, .24, .21], 0, 9)
    for k in range(9):
        a, L = 2.4 * k + r.uniform(-.3, .3), r.uniform(1.6, 3.7)
        u = V((math.cos(a), math.sin(a), 0))
        e = d + u * L + V((0, 0, r.uniform(1.4, 4.4)))
        j.pipa([d, d + (e - d) * .5 + V((0, 0, .5)), e], [.14, .08, .03], 0, 5)
        for _ in range(3):
            c, R = e + V([r.uniform(-1.0, 1.0) for _ in range(3)]), r.uniform(1.1, 1.8)
            for _ in range(300):
                q = V([r.gauss(0, 1) for _ in range(3)]).normalized() * R * r.random() ** .35
                q.z *= .75
                nr = (q + V((r.gauss(0, .5), r.gauss(0, .5), .8))).normalized()
                w = nr.cross(V((r.gauss(0, 1), r.gauss(0, 1), .1))).normalized()
                g, x, y = nr.cross(w), r.uniform(.045, .080), r.uniform(.10, .17)
                p = c + q
                j.tambah([p - g * y, p + w * x - g * y * .15, p + g * y, p - w * x - g * y * .15], [(0, 1, 2, 3)], 1)
    return j


def lingkungan(M):
    r = random.Random(BENIH)
    pa, pb = A + 17, B_ + 19
    j = Jaring()
    j.lapis([bulat(pa, pb, SUDUT + 9, z) for z in (-.35, 0.0)], 0, (True, True))
    j.objek("Tennis plaza", [M["paving"]], None)
    j = Jaring()
    j.tambah([(-420, -420, -.30), (420, -420, -.30), (420, 420, -.30), (-420, 420, -.30)], [(0, 1, 2, 3)])
    j.objek("Tennis tanah rumput", [M["rumput"]], None)
    # jalan mengelilingi plaza, dan dua jalan lurus di depan dan samping
    j = Jaring()
    d1, d2, rj = 9.0, 17.0, SUDUT + 18
    j.lapis([bulat(pa + x, pb + x, rj + x - 9, z) for x, z in ((d1, -.28), (d2, -.28), (d2, -.16), (d1, -.16))], 0, putar=True)
    for c, s in (((0, -pb - 34, -.22), (840, 15, .12)), ((-pa - 40, 0, -.225), (13, 840, .12)), ((0, -pb - 21, -.215), (15, 14, .12))):
        j.kotak(c, s)
    j.objek("Tennis jalan aspal", [M["aspal"]], None)
    j = Jaring()
    for i in range(-46, 47):
        j.kotak((9 * i, -pb - 34, -.152), (4.2, .13, .012))
        j.kotak((-pa - 40, 9 * i, -.157), (.13, 4.2, .012))
    for p, t, n in keliling(pa + 13, pb + 13, rj + 4, 7.0):
        w, q = t * 1.6, n * .06
        j.tambah([p + a + V((0, 0, -.150)) for a in (-w - q, w - q, w + q, -w + q)][::-1], [(3, 2, 1, 0)])
    j.objek("Tennis marka jalan", [M["marka"]], None)
    j = Jaring()                                                     # kerb di tepi plaza dan jalan
    for x in (0.0, d1 - .15, d2 + .15):
        rr = SUDUT + 9 + x
        j.lapis([bulat(pa + x + k, pb + x + k, rr + k, z) for k, z in ((-.14, -.32), (.14, -.32), (.14, .06), (-.14, .06))], 0, putar=True)
    j.objek("Tennis kerb", [M["beton"]], None)
    # pohon rindang di depan dan samping; jalan masuk dibiarkan terbuka
    T = []
    for i in range(5):
        k = pohon(i)
        me = bpy.data.meshes.new(f"Tennis pohon {i + 1}")
        me.from_pydata(k.v, [], k.f)
        me.materials.append(M["kulit"])
        me.materials.append(M["daun"])
        me.polygons.foreach_set("material_index", k.m)
        T.append(me)
    n = 0
    L = keliling(pa - 6.5, pb - 6.5, SUDUT + 3, 2 * (2 * pa + 2 * pb) / max(1, POHON) / 1.35)
    for baris, (jarak, L) in enumerate(((0.0, L), (27.0, keliling(pa + 21, pb + 21, rj + 12, 8.5)))):
        for p, t, nr in L:
            if (abs(p.x) < 17 and p.y < 0) or (baris == 0 and p.y > B_ * .7) or r.random() < .08:
                continue
            for _ in range(1 if baris == 0 else 2):
                q = p + nr * r.uniform(-1.2, 1.2 + 9 * baris) + t * r.uniform(-1.5, 1.5)
                if abs(q.y + pb + 34) < 10 or abs(q.x + pa + 40) < 9:
                    continue
                o = taruh("Tennis pohon", r.choice(T), None, (q.x, q.y, -.25 * baris))
                o.rotation_euler.z, o.scale = r.uniform(0, 6.28), (r.uniform(.85, 1.30),) * 3
                n += 1
    # tiang lampu kecil sebagai pembanding skala
    j = Jaring()
    j.pipa([(0, 0, -.3), (0, 0, 5.6), (0, .5, 6.0), (0, 1.3, 6.05)], [.09, .06, .05, .04], 0, 8)
    j.kotak((0, 1.45, 6.02), (.22, .6, .09), 0)
    j.kotak((0, 1.45, 5.965), (.18, .5, .02), 1)
    me = bpy.data.meshes.new("Tennis tiang lampu")
    me.from_pydata(j.v, [], j.f)
    for b in (M["rangka"], M["bohlam"]):
        me.materials.append(b)
    me.polygons.foreach_set("material_index", j.m)
    for p, t, nr in keliling(pa + 6, pb + 6, SUDUT + 15, 24.0):
        if not (abs(p.x) < 10 and p.y < 0):
            taruh("Tennis tiang lampu", me, None, (p.x, p.y, -.3)).rotation_euler.z = math.atan2(-nr.x, nr.y)
    return n


# ================================================================ cahaya, kamera, warna

def cahaya(s):
    w = bpy.data.worlds.get("KIC | Senja Tennis") or bpy.data.worlds.new("KIC | Senja Tennis")
    s.world, w.use_nodes = w, True
    t = w.node_tree
    t.nodes.clear()
    k = t.nodes.new("ShaderNodeTexSky")
    k.sky_type = "NISHITA" if LAMA else "MULTIPLE_SCATTERING"
    k.sun_disc, k.sun_size, k.sun_intensity = True, math.radians(.7), MATAHARI
    k.sun_elevation, k.sun_rotation = math.radians(ELEVASI), math.radians(ARAH)
    k.air_density, k.ozone_density = 1.2, 1.4
    setattr(k, "dust_density" if hasattr(k, "dust_density") else "aerosol_density", 2.2)
    b, o = t.nodes.new("ShaderNodeBackground"), t.nodes.new("ShaderNodeOutputWorld")
    b.inputs[1].default_value = LANGIT
    t.links.new(k.outputs[0], b.inputs[0])
    t.links.new(b.outputs[0], o.inputs[0])
    if KABUT > 0:
        p = P("Tennis | Kabut")
        z = p.pisah(p.n("ShaderNodeNewGeometry").outputs["Position"])[2]
        v = p.n("ShaderNodeVolumePrincipled", {"Color": (.96, .92, .86, 1), "Anisotropy": .6, "Density": p.halus(z, 0.0, 260.0, KABUT, 0.0)})
        p.t.links.new(v.outputs[0], p.n("ShaderNodeOutputMaterial").inputs["Volume"])
        j = Jaring()
        j.kotak((0, 0, 128), (838, 838, 260))
        o = j.objek("Kabut Tennis", [p.m], None)
        o.display_type, o.hide_select = "WIRE", True


def kamera(s):
    d = bpy.data.cameras.new("Kamera Tennis")
    d.lens, d.sensor_width, d.clip_end = 40, 36, 3000
    o = taruh("Kamera Tennis", d, None, (-104, -146, 66))
    a = V((4, 0, 6.0))
    o.rotation_euler = (a - o.location).to_track_quat("-Z", "Y").to_euler()
    d.dof.use_dof, d.dof.focus_distance, d.dof.aperture_fstop = True, (a - o.location).length, 2.8
    s.camera = o


def utama():
    s = bpy.context.scene
    koleksi_baru()
    M = bahan()
    I = taruh("Tennis_Indoor_Senayan")
    I.name, I.empty_display_size = "Tennis_Indoor_Senayan", 10
    gedung(I, M)
    n = lingkungan(M) if LINGKUNGAN else 0
    if PENCAHAYAAN:
        cahaya(s)
        kamera(s)
        cycles(s, SAMPEL, "AgX - Medium High Contrast", EKSPOSUR)
        compositor(s, 1.3, -.65, (.960, .990, 1.035), (1.055, 1.015, .940), ((0, 0), (.06, .054), (.18, .18), (.55, .572), (1, 1)), .005, .2)
    k = bpy.data.collections[NAMA].objects
    print("TENNIS INDOOR selesai:", len(k), "objek,", n, "pohon,", sum(len(o.data.polygons) for o in k if o.type == "MESH"), "bidang")


if __name__ == "__main__":
    utama()
