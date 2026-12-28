"""SCBD_Buildings -> gedung pencakar langit fotorealistis. Blender 4.2 - 4.5, Cycles.

CARA PAKAI
  1. Taruh semua mesh gedung OSM dalam koleksi bernama  SCBD_Buildings  (skala meter; kalau tidak, ubah METER di bawah).
  2. Scripting > Open > berkas ini > Run Script (Alt+P).
  3. Aman dijalankan ulang: bahan dan grup lama diganti, bukan ditumpuk.
Viewport tetap ringan: detail atap disembunyikan di viewport (ikon monitor pada modifier) dan hanya muncul saat render.
"""
import math

import bpy

KOLEKSI = "SCBD_Buildings"
METER = 1.0            # berapa satuan Blender untuk 1 meter
LEBAR_JENDELA = 1.5    # meter
TINGGI_LANTAI = 3.8    # meter
MULLION = 0.07         # tebal bingkai aluminium, meter
NYALA = 0.16           # bagian jendela yang menyala, 0..1
TERANG = 2.4           # kuat cahaya ruangan
ATAP_DI_VIEWPORT = False
SUBDIVISI_ADAPTIF = False   # relief fasad sudah dari Bump; nyalakan hanya untuk gedung yang sangat dekat kamera


class Pohon:
    """Pembuat simpul ringkas untuk bahan maupun Geometry Nodes."""

    def __init__(self, tree):
        self.t, self.x = tree, 0

    def buat(self, jenis, masuk=None, **atur):
        n = self.t.nodes.new(jenis)
        n.location = (self.x % 2400, -260 * (self.x // 2400))
        self.x += 190
        for k, v in atur.items():
            setattr(n, k, v)
        for k, v in (masuk or {}).items():
            self.isi(n.inputs[k], v)
        return n

    def isi(self, soket, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, soket)
        else:
            soket.default_value = v

    def hitung(self, op, a, b=None, c=None, jepit=False):
        n = self.buat("ShaderNodeMath", operation=op, use_clamp=jepit)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.isi(n.inputs[i], v)
        return n.outputs[0]

    def halus(self, v, a, b, c=0.0, d=1.0):
        n = self.buat("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for k, x in (("Value", v), ("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            self.isi(n.inputs[k], x)
        return n.outputs[0]

    def campur(self, f, a, b, cara="MIX"):
        n = self.buat("ShaderNodeMix", data_type="RGBA", blend_type=cara)
        for i, v in ((0, f), (6, a), (7, b)):
            self.isi(n.inputs[i], (*v, 1.0) if isinstance(v, tuple) and len(v) == 3 else v)
        return n.outputs[2]

    def acak(self, *xyz):
        v = self.buat("ShaderNodeCombineXYZ")
        for i, a in enumerate(xyz):
            self.isi(v.inputs[i], a)
        n = self.buat("ShaderNodeTexWhiteNoise", {"Vector": v.outputs[0]}, noise_dimensions="3D")
        return n.outputs["Value"]


def bahan(nama):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, Pohon(m.node_tree)


def koordinat_fasad(p, S):
    """(mendatar, tinggi, muka) dalam meter untuk dinding menghadap ke mana pun: arah mendatar = tegak lurus normal dan sumbu Z."""
    g = p.buat("ShaderNodeNewGeometry")
    n = p.buat("ShaderNodeSeparateXYZ", {0: g.outputs["True Normal"]})
    q = p.buat("ShaderNodeSeparateXYZ", {0: g.outputs["Position"]})
    r = p.hitung("MAXIMUM", p.hitung("SQRT", p.hitung("ADD", p.hitung("MULTIPLY", n.outputs[0], n.outputs[0]), p.hitung("MULTIPLY", n.outputs[1], n.outputs[1]))), 1e-4)
    tx, ty = p.hitung("DIVIDE", p.hitung("MULTIPLY", n.outputs[1], -1.0), r), p.hitung("DIVIDE", n.outputs[0], r)
    u = p.hitung("ADD", p.hitung("MULTIPLY", q.outputs[0], tx), p.hitung("MULTIPLY", q.outputs[1], ty))
    muka = p.hitung("ADD", p.hitung("MULTIPLY", p.hitung("ROUND", p.hitung("MULTIPLY", tx, 9.0)), 7.0), p.hitung("ROUND", p.hitung("MULTIPLY", ty, 9.0)))
    return p.hitung("DIVIDE", u, S), p.hitung("DIVIDE", q.outputs[2], S), muka, n.outputs[2], g.outputs["Position"]


def kaca_dan_beton(nama="SCBD | Kaca dan beton", S=METER, W=LEBAR_JENDELA, H=TINGGI_LANTAI, tebal=MULLION, nyala=NYALA, terang=TERANG, ao=True):
    """Satu bahan untuk semua gedung; rona, lebar kaca, dan lampunya berbeda tiap objek lewat Object Info > Random."""
    m, p = bahan(nama)
    u, z, muka, nz, pos = koordinat_fasad(p, S)
    acak = p.buat("ShaderNodeObjectInfo").outputs["Random"]
    # pola jendela: Brick Texture tanpa geseran. Mortar = mullion aluminium, Color = kaca
    v = p.buat("ShaderNodeCombineXYZ", {0: u, 1: z})
    bata = p.buat("ShaderNodeTexBrick", {"Vector": v.outputs[0], "Scale": 1.0, "Mortar Size": tebal, "Mortar Smooth": .12, "Bias": 0.0, "Brick Width": W, "Row Height": H,
                                         "Color1": (.88, .88, .88, 1), "Color2": (1, 1, 1, 1), "Mortar": (0, 0, 0, 1)}, offset=0.0, squash=1.0)
    kisi = bata.outputs["Fac"]                                              # 1 di mullion
    fz = p.hitung("FRACT", p.hitung("DIVIDE", z, H))
    spandrel = p.halus(fz, .21, .235, 1.0, 0.0)                             # panel penutup pelat lantai
    beton_kolom = p.hitung("MULTIPLY", p.hitung("LESS_THAN", p.hitung("PINGPONG", p.hitung("DIVIDE", u, W), 3.0), .24), p.hitung("GREATER_THAN", acak, .62))      # sebagian gedung berkolom beton
    ix, iz = p.hitung("FLOOR", p.hitung("DIVIDE", u, W)), p.hitung("FLOOR", p.hitung("DIVIDE", z, H))
    sel = p.hitung("ADD", p.hitung("MULTIPLY", acak, 311.7), muka)
    r1, r2 = p.acak(ix, iz, sel), p.acak(iz, ix, p.hitung("ADD", sel, 5.3))
    jauh = p.halus(p.hitung("DIVIDE", p.buat("ShaderNodeCameraData").outputs["View Distance"], S), 250.0, 1500.0)      # kisi kecil diratakan di kejauhan supaya tidak berkedip
    # --- warna
    dekat = p.hitung("SUBTRACT", 1.0, p.hitung("MULTIPLY", jauh, .75))
    rona = p.campur(p.halus(acak, .15, .85), (.020, .034, .045), (.030, .050, .040))
    rona = p.campur(p.hitung("MULTIPLY", r2, .35), rona, (.060, .080, .098))
    alu = p.campur(p.halus(acak, .3, .7), (.045, .048, .054), (.16, .165, .17))
    noda = p.buat("ShaderNodeTexNoise", {"Vector": pos, "Scale": .055 / S, "Detail": 8.0, "Roughness": .62}).outputs[0]
    bj = p.buat("ShaderNodeVectorMath", {0: pos, 1: (1.0, 1.0, .06)}, operation="MULTIPLY")
    alir = p.buat("ShaderNodeTexNoise", {"Vector": bj.outputs[0], "Scale": .9 / S, "Detail": 6.0}).outputs[0]      # bekas aliran air ke bawah
    beton = p.campur(p.halus(p.hitung("ADD", p.hitung("MULTIPLY", noda, .55), p.hitung("MULTIPLY", alir, .45)), .36, .66), (.13, .125, .115), (.36, .345, .32))
    warna = p.campur(spandrel, rona, p.campur(p.halus(acak, .55, .75), (.055, .062, .070), beton))
    warna = p.campur(p.hitung("MULTIPLY", kisi, dekat), warna, alu)
    padat = p.hitung("MAXIMUM", beton_kolom, p.halus(p.hitung("ABSOLUTE", nz), .45, .7))                              # kolom, atap, dan bidang datar = beton
    warna = p.campur(padat, warna, beton)
    if ao:                                                                  # debu dan jelaga di sudut dan lekukan
        g = p.buat("ShaderNodeAmbientOcclusion", {"Distance": 2.2 * S}, samples=4, only_local=False)
        debu = p.hitung("MULTIPLY", p.halus(g.outputs["AO"], .35, .95, 1.0, 0.0), p.hitung("MULTIPLY_ADD", noda, .9, .35))
        warna = p.campur(p.hitung("MULTIPLY", debu, .72, jepit=True), warna, p.campur(.55, warna, (.045, .036, .027), "MULTIPLY"))
        warna = p.campur(p.hitung("MULTIPLY", p.halus(z, 0.0, 14.0, .45, 0.0), alir), warna, (.075, .066, .055))      # percikan kotor dekat tanah
    kaca = p.hitung("MULTIPLY", p.hitung("SUBTRACT", 1.0, p.hitung("MULTIPLY", kisi, dekat)), p.hitung("MULTIPLY", p.hitung("SUBTRACT", 1.0, padat), p.hitung("SUBTRACT", 1.0, p.hitung("MULTIPLY", spandrel, .55))))
    # --- kaca bergelombang: tiap panel sedikit miring sendiri-sendiri, ditambah riak halus
    riak = p.buat("ShaderNodeTexNoise", {"Vector": pos, "Scale": .42 / S, "Detail": 2.0, "Roughness": .4}).outputs[0]
    serat = p.buat("ShaderNodeTexNoise", {"Vector": pos, "Scale": 9.0 / S, "Detail": 5.0}).outputs[0]
    fu = p.hitung("SUBTRACT", p.hitung("FRACT", p.hitung("DIVIDE", u, W)), .5)
    miring = p.hitung("ADD", p.hitung("MULTIPLY", fu, p.hitung("SUBTRACT", r1, .5)), p.hitung("MULTIPLY", p.hitung("SUBTRACT", fz, .5), p.hitung("SUBTRACT", r2, .5)))
    tinggi = p.hitung("ADD", p.hitung("MULTIPLY", p.hitung("ADD", p.hitung("MULTIPLY", riak, .020), p.hitung("MULTIPLY", miring, .012)), kaca), p.hitung("MULTIPLY", p.hitung("MULTIPLY", serat, padat), .010))
    b1 = p.buat("ShaderNodeBump", {"Strength": .55, "Distance": S, "Height": tinggi})
    b2 = p.buat("ShaderNodeBump", {"Strength": p.hitung("MULTIPLY", dekat, .8), "Distance": .09 * S, "Height": p.hitung("ADD", kisi, p.hitung("MULTIPLY", padat, 1.6)), "Normal": b1.outputs[0]})
    # --- ruangan menyala
    lantai = p.acak(iz, sel, 2.0)
    kelompok = p.acak(p.hitung("FLOOR", p.hitung("DIVIDE", ix, 4.0)), iz, p.hitung("ADD", sel, 9.1))
    hidup = p.hitung("MAXIMUM", p.hitung("LESS_THAN", r1, nyala), p.hitung("MAXIMUM", p.hitung("LESS_THAN", kelompok, nyala * .8), p.hitung("LESS_THAN", lantai, nyala * .22)))
    dalam = p.hitung("MULTIPLY", p.halus(fz, .24, .98, .30, 1.0), p.hitung("MULTIPLY_ADD", p.buat("ShaderNodeTexNoise", {"Vector": pos, "Scale": 1.3 / S, "Detail": 3.0}).outputs[0], 1.1, .25))      # plafon lebih terang, perabot samar
    e = p.hitung("MULTIPLY", p.hitung("MULTIPLY", hidup, p.hitung("MULTIPLY", dalam, p.hitung("MULTIPLY_ADD", r2, .9, .35))), kaca)
    hangat = p.buat("ShaderNodeBlackbody", {0: p.hitung("MULTIPLY_ADD", p.acak(iz, ix, 7.0), 2100.0, 2700.0)}).outputs[0]
    bsdf = p.buat("ShaderNodeBsdfPrincipled", {
        "Base Color": warna, "IOR": 1.52, "Normal": b2.outputs[0],
        "Metallic": p.hitung("MAXIMUM", p.hitung("MULTIPLY", kaca, .10), p.hitung("MULTIPLY", p.hitung("MULTIPLY", kisi, dekat), .85)),
        "Roughness": p.campur(kaca, p.campur(padat, (.38, .38, .38), (.82, .82, .82)), p.campur(r2, (.05, .05, .05), (.15, .15, .15))),
        "Coat Weight": p.hitung("MULTIPLY", kaca, .9), "Coat Roughness": .05, "Coat IOR": 2.1,           # lapisan pantul low-e pada kaca menara
        "Emission Color": hangat, "Emission Strength": p.hitung("MULTIPLY", e, terang)})
    o = p.buat("ShaderNodeOutputMaterial", {0: bsdf.outputs[0]})
    o.target = "CYCLES"
    m.diffuse_color, m.roughness, m.metallic = (.10, .16, .21, 1), .15, .3
    return m


def bahan_polos(nama, warna, kasar, logam=0.0, S=METER, nyala=0.0):
    m, p = bahan(nama)
    pos = p.buat("ShaderNodeNewGeometry").outputs["Position"]
    n = p.buat("ShaderNodeTexNoise", {"Vector": pos, "Scale": 1.7 / S, "Detail": 7.0, "Roughness": .65}).outputs[0]
    c = p.campur(p.halus(n, .35, .7), tuple(x * .55 for x in warna), warna)
    b = p.buat("ShaderNodeBsdfPrincipled", {"Base Color": c, "Metallic": logam, "Roughness": p.hitung("MULTIPLY_ADD", n, .25, max(0.0, kasar - .12)),
                                            "Emission Color": (*warna, 1), "Emission Strength": nyala})
    p.buat("ShaderNodeOutputMaterial", {0: b.outputs[0]})
    m.diffuse_color = (*warna, 1)
    return m


# ---------------------------------------------------------------- aset atap

class Jaring:
    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def kotak(self, c, s, m=0):
        k = len(self.v)
        self.v += [(c[0] + a * s[0] / 2, c[1] + b * s[1] / 2, c[2] + z * s[2]) for z in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.f += [tuple(k + i for i in q) for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
        self.m += [m] * 6

    def silinder(self, c, r0, r1, t, n=16, m=0):
        k = len(self.v)
        self.v += [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), c[2] + z) for r, z in ((r0, 0), (r1, t)) for i in range(n)]
        self.f += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)] + [tuple(range(k + n, k + 2 * n)), tuple(range(k + n - 1, k - 1, -1))]
        self.m += [m] * (n + 2)

    def pipa(self, a, b, r, m=0, n=6):
        """Batang dari a ke b."""
        from mathutils import Vector
        a, b = Vector(a), Vector(b)
        q = (b - a).to_track_quat("Z", "Y")
        k = len(self.v)
        self.v += [tuple(p + q @ Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0))) for p in (a, b) for i in range(n)]
        self.f += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)] + [tuple(range(k + n, k + 2 * n)), tuple(range(k + n - 1, k - 1, -1))]
        self.m += [m] * (n + 2)

    def objek(self, nama, bahan_, kol, S):
        me = bpy.data.meshes.new(nama)
        me.from_pydata([(x * S, y * S, z * S) for x, y, z in self.v], [], self.f)
        for b in bahan_:
            me.materials.append(b)
        me.polygons.foreach_set("material_index", self.m)
        o = bpy.data.objects.new(nama, me)
        kol.objects.link(o)
        return o


def koleksi_kosong(nama):
    """Koleksi aset yang tidak ikut ke scene, jadi tidak tampil dan tidak dirender sendiri."""
    c = bpy.data.collections.get(nama)
    if c:
        for o in list(c.objects):
            bpy.data.objects.remove(o)
    else:
        c = bpy.data.collections.new(nama)
    return c


def aset_atap(S=METER):
    abu, logam, gelap = bahan_polos("Atap | Panel abu", (.42, .43, .44), .55, .2, S), bahan_polos("Atap | Baja", (.33, .34, .36), .4, .8, S), bahan_polos("Atap | Gelap", (.035, .037, .04), .6, 0.0, S)
    cat, hijau, merah = bahan_polos("Atap | Cat putih", (.75, .75, .72), .6, 0.0, S), bahan_polos("Atap | Helipad", (.055, .115, .085), .8, 0.0, S), bahan_polos("Atap | Lampu merah", (1.0, .03, .015), .5, 0.0, S, 9.0)
    semen = bahan_polos("Atap | Beton", (.34, .33, .31), .85, 0.0, S)
    B = [abu, logam, gelap, cat, hijau, merah, semen]
    kecil, tengah = koleksi_kosong("KIC | Atap kecil"), koleksi_kosong("KIC | Atap tengah")
    j = Jaring()                                                             # unit AC dengan dua kipas dan kisi
    j.kotak((0, 0, .25), (3.0, 1.7, 1.5))
    for x in (-1.3, 1.3):
        for y in (-.7, .7):
            j.kotak((x, y, 0), (.14, .14, .25), 1)
    for x in (-.72, .72):
        j.silinder((x, 0, 1.75), .60, .60, .16, 20, 1)
        j.silinder((x, 0, 1.86), .52, .52, .055, 20, 2)
    for i in range(7):
        j.kotak((0, -.86, .42 + .18 * i), (2.7, .04, .07), 1)
    j.objek("ac_unit", B, kecil, S)
    j = Jaring()                                                             # menara pendingin
    j.kotak((0, 0, .3), (3.4, 3.4, 2.7), 0)
    j.silinder((0, 0, 3.0), 1.35, 1.5, .75, 28, 0)
    j.silinder((0, 0, 3.55), 1.28, 1.36, .06, 28, 2)
    for i in range(9):
        j.kotak((0, 0, .55 + .22 * i), (3.46, 3.46, .06), 1)
    for x in (-1.5, 1.5):
        j.kotak((x, 0, 0), (.2, 3.2, .3), 1)
    j.objek("menara_pendingin", B, kecil, S)
    j = Jaring()                                                             # saluran udara
    j.kotak((0, 0, .5), (6.5, .9, .75), 1)
    j.kotak((2.8, 1.6, .5), (.9, 3.2, .75), 1)
    for x in (-2.8, -.8, 1.2):
        j.kotak((x, 0, 0), (.1, 1.0, .5), 2)
        j.kotak((x + .5, 0, .47), (.08, .98, .82), 0)
    j.objek("saluran_udara", B, kecil, S)
    j = Jaring()                                                             # tangki air dan pipa
    j.silinder((0, 0, .4), 1.1, 1.1, 2.3, 26, 3)
    j.silinder((0, 0, 2.7), 1.1, .25, .4, 26, 3)
    for a in range(4):
        j.kotak((.8 * math.cos(a * math.pi / 2 + .78), .8 * math.sin(a * math.pi / 2 + .78), 0), (.16, .16, .4), 1)
    j.pipa((1.2, 0, .3), (1.2, 0, 2.6), .06, 1)
    j.pipa((1.2, 0, .3), (4.0, 0, .3), .06, 1)
    j.objek("tangki_air", B, kecil, S)
    j = Jaring()                                                             # ruang tangga atap
    j.kotak((0, 0, 0), (3.4, 5.2, 2.9), 6)
    j.kotak((0, 0, 2.9), (3.8, 5.6, .18), 6)
    j.kotak((0, -2.62, 0), (1.05, .06, 2.15), 2)
    j.kotak((1.72, 1.0, 1.7), (.06, 1.6, .6), 2)
    for i in range(8):
        j.pipa((-1.78, 2.1, .3 + .38 * i), (-1.78, 2.55, .3 + .38 * i), .02, 1)
    j.objek("ruang_tangga", B, kecil, S)
    j = Jaring()                                                             # helipad
    j.silinder((0, 0, 1.5), 9.0, 9.0, .35, 56, 4)
    j.silinder((0, 0, 1.852), 7.6, 7.6, .004, 56, 3)
    j.silinder((0, 0, 1.857), 7.1, 7.1, .004, 56, 4)
    for x in (-1.5, 1.5):
        j.kotak((x, 0, 1.861), (.65, 5.0, .006), 3)
    j.kotak((0, 0, 1.861), (3.0, .65, .006), 3)
    for i in range(16):
        a = 2 * math.pi * i / 16
        j.pipa((8.4 * math.cos(a), 8.4 * math.sin(a), 0), (8.4 * math.cos(a), 8.4 * math.sin(a), 1.5), .11, 1)
        j.pipa((9.0 * math.cos(a), 9.0 * math.sin(a), 1.7), (10.3 * math.cos(a), 10.3 * math.sin(a), 1.9), .04, 1)
    j.kotak((9.9, 0, 0), (2.0, 1.4, 1.6), 1)
    j.objek("helipad", B, tengah, S)
    for nama, tg, r0 in (("menara_antena", 22.0, .8), ("menara_antena_tinggi", 34.0, 1.1)):
        j = Jaring()                                                         # menara antena rangka baja
        s = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
        L = lambda k: r0 * (1 - .82 * k)
        n = int(tg / 2)
        j.kotak((0, 0, 0), (r0 * 3.4, r0 * 3.4, .4), 6)
        for i in range(n):
            a, b = i / n, (i + 1) / n
            for q in range(4):
                (x, y), (x2, y2) = s[q], s[(q + 1) % 4]
                j.pipa((x * L(a), y * L(a), .4 + tg * a), (x * L(b), y * L(b), .4 + tg * b), .055, 1 if i % 4 < 2 else 5 if i > n else 1)
                j.pipa((x * L(a), y * L(a), .4 + tg * a), (x2 * L(b), y2 * L(b), .4 + tg * b), .03, 1)
                j.pipa((x * L(b), y * L(b), .4 + tg * b), (x2 * L(b), y2 * L(b), .4 + tg * b), .03, 1)
        j.pipa((0, 0, tg), (0, 0, tg * 1.28), .05, 3)
        j.silinder((0, 0, tg * 1.28), .16, .16, .3, 10, 5)
        for a, h in ((.4, .55), (2.4, .62), (4.3, .70)):
            c = (L(h) + .35)
            j.silinder((c * math.cos(a), c * math.sin(a), tg * h), .55, .60, .22, 20, 3)
        j.objek(nama, B, tengah, S)
    return kecil, tengah


# ---------------------------------------------------------------- Geometry Nodes

def grup_atap(kecil, tengah, dinding, S=METER, nama="KIC | Detail atap"):
    """Atap (Normal Z > 0.9 di bagian paling atas) -> bibir parapet, unit kecil tersebar, dan satu benda besar di tengah."""
    g = bpy.data.node_groups.get(nama)
    if g:
        bpy.data.node_groups.remove(g)
    g = bpy.data.node_groups.new(nama, "GeometryNodeTree")
    A = g.interface
    A.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    A.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    for n, jenis, v, lo, hi in (("Seed", "NodeSocketInt", 0, 0, 100000), ("Jarak unit", "NodeSocketFloat", 6.5 * S, .1 * S, 500.0), ("Tinggi parapet", "NodeSocketFloat", 1.3 * S, 0.0, 50.0),
                                ("Peluang benda besar", "NodeSocketFloat", .8, 0.0, 1.0), ("Skala", "NodeSocketFloat", 1.0, .01, 100.0)):
        q = A.new_socket(name=n, in_out="INPUT", socket_type=jenis)
        q.default_value, q.min_value, q.max_value = v, lo, hi
    p = Pohon(g)
    I = p.buat("NodeGroupInput")
    G, biji = I.outputs["Geometry"], I.outputs["Seed"]
    nz = p.buat("ShaderNodeSeparateXYZ", {0: p.buat("GeometryNodeInputNormal").outputs[0]}).outputs[2]
    z = p.buat("ShaderNodeSeparateXYZ", {0: p.buat("GeometryNodeInputPosition").outputs[0]}).outputs[2]
    kotak = p.buat("GeometryNodeBoundBox", {0: G})
    puncak = p.buat("ShaderNodeSeparateXYZ", {0: kotak.outputs["Max"]}).outputs[2]
    datar = p.buat("FunctionNodeCompare", {0: nz, 1: .9}, data_type="FLOAT", operation="GREATER_THAN").outputs[0]
    atas = p.buat("FunctionNodeCompare", {0: z, 1: p.hitung("SUBTRACT", puncak, .6 * S)}, data_type="FLOAT", operation="GREATER_THAN").outputs[0]
    pilih = p.buat("FunctionNodeBooleanMath", {0: datar, 1: atas}, operation="AND").outputs[0]
    atap = p.buat("GeometryNodeSeparateGeometry", {0: G, 1: pilih}, domain="FACE").outputs["Selection"]
    # parapet: tepi atap diangkat menjadi dinding rendah tebal
    batas = p.buat("GeometryNodeInputMeshEdgeNeighbors").outputs[0]
    tepi = p.buat("FunctionNodeCompare", data_type="INT", operation="EQUAL")
    ab = [q for q in tepi.inputs if q.type == "INT"]
    p.isi(ab[0], batas)
    p.isi(ab[1], 1)
    tepi = tepi.outputs[0]
    kurva = p.buat("GeometryNodeMeshToCurve", {0: atap, 1: tepi})
    profil = p.buat("GeometryNodeCurvePrimitiveQuadrilateral", {"Width": .35 * S, "Height": I.outputs["Tinggi parapet"]})
    parapet = p.buat("GeometryNodeCurveToMesh", {0: kurva.outputs[0], 1: profil.outputs[0], "Fill Caps": True})
    parapet = p.buat("GeometryNodeSetMaterial", {0: parapet.outputs[0], "Material": dinding})
    # unit kecil: jarak minimum, menjauh dari tepi, putaran kelipatan 90 derajat
    titik = p.buat("GeometryNodeDistributePointsOnFaces", {"Mesh": atap, "Distance Min": I.outputs["Jarak unit"], "Density Max": .05 / S ** 2, "Density Factor": 1.0, "Seed": biji}, distribute_method="POISSON")
    garis = p.buat("GeometryNodeSeparateGeometry", {0: atap, 1: tepi}, domain="EDGE").outputs["Selection"]      # Proximity membaca mesh, bukan kurva
    dekat = p.buat("GeometryNodeProximity", {0: garis}, target_element="EDGES")
    aman = p.buat("FunctionNodeCompare", {0: dekat.outputs["Distance"], 1: 3.6 * S}, data_type="FLOAT", operation="LESS_THAN").outputs[0]
    titik = p.buat("GeometryNodeDeleteGeometry", {0: titik.outputs["Points"], 1: aman}, domain="POINT").outputs[0]
    pusat = p.buat("GeometryNodeAttributeStatistic", {0: atap}, data_type="FLOAT_VECTOR", domain="FACE")
    C = next(s for s in pusat.outputs if s.name == "Mean" and s.type == "VECTOR")
    P = next(s for s in pusat.inputs if s.name == "Attribute" and s.type == "VECTOR")
    p.isi(P, p.buat("GeometryNodeInputPosition").outputs[0])
    dari = p.buat("ShaderNodeVectorMath", {0: p.buat("GeometryNodeInputPosition").outputs[0], 1: C}, operation="DISTANCE").outputs["Value"]
    tengah_ = p.buat("FunctionNodeCompare", {0: dari, 1: 11.0 * S}, data_type="FLOAT", operation="LESS_THAN").outputs[0]
    titik = p.buat("GeometryNodeDeleteGeometry", {0: titik, 1: tengah_}, domain="POINT").outputs[0]
    acak = p.buat("FunctionNodeRandomValue", {"Seed": biji}, data_type="INT")
    for s, v in (("Min", 0), ("Max", 3)):
        next(q for q in acak.inputs if q.name == s and q.type == "INT").default_value = v
    putar = p.hitung("MULTIPLY", next(s for s in acak.outputs if s.type == "INT"), math.pi / 2)
    arah = p.buat("ShaderNodeCombineXYZ", {2: putar}).outputs[0]
    ukur = p.buat("FunctionNodeRandomValue", {"Seed": biji}, data_type="FLOAT")
    for s, v in (("Min", .8), ("Max", 1.35)):
        next(q for q in ukur.inputs if q.name == s and q.type == "VALUE").default_value = v
    besar = p.hitung("MULTIPLY", next(s for s in ukur.outputs if s.type == "VALUE"), I.outputs["Skala"])
    k1 = p.buat("GeometryNodeCollectionInfo", {"Collection": kecil, "Separate Children": True, "Reset Children": True})
    unit = p.buat("GeometryNodeInstanceOnPoints", {"Points": titik, "Instance": k1.outputs[0], "Pick Instance": True, "Rotation": arah, "Scale": p.buat("ShaderNodeCombineXYZ", {0: besar, 1: besar, 2: besar}).outputs[0]})
    # satu benda besar di pusat atap: helipad atau menara antena
    satu = p.buat("GeometryNodeMeshLine", {"Count": 1})
    satu = p.buat("GeometryNodeSetPosition", {0: satu.outputs[0], "Position": C}).outputs[0]
    muncul = p.buat("FunctionNodeRandomValue", {"Probability": I.outputs["Peluang benda besar"], "ID": 1, "Seed": biji}, data_type="BOOLEAN")
    k2 = p.buat("GeometryNodeCollectionInfo", {"Collection": tengah, "Separate Children": True, "Reset Children": True})
    pilihan = p.buat("FunctionNodeRandomValue", {"Seed": p.hitung("ADD", biji, 11.0)}, data_type="INT")
    for s, v in (("Min", 0), ("Max", 2)):
        next(q for q in pilihan.inputs if q.name == s and q.type == "INT").default_value = v
    sk = I.outputs["Skala"]
    inti = p.buat("GeometryNodeInstanceOnPoints", {"Points": satu, "Selection": next(s for s in muncul.outputs if s.type == "BOOLEAN"), "Instance": k2.outputs[0], "Pick Instance": True,
                                                  "Instance Index": next(s for s in pilihan.outputs if s.type == "INT"), "Scale": p.buat("ShaderNodeCombineXYZ", {0: sk, 1: sk, 2: sk}).outputs[0]})
    J = p.buat("GeometryNodeJoinGeometry")
    for s in (inti.outputs[0], unit.outputs[0], parapet.outputs[0], G):
        g.links.new(s, J.inputs[0])
    p.buat("NodeGroupOutput", {0: J.outputs[0]})
    return g


def pasang(objek, S=METER, seed=0, viewport=ATAP_DI_VIEWPORT, bahan_=None, grup=None, skala=1.0):
    """Beri bahan dan modifier pada daftar mesh gedung. Mesh yang dipakai bersama hanya disentuh sekali."""
    m = bahan_ or kaca_dan_beton(S=S)
    if grup is None:
        k, t = aset_atap(S)
        grup = grup_atap(k, t, bpy.data.materials["Atap | Beton"], S)
    ident = {i.name: i.identifier for i in grup.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT"}
    sudah = set()
    for i, o in enumerate(objek):
        if o.data.name not in sudah:
            sudah.add(o.data.name)
            o.data.materials.clear()
            o.data.materials.append(m)
        for x in [x for x in o.modifiers if x.name.startswith("KIC")]:
            o.modifiers.remove(x)
        if SUBDIVISI_ADAPTIF:
            d = o.modifiers.new("KIC | Subdivisi", "SUBSURF")
            d.subdivision_type, d.levels, d.render_levels = "SIMPLE", 0, 1
            o.cycles.use_adaptive_subdivision = True
        x = o.modifiers.new("KIC | Detail atap", "NODES")
        x.node_group = grup
        for n, v_ in (("Seed", seed + i), ("Skala", skala)):
            try:
                x[ident[n]] = v_                       # Blender 4.x
            except TypeError:
                getattr(x.properties.inputs, ident[n]).value = v_      # Blender 5.x
        x.show_viewport = viewport
    return m, grup


def cycles_ringan(s):
    s.render.engine = "CYCLES"
    s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold = True, .02
    s.cycles.use_denoising = True
    s.cycles.max_bounces, s.cycles.glossy_bounces, s.cycles.diffuse_bounces = 6, 4, 2
    s.render.use_persistent_data = True
    if SUBDIVISI_ADAPTIF:
        s.cycles.feature_set, s.cycles.dicing_rate, s.cycles.offscreen_dicing_scale = "EXPERIMENTAL", 2.0, 8.0


def utama():
    c = bpy.data.collections.get(KOLEKSI)
    if not c:
        raise RuntimeError(f"Koleksi '{KOLEKSI}' tidak ada. Buat koleksi itu dan masukkan mesh gedungnya.")
    L = [o for o in c.all_objects if o.type == "MESH" and len(o.data.polygons)]
    pasang(L)
    cycles_ringan(bpy.context.scene)
    print("SCBD selesai:", len(L), "gedung")


if __name__ == "__main__":
    utama()
