"""Monumen Nasional dan Tennis Indoor Senayan, dibangun dari ukuran dan foto aslinya. Blender 4.2 - 4.5, Cycles.

CARA PAKAI SENDIRI: Scripting > Open > Run Script. Kedua bangunan muncul di koleksi "KIC | Landmark", skala meter.
DARI SKRIP LAIN:   monas(S=...) dan tennis(S=..., ...) mengembalikan objek induk (Empty). S = satuan Blender per meter.

Ukuran Monas (Wikipedia): tinggi 132 m; pelataran cawan 45 x 45 m pada ketinggian 17 m; pelataran puncak 11 x 11 m pada 115 m; lidah api 14 m dan garis tengah 6 m.
Denah Tennis Indoor (OpenStreetMap): persegi 66 x 68 m bersudut bulat; atap membran putih melengkung dan kulit luar bersirip tegak mengikuti foto udara.
Tekstur 4K (CC0, Poly Haven) dipakai bila foldernya ada; bila tidak, bahan prosedural mengambil alih.
"""
import math
import os

import bpy
from mathutils import Vector as V

TEKSTUR = os.environ.get("KIC_TEKSTUR", "")      # folder berisi marble_01_*, brushed_concrete_*, square_brick_paving_*
NAMA = "KIC | Landmark"


# ---------------------------------------------------------------- bahan

class P:
    def __init__(self, nama):
        self.m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()

    def n(self, jenis, masuk=None, **atur):
        x = self.t.nodes.new(jenis)
        x.location = (200 * (len(self.t.nodes) % 12), -280 * (len(self.t.nodes) // 12))
        for k, v in atur.items():
            setattr(x, k, v)
        for k, v in (masuk or {}).items():
            self.isi(x.inputs[k], v)
        return x

    def isi(self, s, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, s)
        else:
            s.default_value = (*v, 1.0) if isinstance(v, tuple) and len(v) == 3 and s.type == "RGBA" else v

    def h(self, op, a, b=None, c=None):
        x = self.n("ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b, c)):
            if v is not None:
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

    def gambar(self, nama, pos, skala, data=False):
        """Tekstur 4K diproyeksikan dari tiga arah; None bila berkasnya tidak ada."""
        f = os.path.join(TEKSTUR, nama + "_4k.jpg")
        if not TEKSTUR or not os.path.exists(f) or os.path.getsize(f) < 1000:
            return None
        k = self.n("ShaderNodeVectorMath", {0: pos, 1: (skala,) * 3}, operation="MULTIPLY")
        x = self.n("ShaderNodeTexImage", {0: k.outputs[0]}, projection="BOX", projection_blend=.22)
        x.image = bpy.data.images.load(f, check_existing=True)
        if data:
            x.image.colorspace_settings.name = "Non-Color"
        return x.outputs[0]

    def selesai(self, **masuk):
        b = self.n("ShaderNodeBsdfPrincipled", {k.replace("_", " "): v for k, v in masuk.items()})
        self.n("ShaderNodeOutputMaterial", {0: b.outputs[0]})
        return self.m


def ruang(p):
    """Koordinat objek (ikut skala dan putaran bangunan) dan tinggi lokalnya, dalam meter."""
    pos = p.n("ShaderNodeTexCoord").outputs["Object"]
    return pos, p.n("ShaderNodeSeparateXYZ", {0: pos}).outputs


def marmer(balok=(2.2, 1.1)):
    """Marmer putih gading berurat, bernat, dengan bekas aliran air dan debu di sudut."""
    p = P("Monas | Marmer")
    pos, q = ruang(p)
    urat = p.gambar("marble_01_diff", pos, .16) or p.campur(p.halus(p.derau(pos, .55, 9.0), .42, .60), (.80, .78, .74), (.60, .58, .55))
    g = p.n("ShaderNodeNewGeometry")
    nr = p.n("ShaderNodeSeparateXYZ", {0: p.n("ShaderNodeTexCoord").outputs["Normal"]}).outputs
    datar = p.h("ADD", p.h("MULTIPLY", q[0], p.h("ABSOLUTE", nr[1])), p.h("MULTIPLY", q[1], p.h("ABSOLUTE", nr[0])))
    v = p.n("ShaderNodeCombineXYZ", {0: datar, 1: q[2]})
    bata = p.n("ShaderNodeTexBrick", {"Vector": v.outputs[0], "Scale": 1.0, "Mortar Size": .012, "Mortar Smooth": .3, "Brick Width": balok[0], "Row Height": balok[1],
                                      "Color1": (.93, .92, .90), "Color2": (1.0, 1.0, 1.0), "Mortar": (.55, .53, .50)}, offset=.5)
    c = p.campur(1.0, p.campur(.55, urat, (.82, .80, .75)), bata.outputs[0], "MULTIPLY")
    alir = p.derau(p.n("ShaderNodeVectorMath", {0: pos, 1: (1.6, 1.6, .05)}, operation="MULTIPLY").outputs[0], 1.0, 6.0)
    besar = p.derau(pos, .10, 7.0)
    kotor = p.h("MULTIPLY", p.halus(alir, .50, .72), p.halus(besar, .35, .65))
    ao = p.n("ShaderNodeAmbientOcclusion", {"Distance": 1.6}, samples=4)
    kotor = p.h("MAXIMUM", p.h("MULTIPLY", kotor, .50), p.halus(ao.outputs["AO"], .35, .92, .62, 0.0))
    c = p.campur(kotor, c, (.27, .245, .20))
    b = p.n("ShaderNodeBump", {"Strength": .5, "Distance": .03, "Height": p.h("SUBTRACT", p.h("MULTIPLY", p.derau(pos, 3.0, 8.0), .25), bata.outputs["Fac"])})
    return p.selesai(Base_Color=c, Roughness=p.h("MULTIPLY_ADD", kotor, .35, .34), Normal=b.outputs[0], Coat_Weight=.12, Coat_Roughness=.3)


def emas():
    """Lapisan emas di atas perunggu: aus di lekukan, mengilap di punggungnya."""
    p = P("Monas | Emas")
    pos, q = ruang(p)
    n1, n2 = p.derau(pos, .9, 8.0), p.derau(pos, 7.0, 6.0)
    lekuk = p.halus(p.n("ShaderNodeNewGeometry").outputs["Pointiness"], .44, .52)
    aus = p.h("MULTIPLY", p.h("SUBTRACT", 1.0, lekuk), p.halus(n1, .35, .62))
    c = p.campur(aus, p.campur(p.halus(n1, .4, .65), (1.0, .56, .13), (.86, .42, .085)), (.17, .085, .030))
    b = p.n("ShaderNodeBump", {"Strength": .25, "Distance": .05, "Height": n2})
    return p.selesai(Base_Color=c, Metallic=p.h("MULTIPLY_ADD", aus, -.35, 1.0), Roughness=p.h("MULTIPLY_ADD", n2, .22, p.h("MULTIPLY_ADD", aus, .30, .13)), Normal=b.outputs[0])


def beton(nama="Senayan | Beton", rona=(.52, .50, .47)):
    p = P(nama)
    pos, q = ruang(p)
    c = p.gambar("brushed_concrete_diff", pos, .22)
    n = p.derau(pos, .35, 8.0)
    c = p.campur(1.0, c, tuple(1.5 * x for x in rona), "MULTIPLY") if c else p.campur(p.halus(n, .35, .68), tuple(.55 * x for x in rona), rona)
    alir = p.derau(p.n("ShaderNodeVectorMath", {0: pos, 1: (1.2, 1.2, .06)}, operation="MULTIPLY").outputs[0], 1.0)
    ao = p.n("ShaderNodeAmbientOcclusion", {"Distance": 1.4}, samples=4)
    kotor = p.h("MAXIMUM", p.h("MULTIPLY", p.halus(alir, .52, .75), .55), p.halus(ao.outputs["AO"], .3, .9, .65, 0.0))
    r = p.gambar("brushed_concrete_rough", pos, .22, True)
    nr = p.gambar("brushed_concrete_nor", pos, .22, True)
    nm = p.n("ShaderNodeNormalMap", {"Strength": .5, "Color": nr}).outputs[0] if nr else p.n("ShaderNodeBump", {"Strength": .3, "Distance": .02, "Height": p.derau(pos, 5.0, 9.0)}).outputs[0]
    return p.selesai(Base_Color=p.campur(kotor, c, (.115, .10, .082)), Roughness=r if r else .82, Normal=nm)


def membran():
    """Membran atap putih: sedikit tembus cahaya, bersambungan, berdebu di lembah lipatannya."""
    p = P("Senayan | Membran atap")
    pos, q = ruang(p)
    n = p.derau(pos, .07, 8.0)
    debu = p.h("MULTIPLY", p.halus(n, .42, .70), .45)
    ao = p.n("ShaderNodeAmbientOcclusion", {"Distance": 1.2}, samples=4)
    debu = p.h("MAXIMUM", debu, p.halus(ao.outputs["AO"], .55, .97, .55, 0.0))
    sambung = p.halus(p.h("ABSOLUTE", p.h("SUBTRACT", p.h("PINGPONG", q[0], 2.0), 0.0)), 0.0, .035, 1.0, 0.0)
    c = p.campur(debu, (.86, .865, .87), (.44, .42, .385))
    c = p.campur(p.h("MULTIPLY", sambung, .35), c, (.45, .46, .47))
    b = p.n("ShaderNodeBump", {"Strength": .35, "Distance": .05, "Height": p.h("ADD", p.derau(pos, 1.1, 4.0), p.h("MULTIPLY", sambung, .4))})
    return p.selesai(Base_Color=c, Roughness=p.h("MULTIPLY_ADD", debu, .4, .38), Normal=b.outputs[0], Coat_Weight=.25, Coat_Roughness=.22, Subsurface_Weight=.06, Subsurface_Scale=.4)


def logam(nama="Senayan | Sirip aluminium", rona=(.62, .635, .65), kasar=.36, lg=.75):
    p = P(nama)
    pos, q = ruang(p)
    n = p.derau(pos, .8, 7.0)
    gores = p.derau(p.n("ShaderNodeVectorMath", {0: pos, 1: (6.0, 6.0, .25)}, operation="MULTIPLY").outputs[0], 1.0, 4.0)
    ao = p.n("ShaderNodeAmbientOcclusion", {"Distance": .8}, samples=4)
    kotor = p.h("MAXIMUM", p.h("MULTIPLY", p.halus(n, .5, .72), .30), p.halus(ao.outputs["AO"], .3, .9, .55, 0.0))
    return p.selesai(Base_Color=p.campur(kotor, rona, tuple(.32 * x for x in rona)), Metallic=lg, Roughness=p.h("MULTIPLY_ADD", gores, .28, p.h("MULTIPLY_ADD", kotor, .3, kasar - .14)))


def kaca(nama="Senayan | Kaca lobi", nyala=1.3):
    p = P(nama)
    pos, q = ruang(p)
    n = p.derau(pos, .28, 4.0)
    e = p.h("MULTIPLY", p.halus(n, .40, .62), nyala)
    b = p.n("ShaderNodeBump", {"Strength": .10, "Distance": .1, "Height": p.derau(pos, .6, 2.0)})
    return p.selesai(Base_Color=(.018, .026, .034), Metallic=.1, Roughness=.07, IOR=1.52, Normal=b.outputs[0], Emission_Color=(1.0, .56, .24), Emission_Strength=e)


def batu_lantai():
    p = P("Senayan | Lantai plaza")
    pos, q = ruang(p)
    c = p.gambar("square_brick_paving_diff", pos, .30)
    n = p.derau(pos, .11, 7.0)
    c = p.campur(p.halus(n, .35, .7), p.campur(1.0, c, (.55, .55, .55), "MULTIPLY"), p.campur(1.0, c, (1.15, 1.12, 1.05), "MULTIPLY")) if c else p.campur(n, (.20, .19, .175), (.40, .385, .36))
    nr = p.gambar("square_brick_paving_nor", pos, .30, True)
    nm = p.n("ShaderNodeNormalMap", {"Strength": .7, "Color": nr}).outputs[0] if nr else p.n("ShaderNodeBump", {"Strength": .3, "Distance": .02, "Height": p.derau(pos, 4.0)}).outputs[0]
    return p.selesai(Base_Color=c, Roughness=p.halus(n, .3, .7, .35, .8), Normal=nm)


def menyala(nama, warna, kuat):
    return P(nama).selesai(Base_Color=(0.0, 0.0, 0.0), Emission_Color=warna, Emission_Strength=kuat)


# ---------------------------------------------------------------- bentuk

def koleksi():
    k = bpy.data.collections.get(NAMA)
    if not k:
        k = bpy.data.collections.new(NAMA)
        bpy.context.scene.collection.children.link(k)
    return k


def objek(nama, v, f, m, induk, halus=False, bevel=0.0):
    me = bpy.data.meshes.new(nama)
    me.from_pydata([tuple(p) for p in v], [], f)
    me.materials.append(m)
    if halus:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.validate()
    import bmesh
    b_ = bmesh.new()
    b_.from_mesh(me)
    bmesh.ops.remove_doubles(b_, verts=b_.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(b_, edges=b_.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(b_, faces=b_.faces)
    b_.to_mesh(me)
    b_.free()
    o = bpy.data.objects.new(nama, me)
    koleksi().objects.link(o)
    o.parent = induk
    if bevel:
        b = o.modifiers.new("Tepi", "BEVEL")
        b.width, b.segments, b.limit_method, b.harden_normals = bevel, 2, "ANGLE", False
    return o


def induk(nama, S, letak=(0, 0, 0), putar=0.0):
    o = bpy.data.objects.new(nama, None)
    koleksi().objects.link(o)
    o.location, o.rotation_euler.z, o.scale, o.empty_display_size = letak, putar, (S,) * 3, 10
    return o


def cincin(P_, tutup_atas=True, tutup_bawah=True):
    """Sambungkan daftar potongan (masing-masing daftar titik sama banyak) menjadi satu benda tertutup."""
    n = len(P_[0])
    v = [p for c in P_ for p in c]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(P_) - 1) for i in range(n)]
    if tutup_atas:
        f.append(tuple(range((len(P_) - 1) * n, len(P_) * n)))
    if tutup_bawah:
        f.append(tuple(range(n - 1, -1, -1)))
    return v, f


def gelang(P_):
    """Potongan terakhir bertemu lagi dengan potongan pertama: cincin pejal tanpa tepi terbuka."""
    n, k = len(P_[0]), len(P_)
    return [p for c in P_ for p in c], [(j * n + i, j * n + (i + 1) % n, ((j + 1) % k) * n + (i + 1) % n, ((j + 1) % k) * n + i) for j in range(k) for i in range(n)]


def persegi(a, z, potong=0.0, b=None):
    """Persegi setengah lebar a x b pada tinggi z; potong > 0 = sudut dipepat (segi delapan)."""
    b = b or a
    if potong <= 0:
        return [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)]
    c = potong
    return [(-a + c, -b, z), (a - c, -b, z), (a, -b + c, z), (a, b - c, z), (a - c, b, z), (-a + c, b, z), (-a, b - c, z), (-a, -b + c, z)]


def bulat(a, b, r, z, n=12):
    """Persegi panjang bersudut bulat, 4 x (n + 1) titik, berlawanan arah jarum jam."""
    out = []
    for cx, cy, t0 in ((a - r, -b + r, -90), (a - r, b - r, 0), (-a + r, b - r, 90), (-a + r, -b + r, 180)):
        out += [(cx + r * math.cos(math.radians(t0 + 90 * i / n)), cy + r * math.sin(math.radians(t0 + 90 * i / n)), z) for i in range(n + 1)]
    return out


def kotak(c, s):
    x, y, z = (k / 2 for k in s)
    v = [(c[0] + a * x, c[1] + b * y, c[2] + d * z) for d in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def gabung(L):
    v, f = [], []
    for a, b in L:
        k = len(v)
        v += a
        f += [tuple(i + k for i in q) for q in b]
    return v, f


def monas(S=1.0, letak=(0, 0, 0), putar=0.0, halaman=True):
    I = induk("Monas", S, letak, putar)
    M, G, K, B = marmer(), emas(), kaca("Monas | Kaca pelataran", .5), beton("Monas | Beton", (.60, .58, .54))
    # alas: undakan persegi lebar dari marmer
    u = [cincin([persegi(40.5 - 1.05 * i, .34 * i), persegi(40.5 - 1.05 * i, .34 * (i + 1))]) for i in range(9)]
    objek("Monas undakan", *gabung(u), M, I, bevel=.04)
    z0 = 9 * .34
    # cawan: dinding melengkung ke luar dari alas sempit ke pelataran 45 x 45 m
    pr = []
    for i in range(25):
        t = i / 24
        pr.append((12.6 + 9.4 * (1 - math.cos(t * math.pi / 2)) ** .82 + .2 * t, z0 + 11.3 * math.sin(t * math.pi / 2) ** 1.04))
    cw = [persegi(a, z, .5 + 1.2 * k / 24) for k, (a, z) in enumerate(pr)]
    a1, z1 = pr[-1]
    cw += [persegi(22.5, z1 + .05, 1.7), persegi(22.5, 16.7, 1.7), persegi(22.05, 16.7, 1.6), persegi(22.05, 15.55, 1.6)]
    objek("Monas cawan", *cincin(cw), M, I, bevel=.05)
    # rusuk halus di bawah cawan
    r = []
    for s in range(4):
        cs, sn = round(math.cos(s * math.pi / 2)), round(math.sin(s * math.pi / 2))
        for x in range(-9, 10, 3):
            v = []
            for a, z in pr[3:]:
                for dx, da in ((-.16, 0), (.16, 0), (.16, .22), (-.16, .22)):
                    px, py = x * (a / 22.0) ** .35 + dx, -(a + da - .05)
                    v.append((px * cs - py * sn, px * sn + py * cs, z))
            n = len(v) // 4
            r.append((v, [(4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i) for k in range(n - 1) for i in range(4)] + [(3, 2, 1, 0), (4 * n - 4, 4 * n - 3, 4 * n - 2, 4 * n - 1)]))
    objek("Monas rusuk cawan", *gabung(r), M, I)
    # tugu: lebar 9 m di bawah, 5 m di atas, sisi sedikit cekung dan sudut dipepat, lalu mengembang di bawah pelataran puncak
    tg = []
    for i in range(41):
        t = i / 40
        a = 2.55 + 2.05 * (1 - t) ** 1.35
        tg.append(persegi(a, 15.6 + 92.4 * t, .62 * a / 4.6))
    for i in range(1, 9):
        t = i / 8
        a = 2.55 + 2.55 * t ** 1.9
        tg.append(persegi(a, 108.0 + 4.6 * t, .34 + .15 * t))
    objek("Monas tugu", *cincin(tg), M, I, bevel=.035)
    alur = []                                                               # alur tegak dangkal di tengah tiap sisi
    for s in range(4):
        cs, sn = round(math.cos(s * math.pi / 2)), round(math.sin(s * math.pi / 2))
        v = []
        for i in range(31):
            t = i / 30
            a = 2.55 + 2.05 * (1 - t) ** 1.35
            for x, y in ((-.22, a - .02), (.22, a - .02), (.22, a + .07), (-.22, a + .07)):
                v.append((x * cs + y * sn, x * sn - y * cs, 15.7 + 92.2 * t))
        alur.append((v, [(4 * k + i, 4 * k + (i + 1) % 4, 4 * k + 4 + (i + 1) % 4, 4 * k + 4 + i) for k in range(30) for i in range(4)] + [(3, 2, 1, 0), (120, 121, 122, 123)]))
    objek("Monas pilaster", *gabung(alur), M, I)
    # pelataran puncak: piringan miring, dinding rendah, kaca miring, atap yang melebar ke atas
    objek("Monas pelataran puncak", *cincin([persegi(5.0, 112.5, .5), persegi(7.6, 114.3, .75), persegi(7.6, 115.5, .75), persegi(7.25, 115.5, .7), persegi(7.25, 114.6, .7)]), M, I, bevel=.04)
    objek("Monas kaca puncak", *cincin([persegi(5.35, 114.55, .5), persegi(5.95, 117.05, .55)]), K, I)
    t = [kotak((x, -5.72, 115.8), (.14, .16, 2.6)) for x in (-4.6, -2.3, 0, 2.3, 4.6)]
    t = [([(p[0] * c - p[1] * q, p[0] * q + p[1] * c, p[2]) for p in v], f) for v, f in t for c, q in ((1, 0), (0, 1), (-1, 0), (0, -1))]
    objek("Monas tiang puncak", *gabung(t), B, I)
    objek("Monas atap puncak", *cincin([persegi(5.9, 116.9, .55), persegi(7.0, 118.1, .65), persegi(7.0, 118.5, .65), persegi(3.7, 118.75, .4)]), M, I, bevel=.04)
    # lidah api: cawan perunggu lalu nyala berpilin tujuh lidah yang meruncing dan sedikit condong
    objek("Monas alas api", *cincin([[(a * math.cos(2 * math.pi * i / 48), a * math.sin(2 * math.pi * i / 48), z) for i in range(48)] for a, z in ((2.7, 118.6), (2.2, 119.0), (2.35, 119.4), (3.0, 119.9), (3.05, 120.1))]), G, I, True)
    n, tk, L = 168, 90, []
    for k in range(tk + 1):
        t = k / tk
        pr_ = (.80 + .62 * math.sin(math.pi * min(1, t * 1.55 + .10)) if t < .58 else 0)
        dasar = 3.0 * (math.sin(math.pi * (.30 + .70 * t)) ** .85 * (1 - t) ** .32 + .02) if t < 1 else .01
        c = []
        for i in range(n):
            a = 2 * math.pi * i / n
            w = 7 * a - 5.2 * t ** 1.15 * math.pi                          # lipatan melilit ke atas
            lip = abs(math.sin(w / 2)) ** .62
            r_ = dasar * (.70 + .36 * lip + .06 * math.sin(3 * a + 7 * t))
            c.append((r_ * math.cos(a) + .55 * math.sin(2.6 * t) * t, r_ * math.sin(a) + .28 * math.sin(4.1 * t) * t, 119.95 + 12.05 * t + .55 * lip * math.sin(math.pi * t)))
        L.append(c)
    objek("Monas lidah api", *cincin(L), G, I, True)
    L = []                                                                 # helai api terpisah yang menempel di badan nyala
    for j in range(9):
        a0, tinggi_ = 2 * math.pi * j / 9 + .2, 5.0 + 3.2 * ((j * 5) % 9) / 9
        C = []
        for k in range(19):
            t = k / 18
            a = a0 + 1.55 * t
            r_ = 2.72 * (1 - .52 * t ** 1.4) + .22 * math.sin(math.pi * t)
            tb, lb = .30 * (1 - t) ** .7 + .012, .78 * math.sin(math.pi * (.22 + .78 * t)) ** .8 * (1 - t) ** .25 + .015
            o = V((r_ * math.cos(a), r_ * math.sin(a), 120.0 + tinggi_ * t))
            rd, tn = V((math.cos(a), math.sin(a), .12)), V((-math.sin(a), math.cos(a), 0))
            C.append([tuple(o + tn * lb * math.cos(q) + rd * tb * math.sin(q)) for q in (2 * math.pi * i / 10 for i in range(10))])
        L.append(cincin(C))
    objek("Monas helai api", *gabung(L), G, I, True)
    # pagar pelataran cawan dan halaman
    L = []
    for i in range(-10, 11):
        for a, b in ((i * 2.05, -21.6), (i * 2.05, 21.6), (-21.6, i * 2.05), (21.6, i * 2.05)):
            L.append(kotak((a, b, 17.1), (.09, .09, 1.0)))
    for d in (-21.6, 21.6):
        L += [kotak((0, d, 17.6), (43.2, .09, .09)), kotak((d, 0, 17.6), (.09, 43.2, .09))]
    objek("Monas pagar", *gabung(L), B, I)
    if halaman:
        o = [cincin([persegi(62, -.35), persegi(62, .0)])]
        objek("Monas halaman", *gabung(o), batu_lantai(), I)
    for i in range(4):                                                    # sorot senja di kaki tugu
        a = math.pi / 4 + i * math.pi / 2
        d = bpy.data.lights.new("Monas sorot", "SPOT")
        d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = 26000 * S * S, (1.0, .80, .56), math.radians(34), .7, .3 * S
        x = bpy.data.objects.new("Monas sorot", d)
        koleksi().objects.link(x)
        x.parent, x.location = I, (19 * math.cos(a), 19 * math.sin(a), 17.4)
        x.rotation_euler = (V((0, 0, 92)) - x.location).to_track_quat("-Z", "Y").to_euler()
    return I


def tinggi_atap(x, y, a, b, puncak, lereng=2.7):
    """Atap membran: puncak datar lebar lalu melengkung turun ke tepi, dengan lipatan antar-busur setiap 5,5 m."""
    u, w = min(1, abs(x) / a), min(1, abs(y) / b)
    d = 1 - (1 - u ** 5.0) * (1 - w ** 5.0)
    lipat = .16 * abs(math.sin(math.pi * x / 5.5)) ** .7 * (1 - d) ** .4
    return puncak - lereng * d ** 1.25 + lipat


def tennis(S=1.0, letak=(0, 0, 0), putar=0.0, puncak_di_nol=False, a=33.0, b=34.0, tembok=18.5, puncak=21.6, nama_=True, plaza=True):
    """puncak_di_nol: titik tertinggi atap berada di Z = 0 (dipakai scene Garuda, yang mendarat di sana)."""
    I = induk("Tennis Indoor Senayan", S, letak, putar)
    A = bpy.data.objects.new("Tennis Indoor", None)
    koleksi().objects.link(A)
    A.parent = I
    A.location.z = -puncak if puncak_di_nol else 0.0
    F, B, L_, K, D = membran(), beton(), logam(), kaca(), logam("Senayan | Rangka gelap", (.07, .073, .08), .45, .6)
    r = 13.5
    # atap: kisi rapat yang dipotong mengikuti sudut bulat
    n = 96
    v, f, idx = [], [], {}
    dalam = lambda x, y: (max(0, abs(x) - (a - r)) ** 2 + max(0, abs(y) - (b - r)) ** 2) <= r * r + 1e-6
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = -a + 2 * a * i / n, -b + 2 * b * j / n
            ex, ey = max(0, abs(x) - (a - r)), max(0, abs(y) - (b - r))
            q = math.hypot(ex, ey)
            if q > r:                                                      # titik di luar sudut ditarik ke lengkungnya
                x = math.copysign(a - r + ex * r / q, x)
                y = math.copysign(b - r + ey * r / q, y)
            ex, ey = max(0, abs(x) - (a - r)) / r, max(0, abs(y) - (b - r)) / r
            z = tinggi_atap(x, y, a, b, puncak)
            z = min(z, puncak - 2.7 * min(1, math.hypot(ex, ey)) ** 4) if ex and ey else z
            idx[i, j] = len(v)
            v.append((x, y, z))
    f = [(idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]) for j in range(n) for i in range(n)]
    v2, f2 = v, [q for q in f if len({(round(v[k][0], 4), round(v[k][1], 4)) for k in q}) > 2]
    o = objek("Senayan atap membran", v2, f2, F, A, True)
    m = o.modifiers.new("Tebal", "SOLIDIFY")
    m.thickness, m.offset = .12, -1
    # busur rangka terlihat sebagai garis timbul di atas membran
    L = []
    for i in range(-5, 6):
        x = i * 5.5
        C = []
        for j in range(65):
            y = (-b + .5) + (2 * b - 1.0) * j / 64
            if not dalam(x, y):
                y = math.copysign(b - r + math.sqrt(max(0, r * r - (abs(x) - (a - r)) ** 2)), y)
            z = tinggi_atap(x, y, a, b, puncak) + .03
            C.append([(x - .13, y, z - .10), (x + .13, y, z - .10), (x + .10, y, z + .13), (x - .10, y, z + .13)])
        L.append(cincin(C))
    objek("Senayan busur atap", *gabung(L), logam("Senayan | Busur putih", (.72, .73, .74), .45, .3), A)
    # talang keliling dan bibir atap
    zt = puncak - 2.7
    objek("Senayan talang", *gelang([bulat(a + .15, b + .15, r, zt - .75), bulat(a + .55, b + .55, r, zt - .55), bulat(a + .55, b + .55, r, zt + .28), bulat(a - .1, b - .1, r, zt + .28), bulat(a - .25, b - .25, r, zt - .05)]), L_, A, bevel=.03)
    # dinding dalam, lantai, dan kolom beton
    objek("Senayan dinding", *cincin([bulat(a - 1.1, b - 1.1, r - 1, 5.2), bulat(a - 1.1, b - 1.1, r - 1, zt - .4)]), beton("Senayan | Dinding", (.40, .40, .40)), A)
    objek("Senayan kaca lobi", *cincin([bulat(a - 3.2, b - 3.2, r - 2.5, .9), bulat(a - 3.2, b - 3.2, r - 2.5, 5.25)]), K, A)
    # titik berjarak sama                                                                # titik berjarak sama di sepanjang tepi bangunan
    tepi = bulat(a + .25, b + .25, r, 0, 16)
    pj = [math.dist(tepi[i], tepi[(i + 1) % len(tepi)]) for i in range(len(tepi))]
    total = sum(pj)

    def di_tepi(s, luar=0.0):
        s %= total
        for i, q in enumerate(pj):
            if s <= q and q > 1e-9:
                p, w = V(tepi[i]), V(tepi[(i + 1) % len(tepi)])
                t = (w - p).normalized()
                nr = V((t.y, -t.x, 0))
                return p + t * s + nr * luar, t, nr
            s -= q
        return V(tepi[0]), V((1, 0, 0)), V((0, -1, 0))
    # sirip tegak: 260 bilah yang sedikit condong ke luar di bawah, persis kulit bergaris di foto
    L, ns = [], 260
    for i in range(ns):
        p, t, nr = di_tepi(total * i / ns)
        C = []
        for k in range(7):
            q = k / 6
            z = 4.6 + (zt - .3 - 4.6) * q
            keluar = .55 * math.sin(math.pi * q) + .30 * (1 - q)
            c = p + nr * keluar
            C.append([tuple(c + t * x + nr * y + V((0, 0, z))) for x, y in ((-.045, -.30), (.045, -.30), (.045, .22), (-.045, .22))])
        L.append(cincin(C))
    objek("Senayan sirip", *gabung(L), L_, A)
    L = []                                                                 # gelang pengikat sirip
    for z in (4.6, 8.0, 11.5, 15.0, zt - .4):
        q = (z - 4.6) / (zt - .3 - 4.6)
        k = .55 * math.sin(math.pi * max(0, min(1, q))) + .30 * (1 - q)
        L.append(gelang([bulat(a + .02 + k, b + .02 + k, r, z - .09), bulat(a + .16 + k, b + .16 + k, r, z - .09), bulat(a + .16 + k, b + .16 + k, r, z + .09), bulat(a + .02 + k, b + .02 + k, r, z + .09)]))
    objek("Senayan gelang", *gabung(L), D, A)
    L = []
    for i in range(44):                                                    # kolom beton miring penyangga keliling
        p, t, nr = di_tepi(total * (i + .5) / 44, -1.0)
        C = [[tuple(p + nr * (o_ + y) + t * x + V((0, 0, z))) for x, y in ((-lb, -.45), (lb, -.45), (lb, .45), (-lb, .45))] for z, o_, lb in ((.0, -1.3, .42), (2.6, -.7, .36), (5.3, .55, .55))]
        L.append(cincin(C))
    objek("Senayan kolom", *gabung(L), B, A, bevel=.05)
    objek("Senayan balok keliling", *gelang([bulat(a + .1, b + .1, r, 4.7), bulat(a + .1, b + .1, r, 5.5), bulat(a - 2, b - 2, r - 1.5, 5.5), bulat(a - 2, b - 2, r - 1.5, 4.7)]), B, A)
    # muka masuk di sisi -Y: kanopi, tiang, kaca, tangga lebar
    G = [kotak((0, -b - 4.2, 5.75), (26, 8.6, .55))]
    G += [kotak((x, -b - 7.6, 2.75), (.55, .55, 5.5)) for x in (-12, -6, 6, 12)]
    objek("Senayan kanopi", *gabung(G), B, A, bevel=.05)
    objek("Senayan pintu kaca", *kotak((0, -b - .2, 2.9), (24, .12, 4.4)), K, A)
    objek("Senayan kusen", *gabung([kotak((x, -b - .3, 2.9), (.10, .16, 4.4)) for x in range(-12, 13, 2)] + [kotak((0, -b - .3, z), (24, .16, .10)) for z in (.8, 3.1, 5.05)]), D, A)
    objek("Senayan lampu kanopi", *gabung([kotak((x, -b - 4.2, 5.44), (.18, 7.4, .05)) for x in range(-11, 12, 2)]), menyala("Senayan | Lampu hangat", (1.0, .62, .30), 9.0), A)
    T = [cincin([bulat(a + 3.6 + .42 * i, b + 3.6 + .42 * i, r + 2, .75 - .15 * (i + 1)), bulat(a + 3.6 + .42 * i, b + 3.6 + .42 * i, r + 2, .75 - .15 * i)]) for i in range(5)]
    objek("Senayan undakan", *gabung(T), B, A, bevel=.02)
    if plaza:
        objek("Senayan plaza", *cincin([bulat(a + 24, b + 26, r + 12, -.35), bulat(a + 24, b + 26, r + 12, .0)]), batu_lantai(), A)
        L = []
        for i in range(30):
            q = 2 * math.pi * i / 30
            x, y = (a + 14) * math.cos(q), (b + 15) * math.sin(q)
            if abs(x) < 14 and y < 0:
                continue
            L += [kotak((x, y, .35), (3.2, 3.2, .7)), kotak((x, y, .74), (2.8, 2.8, .10))]
        objek("Senayan bak tanaman", *gabung(L), B, A, bevel=.04)
    if nama_:
        c = bpy.data.curves.new("Senayan papan nama", "FONT")
        c.body, c.size, c.extrude, c.bevel_depth, c.align_x, c.align_y = "TENNIS INDOOR SENAYAN", 2.0, .14, .015, "CENTER", "CENTER"
        c.space_character = 1.12
        c.materials.append(menyala("Senayan | Huruf", (1.0, .74, .42), 5.0))
        o = bpy.data.objects.new("Senayan papan nama", c)
        bpy.data.collections[NAMA].objects.link(o)
        o.parent, o.location, o.rotation_euler = A, (0, -b - 8.62, 6.9), (math.pi / 2, 0, 0)
    return I


def utama():
    k = bpy.data.collections.get(NAMA)
    if k:
        for o in list(k.objects):
            bpy.data.objects.remove(o)
    monas(1.0, (-110, 0, 0))
    tennis(1.0, (60, 0, 0))
    print("Landmark selesai")


if __name__ == "__main__":
    utama()
