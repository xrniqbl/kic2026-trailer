"""Blok kota Jakarta bergaya SCBD - Sudirman. Blender 4.2 - 4.5, Cycles. Satu berkas, tanpa aset luar.

CARA PAKAI: Scripting > Open > berkas ini > Run Script. Scene dibangun di koleksi "KIC | Blok Jakarta", skala meter.
Aman dijalankan ulang (isi koleksi lama diganti) dan tidak memulai render. Ubah BENIH untuk susunan kota yang lain.

Empat siluet: bertingkat, lengkung, kembar (dengan skybridge), podium. Kedalaman jendela dibuat dengan inset dan extrude bmesh.
Dari skrip lain:  gedung("lengkung", random.Random(1), S=.3)  mengembalikan (induk, jari-jari, tinggi) dalam satuan scene.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector as V

BENIH = 2027
BLOK = 4                   # jumlah blok sepanjang jalan utama
BARIS = 2                  # deret blok di tiap sisi jalan
LANTAI = (15, 50)          # jumlah lantai terendah dan tertinggi
NYALA = .30                # bagian ruangan yang lampunya menyala
KABUT = .0011              # kerapatan kabut
ELEVASI, ARAH = 12.0, 205.0      # matahari, derajat
KOLEKSI = "KIC | Blok Jakarta"
JENIS = ("bertingkat", "lengkung", "kembar", "podium")
TINGGI = 4.0               # tinggi satu lantai, meter


# ================================================================ simpul bahan

class P:
    def __init__(self, nama):
        self.m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.t.animation_data_clear()

    def n(self, jenis, masuk=None, **atur):
        x = self.t.nodes.new(jenis)
        k = len(self.t.nodes)
        x.location = (200 * (k % 14), -280 * (k // 14))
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

    def vek(self, op, a, b, hasil=0):
        return self.n("ShaderNodeVectorMath", {0: a, 1: b}, operation=op).outputs[hasil]

    def halus(self, v, a, b, c=0.0, d=1.0):
        x = self.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for k, q in (("Value", v), ("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            self.isi(x.inputs[k], q)
        return x.outputs[0]

    def pilih(self, f, a, b):
        """a bila f = 0, b bila f = 1."""
        return self.h("ADD", self.h("MULTIPLY", a, self.h("SUBTRACT", 1.0, f)), self.h("MULTIPLY", b, f))

    def campur(self, f, a, b, cara="MIX"):
        x = self.n("ShaderNodeMix", data_type="RGBA", blend_type=cara)
        for i, v in ((0, f), (6, a), (7, b)):
            self.isi(x.inputs[i], v)
        return x.outputs[2]

    def derau(self, pos, skala, detail=6.0, kasar=.6):
        return self.n("ShaderNodeTexNoise", {"Vector": pos, "Scale": skala, "Detail": detail, "Roughness": kasar}).outputs[0]

    def pisah(self, v):
        return self.n("ShaderNodeSeparateXYZ", {0: v}).outputs

    def kotoran(self, pos, S, jarak=2.0):
        """Jelaga di sudut (Ambient Occlusion) dan bekas aliran air hujan."""
        alir = self.derau(self.vek("MULTIPLY", pos, (1.3, 1.3, .05)), 1.0)
        ao = self.n("ShaderNodeAmbientOcclusion", {"Distance": jarak * S}, samples=4).outputs["AO"]
        return self.h("MAXIMUM", self.h("MULTIPLY", self.halus(alir, .50, .74), .50), self.halus(ao, .30, .92, .78, 0.0))

    def selesai(self, **masuk):
        b = self.n("ShaderNodeBsdfPrincipled", {k.replace("_", " "): v for k, v in masuk.items()})
        self.n("ShaderNodeOutputMaterial", {0: b.outputs[0]})
        return self.m


def bahan_kaca(S):
    """Kaca menara: pantulan tajam bergelombang di depan, ruangan palsu berkedalaman di belakangnya."""
    p = P("Blok | Kaca")
    uv = p.pisah(p.n("ShaderNodeUVMap", uv_map="sel_uv").outputs[0])
    u, v = uv[0], uv[1]
    sel = p.pisah(p.n("ShaderNodeAttribute", attribute_name="sel").outputs["Vector"])      # acak, nyala, suhu tiap jendela
    acak, nyala, suhu = sel[0], sel[1], sel[2]
    rumah = p.n("ShaderNodeAttribute", attribute_name="gedung").outputs["Fac"]
    g = p.n("ShaderNodeNewGeometry").outputs
    # arah pandang masuk ke ruangan 3 x 4 x 5 meter di balik kaca
    t = p.n("ShaderNodeVectorMath", {0: p.vek("CROSS_PRODUCT", (0, 0, 1), g["True Normal"])}, operation="NORMALIZE").outputs[0]
    masuk = p.n("ShaderNodeVectorMath", {0: g["Incoming"], "Scale": -1.0}, operation="SCALE").outputs[0]
    du, dv = p.vek("DOT_PRODUCT", masuk, t, "Value"), p.pisah(masuk)[2]
    dn = p.h("MAXIMUM", p.h("ABSOLUTE", p.vek("DOT_PRODUCT", masuk, g["True Normal"], "Value")), .03)
    sisa = lambda x, d, w: p.h("DIVIDE", p.h("MULTIPLY", p.pilih(p.h("GREATER_THAN", d, 0.0), x, p.h("SUBTRACT", 1.0, x)), w), p.h("MAXIMUM", p.h("ABSOLUTE", d), .001))
    tx, ty, tz = sisa(u, du, 3.0), sisa(v, dv, 4.0), p.h("DIVIDE", 5.0, dn)
    jarak = p.h("MINIMUM", tx, p.h("MINIMUM", ty, tz))
    belakang = p.h("LESS_THAN", tz, p.h("MINIMUM", tx, ty))
    datar = p.h("MULTIPLY", p.h("LESS_THAN", ty, tx), p.h("SUBTRACT", 1.0, belakang))
    plafon = p.h("MULTIPLY", datar, p.h("GREATER_THAN", dv, 0.0))
    dalam = p.h("MULTIPLY", jarak, dn)
    pu, pv = p.h("ADD", p.h("MULTIPLY", u, 3.0), p.h("MULTIPLY", du, jarak)), p.h("ADD", p.h("MULTIPLY", v, 4.0), p.h("MULTIPLY", dv, jarak))
    lampu = p.h("MULTIPLY", p.h("LESS_THAN", p.h("ABSOLUTE", p.h("SUBTRACT", p.h("FRACT", p.h("DIVIDE", dalam, 1.7)), .5)), .10), p.h("LESS_THAN", p.h("ABSOLUTE", p.h("SUBTRACT", pu, 1.5)), 1.0))
    perabot = p.derau(p.n("ShaderNodeCombineXYZ", {0: p.h("MULTIPLY", pu, 1.4), 1: p.h("MULTIPLY", acak, 191.0), 2: p.h("MULTIPLY", pv, .5)}).outputs[0], 1.0, 2.0)
    perabot = p.h("MULTIPLY", p.halus(pv, 1.3, 1.9, 1.0, 0.0), p.halus(perabot, .42, .52))
    terang = p.h("ADD", p.h("MULTIPLY", plafon, p.h("MULTIPLY_ADD", lampu, 7.0, .55)), p.h("MULTIPLY", belakang, p.h("SUBTRACT", .62, p.h("MULTIPLY", perabot, .50))))
    terang = p.h("ADD", terang, p.h("MULTIPLY", p.h("SUBTRACT", 1.0, p.h("MAXIMUM", belakang, plafon)), p.h("SUBTRACT", .42, p.h("MULTIPLY", dalam, .045))))
    tirai = p.h("MULTIPLY", p.h("GREATER_THAN", p.h("FRACT", p.h("MULTIPLY", acak, 7.13)), .72), p.h("GREATER_THAN", v, p.h("SUBTRACT", 1.0, p.h("FRACT", p.h("MULTIPLY", acak, 13.7)))))
    terang = p.pilih(tirai, terang, p.h("MULTIPLY_ADD", p.h("PINGPONG", p.h("MULTIPLY", v, 40.0), 1.0), .10, .30))
    k = p.n("ShaderNodeBlackbody", {0: p.h("MULTIPLY_ADD", suhu, 4200.0, 2600.0)}).outputs[0]       # hangat sampai putih dingin
    # tiap panel miring sedikit berbeda, ditambah riak halus pada kacanya
    pos = p.n("ShaderNodeTexCoord").outputs["Object"]
    miring = p.h("ADD", p.h("MULTIPLY", p.h("SUBTRACT", u, .5), p.h("SUBTRACT", acak, .5)), p.h("MULTIPLY", p.h("SUBTRACT", v, .5), p.h("SUBTRACT", p.h("FRACT", p.h("MULTIPLY", acak, 5.7)), .5)))
    riak = p.h("ADD", p.h("MULTIPLY", p.derau(pos, .38, 2.0, .4), .030), p.h("MULTIPLY", p.derau(pos, 2.6, 2.0, .4), .0018))
    b = p.n("ShaderNodeBump", {"Strength": .6, "Distance": S, "Height": p.h("ADD", riak, p.h("MULTIPLY", miring, .022))})
    rona = p.campur(p.halus(rumah, .2, .8), (.014, .026, .036), (.020, .034, .028))
    rona = p.campur(p.h("MULTIPLY", tirai, .7), rona, (.20, .195, .185))
    return p.selesai(Base_Color=rona, Metallic=.10, IOR=1.52, Roughness=p.h("MULTIPLY_ADD", acak, .07, .05), Normal=b.outputs[0], Coat_Weight=.9, Coat_Roughness=.04, Coat_IOR=2.0,
                     Emission_Color=k, Emission_Strength=p.h("MULTIPLY", terang, p.h("MULTIPLY_ADD", nyala, 1.5, .012)))


def bahan_padat(nama, rona, S, kasar=.8, logam=0.0, kotor=.7, halus=0.0):
    p = P(nama)
    pos = p.n("ShaderNodeTexCoord").outputs["Object"]
    n = p.derau(pos, .33, 9.0)
    c = p.campur(p.halus(n, .34, .68), tuple(.68 * x for x in rona), rona)
    d = p.h("MULTIPLY", p.kotoran(pos, S), kotor)
    b = p.n("ShaderNodeBump", {"Strength": .25, "Distance": .02 * S, "Height": p.derau(pos, 5.5, 8.0)})
    return p.selesai(Base_Color=p.campur(d, c, tuple(.10 + .10 * x for x in rona) if logam < .5 else tuple(.30 * x for x in rona)), Metallic=logam,
                     Roughness=p.h("ADD", p.h("MULTIPLY", n, .22), p.h("MULTIPLY_ADD", d, .2, kasar - .14)), Normal=b.outputs[0], Coat_Weight=halus, Coat_Roughness=.2)


def bahan_nyala(nama, rona, kuat):
    return P(nama).selesai(Base_Color=(0.0, 0.0, 0.0), Emission_Color=rona, Emission_Strength=kuat)


def bahan_merah():
    """Lampu penanda pesawat: berkedip pelan, dua detik sekali pada 24 fps."""
    p = P("Blok | Lampu pesawat")
    e = p.n("ShaderNodeEmission", {0: (1.0, .025, .012), 1: 60.0})
    p.n("ShaderNodeOutputMaterial", {0: e.outputs[0]})
    d = e.inputs[1].driver_add("default_value").driver
    d.type, d.expression = "SCRIPTED", "18 + 60 * max(0, sin(frame * 0.1309))"
    return p.m


def bahan_videotron(i):
    """Layar LED: grafis bergerak buatan prosedur dengan kisi piksel yang terlihat dari dekat."""
    p = P(f"Blok | Videotron {i + 1}")
    A, B, C = (((1.0, .10, .03), (.03, .10, .95), (1.0, .62, .10)), ((.0, .55, .85), (.85, .05, .42), (.95, .95, 1.0)), ((.95, .42, .02), (.55, .02, .10), (1.0, .85, .30)), ((.03, .70, .38), (.02, .12, .45), (.90, 1.0, .70)))[i % 4]
    uv = p.pisah(p.n("ShaderNodeUVMap", uv_map="sel_uv").outputs[0])
    w = p.n("ShaderNodeValue")
    d = w.outputs[0].driver_add("default_value").driver
    d.type, d.expression = "SCRIPTED", "frame / 24"
    x, y, t = uv[0], uv[1], w.outputs[0]
    pita = p.h("SINE", p.h("ADD", p.h("ADD", p.h("MULTIPLY", x, 5.0 + i), p.h("MULTIPLY", y, 3.2)), p.h("MULTIPLY", t, .8)))
    c = p.campur(p.halus(y, 0.0, 1.0), A, B)
    c = p.campur(p.halus(pita, .55, .62), c, C)
    r = p.h("SQRT", p.h("ADD", p.h("POWER", p.h("MULTIPLY", p.h("SUBTRACT", x, .5), 1.9), 2.0), p.h("POWER", p.h("SUBTRACT", y, .52), 2.0)))
    c = p.campur(p.halus(r, .235, .245, 1.0, 0.0), c, (1.0, 1.0, 1.0))
    c = p.campur(p.halus(r, .175, .185, 1.0, 0.0), c, B)
    baris = p.h("MULTIPLY", p.h("GREATER_THAN", p.h("FRACT", p.h("MULTIPLY", x, 14.0)), .22), p.h("LESS_THAN", p.h("ABSOLUTE", p.h("SUBTRACT", y, .13)), .035))
    c = p.campur(baris, c, (1.0, 1.0, 1.0))
    led = p.h("MULTIPLY", p.halus(p.h("PINGPONG", p.h("MULTIPLY", x, 360.0), 1.0), .1, .4), p.halus(p.h("PINGPONG", p.h("MULTIPLY", y, 200.0), 1.0), .1, .4))
    return p.selesai(Base_Color=(.01, .01, .012), Roughness=.35, Emission_Color=c, Emission_Strength=p.h("MULTIPLY_ADD", led, 3.4, 1.4))


def bahan_aspal(S):
    p = P("Blok | Aspal")
    pos = p.n("ShaderNodeTexCoord").outputs["Object"]
    a, b, c = p.derau(pos, .06, 9.0), p.derau(pos, 38.0, 3.0), p.derau(p.vek("MULTIPLY", pos, (1.1, .035, 1.0)), 1.0, 4.0)
    q = p.n("ShaderNodeTexVoronoi", {"Vector": p.vek("ADD", pos, p.n("ShaderNodeVectorMath", {0: p.n("ShaderNodeTexNoise", {"Vector": pos, "Scale": .5}).outputs[1], "Scale": 2.5}, operation="SCALE").outputs[0]), "Scale": .11}, feature="DISTANCE_TO_EDGE")
    retak = p.h("MULTIPLY", p.halus(q.outputs[0], .002, .008, 1.0, 0.0), p.halus(a, .50, .60))
    w = p.campur(p.halus(a, .35, .65), (.022, .022, .024), (.060, .058, .055))
    w = p.campur(p.h("MULTIPLY", p.halus(c, .48, .66), .5), w, (.016, .016, .017))        # jejak roda dan oli
    w = p.campur(p.h("MULTIPLY", p.halus(b, .55, .75), .22), w, (.17, .165, .155))
    w = p.campur(retak, w, (.008, .008, .008))
    n = p.n("ShaderNodeBump", {"Strength": .45, "Distance": .012 * S, "Height": p.h("SUBTRACT", b, retak)})
    return p.selesai(Base_Color=w, Roughness=p.h("SUBTRACT", .86, p.h("MULTIPLY", p.halus(c, .45, .7), .30)), Normal=n.outputs[0])


def bahan_trotoar(S):
    p = P("Blok | Trotoar")
    pos = p.n("ShaderNodeTexCoord").outputs["Object"]
    b = p.n("ShaderNodeTexBrick", {"Vector": pos, "Scale": 1.0, "Mortar Size": .012, "Brick Width": .6, "Row Height": .3, "Color1": (.27, .26, .245, 1), "Color2": (.37, .36, .335, 1), "Mortar": (.09, .085, .075, 1)})
    d = p.h("MULTIPLY", p.kotoran(pos, S, 1.2), .7)
    n = p.derau(pos, .18, 8.0)
    c = p.campur(p.halus(n, .4, .7), b.outputs[0], p.campur(1.0, b.outputs[0], (.62, .60, .56), "MULTIPLY"))
    h = p.n("ShaderNodeBump", {"Strength": .5, "Distance": .015 * S, "Height": p.h("SUBTRACT", p.derau(pos, 14.0), p.h("MULTIPLY", b.outputs["Fac"], 1.5))})
    return p.selesai(Base_Color=p.campur(d, c, (.085, .07, .052)), Roughness=.78, Normal=h.outputs[0])


def bahan_daun(nama, muda, tua):
    p = P(nama)
    acak = p.n("ShaderNodeNewGeometry").outputs["Random Per Island"]
    c = p.campur(acak, tua, muda)
    d = p.n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .45})
    t = p.n("ShaderNodeBsdfTranslucent", {0: p.campur(.5, c, (.30, .42, .04))})
    x = p.n("ShaderNodeMixShader", {0: .34, 1: d.outputs[0], 2: t.outputs[0]})
    p.n("ShaderNodeOutputMaterial", {0: x.outputs[0]})
    return p.m


RANGKA = (("Blok | Aluminium gelap", (.045, .048, .054), .36, .85), ("Blok | Aluminium perak", (.52, .53, .55), .34, .85), ("Blok | Perunggu", (.19, .125, .075), .36, .85), ("Blok | Beton putih", (.60, .585, .55), .80, 0.0))
B = {}


def siapkan(S=1.0):
    """Bahan dibuat sekali untuk skala S."""
    if B.get("S") == S and "kaca" in B:
        try:
            B["kaca"].name
            return B
        except ReferenceError:
            pass
    B.clear()
    B.update(S=S, rangka=[bahan_padat(n, c, S, k, m) for n, c, k, m in RANGKA], kaca=bahan_kaca(S), beton=bahan_padat("Blok | Beton", (.36, .345, .32), S, .86, 0.0, .9),
             kisi=bahan_padat("Blok | Kisi mesin", (.075, .078, .083), S, .5, .6), merah=bahan_merah(), led=[bahan_videotron(i) for i in range(4)], putih=bahan_padat("Blok | Cat putih", (.70, .70, .67), S, .6, 0.0, .5),
             baja=bahan_padat("Blok | Baja", (.34, .35, .37), S, .42, .85), gelap=bahan_padat("Blok | Gelap", (.03, .032, .035), S, .6), hijau=bahan_padat("Blok | Helipad", (.05, .11, .08), S, .8),
             hangat=bahan_nyala("Blok | Lampu hangat", (1.0, .66, .34), 14.0), railing=bahan_padat("Blok | Railing", (.10, .14, .15), S, .16, .3, .2, .6))
    return B


# ================================================================ geometri

class Jaring:
    """Penampung titik, bidang, dan nomor bahan untuk benda padat sederhana."""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def tambah(self, v, f, m):
        k = len(self.v)
        self.v += [tuple(p) for p in v]
        self.f += [tuple(i + k for i in q) for q in f]
        self.m += [m] * len(f)

    def kotak(self, c, s, m=0, z0=True):
        x, y = s[0] / 2, s[1] / 2
        a, b = (c[2], c[2] + s[2]) if z0 else (c[2] - s[2] / 2, c[2] + s[2] / 2)
        self.tambah([(c[0] + i * x, c[1] + j * y, z) for z in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                    [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)

    def balok(self, p, q, n, d0, d1, z0, z1, m=0):
        """Balok di atas ruas dinding p-q: menjorok dari d0 ke d1 searah normal n."""
        a = [(p[0] + n[0] * d0, p[1] + n[1] * d0), (q[0] + n[0] * d0, q[1] + n[1] * d0), (q[0] + n[0] * d1, q[1] + n[1] * d1), (p[0] + n[0] * d1, p[1] + n[1] * d1)]
        self.tambah([(*x, z) for z in (z0, z1) for x in a], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m)

    def silinder(self, c, r0, r1, t, n=16, m=0):
        self.tambah([(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), c[2] + z) for r, z in ((r0, 0), (r1, t)) for i in range(n)],
                    [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n)), tuple(range(n - 1, -1, -1))], m)

    def pipa(self, titik, jari, m=0, n=6):
        """Pipa lewat beberapa titik dengan jari-jari tiap titik."""
        T = [V(p) for p in titik]
        r = jari if isinstance(jari, (list, tuple)) else [jari] * len(T)
        v = []
        for i, p in enumerate(T):
            q = (T[min(len(T) - 1, i + 1)] - T[max(0, i - 1)]).to_track_quat("Z", "Y")
            v += [p + q @ V((r[i] * math.cos(2 * math.pi * k / n), r[i] * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]
        e = (len(T) - 1) * n
        self.tambah(v, [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(T) - 1) for k in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(e, e + n))], m)

    def mesh(self, nama, bahan, halus=False):
        me = bpy.data.meshes.new(nama)
        me.from_pydata(self.v, [], self.f)
        for b in bahan:
            me.materials.append(b)
        me.polygons.foreach_set("material_index", self.m)
        if halus:
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        return me


def bagi(sudut, petak):
    """Pecah tiap sisi poligon menjadi ruas sepanjang kira-kira satu petak jendela."""
    out = []
    for i, p in enumerate(sudut):
        q = sudut[(i + 1) % len(sudut)]
        n = max(1, round(math.dist(p, q) / petak))
        out += [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n)]
    return out


def persegi(a, b):
    return [(-a, -b), (a, -b), (a, b), (-a, b)]


def coakan(a, b, c):
    """Persegi dengan sudut bertakik."""
    return [(-a + c, -b), (a - c, -b), (a - c, -b + c), (a, -b + c), (a, b - c), (a - c, b - c), (a - c, b), (-a + c, b), (-a + c, b - c), (-a, b - c), (-a, -b + c), (-a + c, -b + c)]


def tumpul(a, b, r, n=5):
    """Persegi dengan sudut melengkung."""
    out = []
    for cx, cy, t in ((a - r, -b + r, -90), (a - r, b - r, 0), (-a + r, b - r, 90), (-a + r, -b + r, 180)):
        out += [(cx + r * math.cos(math.radians(t + 90 * i / n)), cy + r * math.sin(math.radians(t + 90 * i / n))) for i in range(n + 1)]
    return out


def oval(a, b, pangkat, petak):
    """Lengkung superelips dengan titik berjarak sama."""
    s = lambda x: math.copysign(abs(x) ** (2 / pangkat), x)
    T = [(a * s(math.cos(2 * math.pi * i / 720)), b * s(math.sin(2 * math.pi * i / 720))) for i in range(720)]
    L = [0.0]
    for i in range(720):
        L.append(L[-1] + math.dist(T[i], T[(i + 1) % 720]))
    n, out, k = max(12, round(L[-1] / petak)), [], 0
    for j in range(n):
        d = L[-1] * j / n
        while L[k + 1] < d:
            k += 1
        t = (d - L[k]) / max(1e-9, L[k + 1] - L[k])
        p, q = T[k], T[(k + 1) % 720]
        out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def normal(C):
    """Normal ke luar di tiap titik cincin, dengan panjang miter supaya tebalnya tetap di sudut."""
    N, n = [], len(C)
    for i in range(n):
        p, q, r = V(C[i - 1]), V(C[i]), V(C[(i + 1) % n])
        a, b = (q - p).normalized(), (r - q).normalized()
        a, b = V((a.y, -a.x)), V((b.y, -b.x))
        m = a + b
        m = m.normalized() if m.length > 1e-4 else a
        N.append(tuple(m / max(.5, m.dot(a))))
    return N


class Gedung:
    """Kumpulan petak jendela (fasad) dan benda tambahan (detail) untuk satu gedung, dalam meter."""

    def __init__(self, r):
        self.r, self.D, self.sel, self.atap, self.puncak, self.jari = r, Jaring(), [], [], 0.0, 0.0
        self.ciri, self.v = r.random(), []
        self.layar = 0

    # ---- badan gedung
    def badan(self, C, Z, bingkai=.10, dalam=.30, mesin=(), nyala=NYALA, tutup=True):
        """C = cincin denah tiap lantai (jumlah titik sama), Z = tinggi tiap lantai (angka atau daftar per titik)."""
        r, n = self.r, len(C[0])
        k0 = len(self.v)
        for c, z in zip(C, Z):
            self.v += [(p[0], p[1], z[i] if isinstance(z, list) else z) for i, p in enumerate(c)]
        for k in range(len(C) - 1):
            penyewa, isi = r.random(), r.random()                      # satu penyewa mengisi beberapa jendela berurutan
            lantai_penuh = r.random() < .10
            i0 = r.randrange(n)
            for j in range(n):
                i = (i0 + j) % n
                if r.random() < .16:
                    penyewa, isi = r.random(), r.random()
                on = lantai_penuh or isi < nyala
                a, b = k0 + k * n + i, k0 + k * n + (i + 1) % n
                lebar = math.dist(C[k][i], C[k][(i + 1) % n])
                self.sel.append(((a, b, b + n, a + n), (r.random(), (.35 + .65 * r.random()) if on and r.random() < .9 else 0.0, penyewa), k in mesin, round(min(bingkai, .28 * lebar), 3), round(min(dalam, .45 * lebar), 3)))
        self.jari = max(self.jari, max(math.hypot(*p) for p in C[0]))
        z = Z[-1]
        z = max(z) if isinstance(z, list) else z
        if tutup:
            m = len(self.D.v)
            self.D.v += [(p[0], p[1], Z[-1][i] if isinstance(Z[-1], list) else Z[-1]) for i, p in enumerate(C[-1])]
            self.D.f.append(tuple(range(m, m + n)))
            self.D.m.append(1)
        self.puncak = max(self.puncak, z)
        for k in mesin:                                                # kisi ventilasi di lantai mesin
            if k < len(C) - 1 and not isinstance(Z[k], list):
                for q in range(7):
                    self.gelang(C[k], Z[k] + .35 + q * (Z[k + 1] - Z[k] - .5) / 7, .10, -.05, .22, 2)

    def gelang(self, C, z, tebal, d0, d1, m=0):
        """Bilah mendatar mengelilingi denah, dari d0 ke d1 meter di luar dinding."""
        N, n = normal(C), len(C)
        zz = z if isinstance(z, list) else [z] * n
        v = [(p[0] + q[0] * d, p[1] + q[1] * d, zz[i] + h) for d, h in ((d0, 0), (d1, 0), (d1, tebal), (d0, tebal)) for i, (p, q) in enumerate(zip(C, N))]
        self.D.tambah(v, [(j * n + i, j * n + (i + 1) % n, ((j + 1) % 4) * n + (i + 1) % n, ((j + 1) % 4) * n + i) for j in range(4) for i in range(n)], m)

    def sirip(self, C, Z, tiap, lebar, dalam, m=0, naik=0.0):
        """Sirip tegak yang mengikuti lengkung gedung dari bawah ke atas."""
        n = len(C[0])
        L = range(len(C)) if any(math.dist(C[k][0], C[0][0]) > .02 for k in range(len(C))) else (0, len(C) - 1)
        NN = [normal(C[k]) for k in L]
        for i in range(0, n, tiap):
            v = []
            for a, k in enumerate(L):
                p, q = C[k][i], NN[a][i]
                h = math.hypot(*q)
                q = (q[0] / h, q[1] / h)
                t = (-q[1], q[0])
                z = (Z[k][i] if isinstance(Z[k], list) else Z[k]) + (naik if a == len(L) - 1 else 0)
                v += [(p[0] + t[0] * x + q[0] * y, p[1] + t[1] * x + q[1] * y, z) for x, y in ((lebar / 2, -.06), (-lebar / 2, -.06), (-lebar / 2, dalam), (lebar / 2, dalam))]
            e = 4 * (len(L) - 1)
            self.D.tambah(v, [(4 * a + b, 4 * a + (b + 1) % 4, 4 * a + 4 + (b + 1) % 4, 4 * a + 4 + b) for a in range(len(L) - 1) for b in range(4)] + [(3, 2, 1, 0), (e, e + 1, e + 2, e + 3)], m)

    def gaya(self, nama, C, Z, mesin=()):
        """Peneduh dan balkon di atas petak jendela."""
        r = self.r
        lt = [k for k in range(1, len(C) - 1) if k not in mesin and not isinstance(Z[k], list)]
        if nama == "tegak":
            self.sirip(C, Z, 1, .11, r.uniform(.45, .85), 0, 1.6)
        elif nama == "jarang":
            self.sirip(C, Z, 3, .32, r.uniform(.6, .95), 0, 1.2)
            for k in lt[::2]:
                self.gelang(C[k], Z[k] - .10, .20, -.04, .20)
        elif nama == "mendatar":
            for k in lt:
                self.gelang(C[k], Z[k] - .08, .09, -.04, .78)
                self.gelang(C[k], Z[k] + 2.75, .06, -.04, .42)
        elif nama == "balkon":
            n = len(C[0])
            pilih = {i for i in range(n) if (i // 3) % 2 == 0}
            for k in lt:
                N = normal(C[k])
                for i in pilih:
                    p, q = C[k][i], C[k][(i + 1) % n]
                    d = math.dist(p, q)
                    if d < 1.4:
                        continue
                    u = ((q[1] - p[1]) / d, -(q[0] - p[0]) / d)
                    self.D.balok(p, q, u, -.05, 1.45, Z[k] - .16, Z[k], 1)
                    self.D.balok(p, q, u, 1.38, 1.43, Z[k], Z[k] + 1.05, 3)
        for k in mesin:                                                # teras keliling dengan railing di lantai mesin
            if 0 < k < len(C) - 1 and not isinstance(Z[k], list):
                self.gelang(C[k], Z[k] - .22, .30, -.05, 1.5, 1)
                self.gelang(C[k], Z[k] + .08, 1.05, 1.36, 1.41, 3)

    def dak(self, C, z, a, b, isi=True, tinggi=1.5):
        """Bibir atap, ruang mesin, dan daftar tempat untuk benda atap."""
        self.gelang(C, z - .05, tinggi, -.34, .06, 1)
        self.gelang(C, z + tinggi - .05, .10, -.42, .14, 0)
        if isi:
            self.atap.append((z, C, isi if isinstance(isi, tuple) else None))
        if z > 45:
            N, d = len(C), sorted(range(len(C)), key=lambda i: -(abs(C[i][0]) + abs(C[i][1])))
            ambil = []
            for i in d:
                if all(math.dist(C[i], C[j]) > .8 * min(a, b) for j in ambil):
                    ambil.append(i)
                if len(ambil) == 4:
                    break
            for i in ambil:
                self.lampu(C[i][0] * .985, C[i][1] * .985, z + tinggi + .05)

    def lampu(self, x, y, z):
        self.D.silinder((x, y, z), .10, .10, .35, 8, 5)
        self.D.silinder((x, y, z + .35), .24, .20, .42, 10, 4)

    def videotron(self, p, q, z0, tinggi, m):
        """Layar LED berbingkai pada ruas dinding p-q."""
        d = math.dist(p, q)
        u = ((q[1] - p[1]) / d, -(q[0] - p[0]) / d)
        self.D.balok(p, q, u, .10, .75, z0 - .35, z0 + tinggi + .35, 5)
        k = len(self.D.v)
        t = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
        a = (p[0] + t[0] * .3 + u[0] * .78, p[1] + t[1] * .3 + u[1] * .78)
        b = (q[0] - t[0] * .3 + u[0] * .78, q[1] - t[1] * .3 + u[1] * .78)
        self.D.v += [(*a, z0), (*b, z0), (*b, z0 + tinggi), (*a, z0 + tinggi)]
        self.D.f.append((k, k + 1, k + 2, k + 3))
        self.D.m.append(6 + m % 4)

    # ---- menjadi objek
    def objek(self, nama, S, kol, bahan):
        """Fasad dibuat dengan dua kali inset bmesh: bingkai rata, lalu kaca ditekan masuk."""
        ind = bpy.data.objects.new(nama, None)
        kol.objects.link(ind)
        ind.empty_display_size, ind.scale = 5, (S,) * 3
        bm = bmesh.new()
        vv = [bm.verts.new(p) for p in self.v]
        uv, ls, lg = bm.loops.layers.uv.new("sel_uv"), bm.faces.layers.float_vector.new("sel"), bm.faces.layers.float.new("gedung")
        kel = {}
        for q, a, kisi, t, d in self.sel:
            f = bm.faces.new([vv[i] for i in q])
            f[ls], f[lg] = a, self.ciri
            f.material_index = 2 if kisi else 1
            for l, x in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                l[uv].uv = x
            kel.setdefault((t, .55 if kisi else d), []).append(f)
        for (t, d), F in kel.items():
            for tebal, dorong in ((t, 0.0), (.012, -d)):
                for f in bmesh.ops.inset_individual(bm, faces=F, thickness=tebal, depth=dorong, use_even_offset=True)["faces"]:
                    f.material_index = 0
        me = bpy.data.meshes.new(nama + " fasad")
        bm.to_mesh(me)
        bm.free()
        for x in (bahan, B["kaca"], B["kisi"]):
            me.materials.append(x)
        o = bpy.data.objects.new(nama + " fasad", me)
        kol.objects.link(o)
        o.parent = ind
        me = self.D.mesh(nama + " detail", [bahan, B["beton"], B["kisi"], B["railing"], B["merah"], B["gelap"], *B["led"], B["hangat"]])
        l = me.uv_layers.new(name="sel_uv")
        for p in me.polygons:
            if 6 <= p.material_index <= 9:
                for i, x in zip(p.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
                    l.data[i].uv = x
        o = bpy.data.objects.new(nama + " detail", me)
        kol.objects.link(o)
        o.parent = ind
        return ind


# ================================================================ benda atap dan pohon (mesh dipakai bersama)

def aset(kunci):
    """Mesh bersama; dibuat saat pertama diminta."""
    A = B.setdefault("aset", {})
    if kunci in A:
        return A[kunci]
    j, bahan = Jaring(), [B["putih"], B["baja"], B["gelap"], B["beton"], B["hijau"], B["merah"]]
    if kunci == "chiller":                                             # deret chiller dengan kipas dan pipa
        j.kotak((0, 0, .3), (6.0, 2.2, 2.0), 0)
        for x in (-2.6, 0, 2.6):
            j.kotak((x, 0, 0), (.2, 2.0, .3), 1)
        for x in (-2.1, -.7, .7, 2.1):
            j.silinder((x, 0, 2.3), .60, .60, .28, 18, 1)
            j.silinder((x, 0, 2.5), .52, .52, .09, 18, 2)
        for i in range(10):
            j.kotak((0, 0, .5 + .17 * i), (5.7, 2.26, .06), 1)
        j.pipa([(3.0, .5, .9), (3.8, .5, .9), (3.8, .5, .15), (3.8, 3.4, .15)], .13, 1, 8)
        j.pipa([(3.0, -.5, .9), (4.2, -.5, .9), (4.2, -.5, .15), (4.2, 3.4, .15)], .13, 1, 8)
    elif kunci == "pendingin":
        j.kotak((0, 0, .4), (3.6, 3.6, 3.0), 0)
        for i in range(10):
            j.kotak((0, 0, .7 + .22 * i), (3.68, 3.68, .07), 1)
        j.silinder((0, 0, 3.4), 1.4, 1.6, .8, 26, 0)
        j.silinder((0, 0, 4.05), 1.32, 1.42, .06, 26, 2)
        for x in (-1.6, 1.6):
            j.kotak((x, 0, 0), (.2, 3.4, .4), 1)
    elif kunci == "kondensor":                                         # unit AC luar
        for y in (-.35, .35):
            j.kotak((0, y, 0), (1.6, .10, .18), 2)
        j.kotak((0, 0, .18), (1.7, .95, 1.25), 0)
        for x in (-.40, .40):
            j.silinder((x, 0, 1.43), .33, .33, .07, 14, 1)
            j.silinder((x, 0, 1.47), .28, .28, .04, 14, 2)
        for i in range(6):
            j.kotak((0, 0, .34 + .17 * i), (1.55, 1.0, .05), 1)
    elif kunci == "tangki":
        j.silinder((0, 0, .5), 1.3, 1.3, 2.6, 24, 0)
        j.silinder((0, 0, 3.1), 1.3, .3, .45, 24, 0)
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            j.kotak((.95 * math.cos(a), .95 * math.sin(a), 0), (.18, .18, .5), 1)
        j.pipa([(1.36, 0, .4), (1.36, 0, 3.2)], .05, 1)
    elif kunci == "tangga":
        j.kotak((0, 0, 0), (3.6, 5.4, 3.0), 3)
        j.kotak((0, 0, 3.0), (4.0, 5.8, .2), 3)
        j.kotak((0, -2.73, 0), (1.05, .08, 2.15), 2)
        for i in range(6):
            j.kotak((1.83, 1.0, 1.2 + .22 * i), (.08, 1.8, .08), 1)
    elif kunci == "saluran":
        j.kotak((0, 0, .5), (8.0, .9, .75), 1)
        j.kotak((3.55, 2.2, .5), (.9, 4.4, .75), 1)
        for x in (-3.4, -1.1, 1.2):
            j.kotak((x, 0, 0), (.12, 1.0, .5), 2)
            j.kotak((x + .6, 0, .46), (.08, 1.0, .84), 0)
    elif kunci == "helipad":
        j.silinder((0, 0, 2.2), 9.5, 9.5, .4, 60, 4)
        for r_, z, m in ((8.0, 2.602, 0), (7.45, 2.607, 4)):
            j.silinder((0, 0, z), r_, r_, .004, 60, m)
        for x in (-1.6, 1.6):
            j.kotak((x, 0, 2.612), (.7, 5.4, .006), 0)
        j.kotak((0, 0, 2.612), (3.2, .7, .006), 0)
        for i in range(18):
            a = 2 * math.pi * i / 18
            c, s = math.cos(a), math.sin(a)
            j.pipa([(8.0 * c, 8.0 * s, 0), (8.8 * c, 8.8 * s, 2.25)], .12, 1)
            j.pipa([(9.5 * c, 9.5 * s, 2.35), (11.0 * c, 11.0 * s, 2.55)], .05, 1)
            if i % 3 == 0:
                j.silinder((9.2 * c, 9.2 * s, 2.6), .11, .09, .16, 8, 5)
        for i in range(8):
            j.kotak((10.2 + .32 * i, 0, 2.3 - .29 * (i + 1)), (.32, 1.3, .07), 1)
    elif kunci in ("menara24", "menara38"):                            # menara komunikasi rangka baja
        t = float(kunci[-2:])
        r0, n = .055 * t ** .85 + .5, int(t / 2.4)
        L = lambda k: r0 * (1 - .84 * k)
        s = ((1, 1), (-1, 1), (-1, -1), (1, -1))
        j.kotak((0, 0, 0), (3.2 * r0, 3.2 * r0, .5), 3)
        for q in range(4):
            j.pipa([(s[q][0] * L(0), s[q][1] * L(0), .4), (s[q][0] * L(1), s[q][1] * L(1), t)], .08, 1)
            for i in range(n):
                a, b = i / n, (i + 1) / n
                p, w = s[q], s[(q + 1) % 4]
                j.pipa([(p[0] * L(a), p[1] * L(a), .4 + (t - .4) * a), (w[0] * L(b), w[1] * L(b), .4 + (t - .4) * b)], .035, 1, 5)
                j.pipa([(p[0] * L(b), p[1] * L(b), .4 + (t - .4) * b), (w[0] * L(b), w[1] * L(b), .4 + (t - .4) * b)], .035, 1, 5)
        j.pipa([(0, 0, t - .5), (0, 0, t * 1.24)], .06, 0)
        j.silinder((0, 0, t * 1.24), .22, .16, .5, 10, 5)
        for a, h in ((.3, .5), (2.2, .58), (4.4, .68), (5.4, .80)):    # antena piringan dan panel
            c = L(h) + .4
            q = V((math.cos(a), math.sin(a), 0))
            j.pipa([q * c + V((0, 0, t * h)), q * (c + .12) + V((0, 0, t * h)), q * (c + .45) + V((0, 0, t * h))], [.12, .75, .85], 0, 18)
        for i in range(6):
            a = i * math.pi / 3
            j.kotak(((L(.93) + .35) * math.cos(a), (L(.93) + .35) * math.sin(a), t * .90), (.18, .18, 1.9), 0)
        for h in (.5, .99):
            j.silinder((L(h), L(h), t * h), .16, .13, .35, 8, 5)
    elif kunci.startswith("pohon"):
        return A.setdefault(kunci, pohon(kunci))
    elif kunci == "lampu_jalan":
        j.pipa([(0, 0, 0), (0, 0, 8.6), (0, .35, 9.3), (0, 1.3, 9.75), (0, 2.6, 9.9)], [.11, .08, .07, .06, .05], 1, 8)
        j.silinder((0, 0, 0), .2, .15, .7, 10, 1)
        j.kotak((0, 2.75, 9.8), (.32, .95, .12), 1)
        bahan = [B["putih"], B["baja"], B["hangat"]]
        j.kotak((0, 2.75, 9.785), (.26, .8, .02), 2)
    A[kunci] = j.mesh("Blok " + kunci, bahan)
    return A[kunci]


def pohon(kunci):
    """Trembesi bertajuk payung (pohon0-3) dan palem raja (pohon4-5)."""
    i = int(kunci[-1])
    r, j = random.Random(900 + i), Jaring()

    def helai(p, u, w, a, b, m):
        u, w = u.normalized(), w.normalized()
        j.tambah([p - u * a - w * b, p + u * a - w * b, p + u * a * .7 + w * b, p - u * a * .7 + w * b], [(0, 1, 2, 3)], m)
    if i < 4:
        t = r.uniform(3.2, 4.4)
        d = V((r.uniform(-.4, .4), r.uniform(-.4, .4), t))
        j.pipa([(0, 0, -.2), d * .5 + V((r.uniform(-.15, .15), 0, 0)), d], [.34, .24, .21], 0, 9)
        n = r.randint(5, 7)
        for k in range(n):
            a = 2 * math.pi * k / n + r.uniform(-.3, .3)
            L = r.uniform(2.4, 4.3)
            u = V((math.cos(a), math.sin(a), 0))
            e = d + u * L + V((0, 0, r.uniform(1.5, 2.9)))
            j.pipa([d, d + u * L * .45 + V((0, 0, 1.25)), e], [.15, .09, .035], 0, 6)
            for _ in range(3):
                c = e + V((r.uniform(-1.4, 1.4), r.uniform(-1.4, 1.4), r.uniform(-.25, .8)))
                R = r.uniform(1.1, 1.8)
                for _ in range(105):
                    q = V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * R * r.random() ** .4
                    q.z *= .52
                    nr = (q + V((r.gauss(0, .5), r.gauss(0, .5), .9 + r.gauss(0, .4)))).normalized()
                    w = nr.cross(V((r.gauss(0, 1), r.gauss(0, 1), .1))).normalized()
                    helai(c + q, w, nr.cross(w), r.uniform(.10, .17), r.uniform(.17, .29), 1)
    else:
        t = r.uniform(8.0, 11.0)
        g = r.uniform(-.5, .5)
        j.pipa([(0, 0, -.2), (g * .15, 0, t * .3), (g * .5, 0, t * .7), (g, 0, t)], [.27, .22, .19, .15], 0, 12)
        j.pipa([(g, 0, t), (g, 0, t + 1.2)], [.16, .10], 1, 10)
        for k in range(17):
            a, e = 2.4 * k, r.uniform(.05, 1.0)
            u, L = V((math.cos(a), math.sin(a), 0)), r.uniform(2.6, 3.4)
            C = [V((g, 0, t + 1.1)) + u * L * x + V((0, 0, L * (e * x - 1.05 * x * x))) for x in (0, .2, .4, .6, .8, 1)]
            j.pipa(C, [.045, .04, .032, .025, .016, .006], 1, 4)
            s = u.cross(V((0, 0, 1)))
            for q in range(26):
                x = .16 + .82 * q / 26
                b = min(4, int(x * 5))
                p = C[b].lerp(C[b + 1], x * 5 - b)
                for sg in (-1, 1):
                    w = (s * sg + u * .55 + V((0, 0, -.42 + r.uniform(-.12, .12)))).normalized()
                    pj = .62 * math.sin(math.pi * (.12 + .82 * x)) ** .6
                    helai(p + w * pj * .5, (u + V((0, 0, .3 * sg))), w, .030, pj * .5, 1)
    kulit = bahan_padat("Blok | Kulit pohon", (.17, .13, .095), B["S"], .92) if "Blok | Kulit pohon" not in bpy.data.materials else bpy.data.materials["Blok | Kulit pohon"]
    nm = "Blok | Daun trembesi" if i < 4 else "Blok | Daun palem"
    daun = bpy.data.materials.get(nm) or bahan_daun(nm, *(((.085, .155, .022), (.022, .058, .010)) if i < 4 else ((.095, .150, .035), (.030, .070, .014))))
    return j.mesh("Blok " + kunci, [kulit, daun])


def taruh(kunci, loc, putar, kol, induk=None, skala=1.0):
    m = aset(kunci)
    o = bpy.data.objects.new(m.name, m)
    kol.objects.link(o)
    o.parent, o.location, o.rotation_euler.z, o.scale = induk, loc, putar, (skala,) * 3
    return o


# ================================================================ empat tipe siluet

def lantai_mesin(n, r):
    """Satu atau dua lantai mesin, di sepertiga dan dua pertiga tinggi."""
    m = {max(3, round(n * .36))}
    if n > 26:
        m.add(round(n * .69))
    if r.random() < .4:
        m.add(n - 1)
    return m


def lobi(G, C, z=0.0, tinggi=6.0):
    """Lantai dasar tinggi berkaca penuh dengan kanopi masuk."""
    G.badan([C, C], [z, z + tinggi], .16, .55, (), .85, False)
    G.gelang(C, z + tinggi - .35, .55, -.05, 1.1, 1)


def bertingkat(r, n, lebar):
    """a) Menara yang mengecil bertingkat ke atas, tiap teras berbibir dan bertanaman."""
    G = Gedung(r)
    a, b = lebar * .5 * r.uniform(.95, 1.1), lebar * .5 * r.uniform(.78, .95)
    T = r.choice(((.46, .25, .17, .12), (.38, .27, .20, .15), (.55, .28, .17)))
    petak, gaya = r.uniform(2.6, 3.3), r.choice(("tegak", "jarang", "tegak"))
    z, k = 6.0, 1.0
    for i, bag in enumerate(T):
        m = max(3, round(n * bag))
        c = bagi(coakan(a * k, b * k, max(2.2, min(a, b) * k * .20)), petak)
        if i == 0:
            lobi(G, c)
        C, Z = [c] * (m + 1), [z + TINGGI * q for q in range(m + 1)]
        ms = {m - 1} if i < len(T) - 1 else set()
        G.badan(C, Z, .11, .34, ms)
        G.gaya(gaya, C, Z, ms)
        z = Z[-1]
        akhir = i == len(T) - 1
        G.dak(c, z, a * k, b * k, (a * k * .42, b * k * .42))
        if i:
            G.atap[i - 1] = (*G.atap[i - 1][:2], (a * k, b * k))        # teras: tingkat di atasnya menutup bagian tengah
        if akhir:
            c = bagi(persegi(a * k * .42, b * k * .42), petak)           # mahkota menyala dan tiang puncak
            G.badan([c, c, c], [z, z + 4, z + 8], .14, .3, (), .95)
            G.gelang(c, z + 8, 1.2, -.3, .3, 0)
            G.D.pipa([(0, 0, z + 8), (0, 0, z + 14), (0, 0, z + 14 + n * .45)], [.55, .35, .08], 0, 10)
            G.lampu(0, 0, z + 14 + n * .45)
            G.puncak = z + 15 + n * .45
        k *= r.uniform(.76, .85)
    return G


def lengkung(r, n, lebar):
    """b) Menara kaca bersudut lengkung yang meruncing, sedikit berpuntir, dengan mahkota miring."""
    G = Gedung(r)
    a, b, pk = lebar * .5 * r.uniform(1.0, 1.12), lebar * .5 * r.uniform(.72, .9), r.uniform(2.5, 3.6)
    dasar = oval(a, b, pk, r.uniform(2.3, 2.8))
    puntir, susut, gembung = math.radians(r.choice((0, 0, 12, 22, -18))), r.uniform(.18, .34), r.uniform(0, .08)

    def cincin(t):
        s = 1 + gembung * math.sin(math.pi * min(1, t * 1.3)) - susut * t ** 1.7
        c, d = math.cos(puntir * t), math.sin(puntir * t)
        return [((x * c - y * d) * s, (x * d + y * c) * s) for x, y in dasar]
    lobi(G, dasar)
    C, Z = [cincin(q / n) for q in range(n + 1)], [6.0 + TINGGI * q for q in range(n + 1)]
    ms = lantai_mesin(n, r)
    G.badan(C, Z, .055, .13, ms)
    G.gaya(r.choice(("mendatar", "tegak", "jarang")), C, Z, ms)
    c, z = C[-1], Z[-1]
    x0 = max(p[0] for p in c)
    G.dak(c, z, .72 * x0, .55 * x0, True, 1.2)
    # tabir kaca mahkota: tepi atasnya miring
    naik = [z + 3.0 + 6.5 * (p[0] / x0 + 1) for p in c]
    tengah = [z + (q - z) * .5 for q in naik]
    G.badan([c, c, c], [[z] * len(c), tengah, naik], .07, .10, (), .0, False)
    G.gelang(c, naik, .22, -.18, .16, 0)
    G.sirip([c, c], [[z] * len(c), naik], 4, .16, -.75, 0)             # rangka penahan di sisi dalam
    i = max(range(len(c)), key=lambda q: naik[q])
    G.lampu(c[i][0] * .98, c[i][1] * .98, naik[i] + .2)
    G.puncak = max(naik) + 1
    return G


def kembar(r, n, lebar):
    """c) Dua menara dengan tinggi berbeda, disatukan skybridge berangka di tengah."""
    G = Gedung(r)
    a, b = lebar * .27, lebar * r.uniform(.33, .40)
    sela = r.uniform(11, 15)
    petak, gaya = r.uniform(2.5, 3.1), r.choice(("mendatar", "tegak", "balkon"))
    n = max(n, LANTAI[0] + 3)
    n2 = max(LANTAI[0], round(n * r.uniform(.80, .92)))
    pos = ((-(a + sela / 2), n), (a + sela / 2, n2))
    for x, m in pos:
        d = [(p[0] + x, p[1]) for p in bagi(tumpul(a, b, min(a, b) * .30, 3), petak)]
        lobi(G, d)
        C, Z = [d] * (m + 1), [6.0 + TINGGI * q for q in range(m + 1)]
        ms = lantai_mesin(m, r)
        G.badan(C, Z, .10, .30, ms)
        G.gaya(gaya, C, Z, ms)
        G.gelang(d, Z[-1] - .05, 2.6, -.34, .06, 1)
        G.gelang(d, Z[-1] + 2.55, .12, -.42, .14, 0)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            G.lampu(x + sx * a * .88, sy * b * .88, Z[-1] + 2.7)
        G.atap.append((Z[-1], d, None))
    # skybridge tiga lantai di antara kedua menara
    k = round(n2 * r.uniform(.48, .62))
    z, h = 6.0 + TINGGI * k, 3
    c = bagi(persegi(sela / 2 + .7, 4.6), petak)
    G.badan([c] * (h + 1), [z + TINGGI * q for q in range(h + 1)], .12, .22, (), .8)
    G.D.kotak((0, 0, z - .7), (sela + 1.4, 9.6, .7), 1)
    G.D.kotak((0, 0, z + TINGGI * h), (sela + 1.4, 9.8, .35), 1)
    for y in (-4.95, 4.95):                                            # rangka silang dan penyangga miring
        for q in range(2):
            x0, x1 = -sela / 2 + q * sela / 2, q * sela / 2
            G.D.pipa([(x0, y, z), (x1, y, z + TINGGI * h)], .17, 0, 8)
            G.D.pipa([(x1, y, z), (x0, y, z + TINGGI * h)], .17, 0, 8)
        for sg in (-1, 1):
            G.D.pipa([(sg * .8, y * .8, z - .6), (sg * (sela / 2 + .3), y * .8, z - 8.5)], .30, 0, 10)
    G.jari = math.hypot(2 * a + sela / 2, b)
    return G


def berpodium(r, n, lebar):
    """d) Podium pertokoan yang lebar dengan videotron, menara ramping di atasnya."""
    G = Gedung(r)
    pa, pb = lebar * .80, lebar * .66
    lt, tp = r.randint(4, 6), 5.2
    d = bagi(tumpul(pa, pb, 5.0, 3), 5.0)
    C, Z = [d] * (lt + 1), [tp * q for q in range(lt + 1)]
    G.badan(C, Z, .22, .45, (), .75)
    for q in range(1, lt):
        G.gelang(d, Z[q] - .35, .70, -.05, .38, 1)
    zt = Z[-1]
    G.dak(d, zt, pa, pb, False, 1.6)
    G.D.kotak((0, -pb - 3.4, 4.6), (18, 7.0, .45), 1)                  # kanopi masuk dengan lampu
    for x in (-8, -2.7, 2.7, 8):
        G.D.kotak((x, -pb - 6.2, 0), (.5, .5, 4.6), 1)
        G.D.kotak((x, -pb - 3.4, 4.55), (.25, 6.0, .05), 10)
    m = r.randrange(4)
    tv = min(zt - 6.4, 13.0)
    for i, (p, q) in enumerate((((-pa * .62, -pb), (pa * .05, -pb)), ((pa, -pb * .45), (pa, pb * .35)), ((-pa, pb * .35), (-pa, -pb * .45)))):
        if i == 0 or r.random() < .8:
            G.videotron(p, q, 5.6, tv, m + i)
    a, b = lebar * .5 * r.uniform(.82, .95), lebar * .5 * r.uniform(.70, .86)
    petak = r.uniform(2.6, 3.2)
    c = bagi(r.choice((tumpul(a, b, 3.5, 3), coakan(a, b, 2.6), persegi(a, b))), petak)
    m = max(8, n - lt)
    C, Z = [c] * (m + 1), [zt + 1.0 + TINGGI * q for q in range(m + 1)]
    G.gelang(c, zt, 1.0, -.6, -.2, 1)
    ms = lantai_mesin(m, r)
    G.badan(C, Z, .36, .52, ms)
    G.gaya(r.choice(("balkon", "mendatar", "jarang", "balkon")), C, Z, ms)
    G.dak(c, Z[-1], a, b, True, 2.0)
    G.taman = (zt, pa, pb, a, b)
    G.jari = math.hypot(pa, pb)
    return G


TIPE = dict(zip(JENIS, (bertingkat, lengkung, kembar, berpodium)))


UKURAN = {"chiller": (4.4, 3.5), "pendingin": (1.9, 1.9), "tangki": (1.5, 1.5), "tangga": (2.0, 2.9), "saluran": (4.1, 4.5), "kondensor": (.95, .60), "helipad": (11.0, 11.0), "menara38": (2.9, 2.9), "menara24": (2.4, 2.4)}


def isi_atap(G, ind, kol):
    """Helipad atau menara komunikasi, lalu chiller, tangki, dan ruang tangga; semuanya di dalam denah atap dan tidak bersentuhan."""
    r = G.r
    for z, C, inti in G.atap:
        cx, cy = (sum(v) / len(C) for v in zip(*C))
        a, b = max(abs(p[0] - cx) for p in C), max(abs(p[1] - cy) for p in C)
        penuh = [(cx, cy, *inti)] if inti else []

        def dalam(x, y, jarak=.75):
            """Titik ada di dalam denah dan cukup jauh dari bibir atap."""
            di, n = False, len(C)
            for i in range(n):
                p, q = C[i], C[(i + 1) % n]
                if (p[1] > y) != (q[1] > y) and x < (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]) + p[0]:
                    di = not di
                d = (q[0] - p[0], q[1] - p[1])
                t = max(0, min(1, ((x - p[0]) * d[0] + (y - p[1]) * d[1]) / max(1e-9, d[0] ** 2 + d[1] ** 2)))
                if math.hypot(x - p[0] - d[0] * t, y - p[1] - d[1] * t) < jarak:
                    return False
            return di

        def muat(kunci, x, y, k):
            u, v = UKURAN[kunci] if k % 2 == 0 else UKURAN[kunci][::-1]
            if any(abs(x - e) < u + g + .25 and abs(y - f) < v + h + .25 for e, f, g, h in penuh):
                return False
            if not all(dalam(x + i * u, y + j * v) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                return False
            penuh.append((x, y, u, v))
            taruh(kunci, (x, y, z), k * math.pi / 2, kol, ind)
            return True
        if not inti:
            if r.random() < .55 and muat("helipad", cx, cy, r.randrange(2)):
                pass
            elif not muat("menara38" if G.puncak > 130 else "menara24", cx, cy, 0):
                muat("menara24", cx, cy, 0)
        for kunci, coba, batas in (("tangga", 60, 1), ("chiller", 120, 2), ("saluran", 60, 1), ("pendingin", 80, 3), ("tangki", 60, 2), ("kondensor", 160, 12)):
            ada = 0
            for _ in range(coba):
                ada += muat(kunci, cx + r.uniform(-a, a), cy + r.uniform(-b, b), r.randrange(4))
                if ada == batas:
                    break


def gedung(jenis, r, S=1.0, lantai=None, lebar=None, kol=None, nama=None):
    """Bangun satu gedung lengkap. Mengembalikan (induk, jari-jari denah, tinggi) dalam satuan scene."""
    siapkan(S)
    n = lantai or r.randint(*LANTAI)
    w = lebar or {"bertingkat": 34, "lengkung": 34, "kembar": 40, "podium": 38}[jenis] * r.uniform(.9, 1.08)
    G = TIPE[jenis](r, n, w)
    kol = kol or bpy.context.scene.collection
    ind = G.objek(nama or f"Gedung {jenis}", S, kol, B["rangka"][r.choice((0, 0, 1, 1, 2, 3) if jenis != "podium" else (3, 3, 0, 1))])
    isi_atap(G, ind, kol)
    if hasattr(G, "taman"):                                            # taman atap podium
        z, pa, pb, a, b = G.taman
        for _ in range(26):
            x, y = r.uniform(-pa + 3, pa - 3), r.uniform(-pb + 3, pb - 3)
            if abs(x) > a + 3.2 or abs(y) > b + 3.2:
                taruh(f"pohon{r.randrange(6)}", (x, y, z), r.uniform(0, 6.28), kol, ind, r.uniform(.45, .62))
    return ind, G.jari * S, G.puncak * S


# ================================================================ kota

def lahan(kol, nama, L, bahan):
    """L = [(x0, y0, x1, y1, z0, z1)] menjadi satu mesh balok."""
    j = Jaring()
    for x0, y0, x1, y1, z0, z1 in L:
        j.kotak(((x0 + x1) / 2, (y0 + y1) / 2, z0), (x1 - x0, y1 - y0, z1 - z0))
    o = bpy.data.objects.new(nama, j.mesh(nama, [bahan]))
    kol.objects.link(o)
    return o


def kota(r, kol):
    """Jalan protokol dengan median dan jalur bus, trotoar, blok gedung, pohon, dan lampu jalan."""
    S = 1.0
    siapkan(S)
    RAYA, TROT, GANG, PJ, DLM = 23.0, 7.0, 7.0, 104.0, 92.0            # setengah lebar jalan raya, trotoar, setengah jalan samping, ukuran blok
    langkah = PJ + 2 * GANG
    y0 = -langkah * BLOK / 2
    xs = [RAYA + (DLM + 2 * GANG) * i for i in range(BARIS + 1)]
    ujung_x, ujung_y = xs[-1] + 40, -y0 + 260
    lahan(kol, "Aspal", [(-ujung_x, -ujung_y, ujung_x, ujung_y, -.4, 0)], bahan_aspal(S))
    trotoar, cat, kuning = bahan_trotoar(S), bahan_padat("Blok | Marka putih", (.66, .66, .63), S, .7, 0.0, .5), bahan_padat("Blok | Marka kuning", (.62, .40, .05), S, .7, 0.0, .5)
    rumput = P("Blok | Rumput")
    q = rumput.derau(rumput.n("ShaderNodeTexCoord").outputs["Object"], .9, 9.0)
    rumput = rumput.selesai(Base_Color=rumput.campur(rumput.halus(q, .35, .68), (.030, .052, .012), (.090, .120, .032)), Roughness=.95)
    kerb, plaza, hijau, garis, garis2, zebra = [], [], [], [], [], []
    petak = []
    for i in range(BLOK):
        a = y0 + GANG + langkah * i
        for sg in (-1, 1):
            for b in range(BARIS):
                x0, x1 = xs[b] + (GANG if b else 0), xs[b] + DLM + (GANG if b else 0)
                x0, x1 = (x0, x1) if sg > 0 else (-x1, -x0)
                kerb.append((x0, a, x1, a + PJ, -.05, .18))
                plaza.append((x0 + (TROT if sg > 0 else 4), a + 5, x1 - (4 if sg > 0 else TROT), a + PJ - 5, .1, .205))
                petak.append((sg, b, (x0 + x1) / 2 + sg * 1.5, a + PJ / 2, x0, x1, a))
        # jalur hijau di trotoar jalan raya
        for sg in (-1, 1):
            hijau += [(sg * RAYA + (sg * 1.0 if sg > 0 else -2.6), a + 6 + 12 * k, sg * RAYA + (2.6 if sg > 0 else -1.0), a + 14 + 12 * k, .15, .24) for k in range(8)]
    # median tengah dan pemisah jalur bus
    for i in range(-1, BLOK + 1):
        a = y0 + GANG + langkah * i
        kerb.append((-2.4, a + 6, 2.4, a + PJ - 6, -.05, .22))
        hijau.append((-2.1, a + 7, 2.1, a + PJ - 7, .15, .27))
        for sg in (-1, 1):
            kerb.append((sg * 6.35 - .16, a + 8, sg * 6.35 + .16, a + PJ - 8, -.05, .16))
    Y = -y0 + 200
    y = -Y
    while y < Y:                                                       # marka putus-putus antar-lajur, garis tepi utuh
        for sg in (-1, 1):
            for x in (10.0, 13.4, 16.8, 20.0):
                garis.append((sg * x - .07, y, sg * x + .07, y + 4.5, 0, .012))
        y += 9.0
    for sg in (-1, 1):
        garis.append((sg * (RAYA - .55) - .07, -Y, sg * (RAYA - .55) + .07, Y, 0, .011))
        garis2 += [(sg * 6.75 - .07, -Y, sg * 6.75 + .07, Y, 0, .011), (sg * 2.75 - .07, -Y, sg * 2.75 + .07, Y, 0, .011)]
        for b in range(1, BARIS + 1):
            xj = sg * xs[b]
            garis2.append((xj - .06, -Y, xj + .06, Y, 0, .011))
    for i in range(BLOK + 1):                                          # jalan samping: garis tengah, garis henti, dan zebra cross
        yj = y0 + langkah * i
        for sg in (-1, 1):
            for k in range(int(ujung_x / 7)):
                x = sg * (RAYA + 3 + 7 * k)
                garis.append((min(x, x + sg * 3), yj - .06, max(x, x + sg * 3), yj + .06, 0, .012))
        for sy in (-1, 1):
            for k in range(26):
                x = -RAYA + 1.0 + 1.75 * k
                if abs(x + .4) > 2.6:
                    zebra.append((x, yj + sy * (GANG + 1.2) - 1.7, x + .75, yj + sy * (GANG + 1.2) + 1.7, 0, .013))
    for n, L, m in (("Trotoar", kerb, trotoar), ("Plaza", plaza, trotoar), ("Jalur hijau", hijau, rumput), ("Marka putih", garis, cat), ("Marka kuning", garis2, kuning), ("Zebra cross", zebra, cat)):
        lahan(kol, n, L, m)
    # gedung: keempat tipe digilir supaya tiap ruas jalan memuat semuanya
    urut, hitung = [], {}
    for i in range(math.ceil(len(petak) / 4)):
        g = list(JENIS)
        r.shuffle(g)
        urut += g
    tg = [LANTAI[0] + (LANTAI[1] - LANTAI[0]) * i / max(1, len(petak) - 1) for i in range(len(petak))]      # tinggi disebar rata dari rendah sampai tinggi
    r.shuffle(tg)
    for (sg, b, x, y, *_), jenis, t in zip(petak, urut, tg):
        ind, jari, h = gedung(jenis, r, S, round(t), None, kol, f"Gedung {jenis} {len(hitung) + 1}")
        ind.location = (x, y, .2)
        ind.rotation_euler.z = -sg * math.pi / 2 + r.uniform(-.05, .05)      # muka masuk menghadap jalan raya
        hitung[ind.name] = (round(jari), round(h))
    # pohon trotoar, palem median, dan lampu jalan
    np_ = 0
    for i in range(BLOK):
        a = y0 + GANG + langkah * i
        for sg in (-1, 1):
            for k in range(8):
                taruh(f"pohon{r.randrange(4)}", (sg * (RAYA + 1.8), a + 10 + 12 * k + r.uniform(-1, 1), .2), r.uniform(0, 6.28), kol, None, r.uniform(.80, 1.12))
                np_ += 1
            for b in range(BARIS):
                for k in range(6):                                     # sepanjang jalan samping
                    x = sg * (xs[b] + (GANG if b else 0) + 14 + 13.5 * k)
                    for yy in (a + 2.2, a + PJ - 2.2):
                        if r.random() < .82:
                            taruh(f"pohon{r.randrange(6)}", (x + r.uniform(-1.5, 1.5), yy, .18), r.uniform(0, 6.28), kol, None, r.uniform(.62, .95))
                            np_ += 1
            for k in range(4):
                taruh("lampu_jalan", (sg * (RAYA + .55), a + 4 + 32 * k, .18), sg * math.pi / 2, kol)
    for i in range(-1, BLOK + 1):
        a = y0 + GANG + langkah * i
        for k in range(9):
            taruh(f"pohon{4 + r.randrange(2)}", (r.uniform(-.4, .4), a + 11 + 10.2 * k, .24), r.uniform(0, 6.28), kol, None, r.uniform(.72, .95))
            np_ += 1
    print("GEDUNG", hitung, "| POHON", np_, flush=True)
    return ujung_x, ujung_y, max(h for _, h in hitung.values())


# ================================================================ cahaya, kabut, kamera

def cahaya(s, batas, kol):
    v = s.view_settings
    v.view_transform, v.look, v.exposure = "AgX", "AgX - Medium High Contrast", -.35
    w = bpy.data.worlds.get("Blok | Langit") or bpy.data.worlds.new("Blok | Langit")
    s.world, w.use_nodes = w, True
    t = w.node_tree
    t.nodes.clear()
    k = t.nodes.new("ShaderNodeTexSky")
    jenis = [e.identifier for e in k.bl_rna.properties["sky_type"].enum_items]
    k.sky_type = "NISHITA" if "NISHITA" in jenis else "MULTIPLE_SCATTERING"
    k.sun_elevation, k.sun_rotation, k.sun_size, k.sun_intensity = math.radians(ELEVASI), math.radians(ARAH), math.radians(.9), .9
    k.air_density, k.ozone_density = 1.35, 1.6
    setattr(k, "dust_density" if hasattr(k, "dust_density") else "aerosol_density", 2.4)
    b, o = t.nodes.new("ShaderNodeBackground"), t.nodes.new("ShaderNodeOutputWorld")
    b.inputs[1].default_value = .22
    t.links.new(k.outputs[0], b.inputs[0])
    t.links.new(b.outputs[0], o.inputs[0])
    # kabut tipis yang menipis ke atas
    p = P("Blok | Kabut")
    z = p.pisah(p.n("ShaderNodeNewGeometry").outputs["Position"])[2]
    f = p.n("ShaderNodeVolumePrincipled", {"Color": (.92, .90, .87, 1), "Anisotropy": .6, "Density": p.halus(z, 0.0, 420.0, KABUT, 0.0)})
    x = p.n("ShaderNodeOutputMaterial")
    p.t.links.new(f.outputs[0], x.inputs["Volume"])
    j = Jaring()
    j.kotak((0, 0, -1), (2 * batas[0] + 500, 2 * batas[1] + 500, 421))
    o = bpy.data.objects.new("Kabut kota", j.mesh("Kabut kota", [p.m]))
    o.display_type, o.hide_select = "WIRE", True
    kol.objects.link(o)


def kamera(s, kol, tinggi):
    d = bpy.data.cameras.new("Blok | Kamera")
    d.lens, d.clip_end = 24, 6000
    d.dof.use_dof, d.dof.focus_distance, d.dof.aperture_fstop = True, 170, 2.8
    o = bpy.data.objects.new("Blok | Kamera", d)
    kol.objects.link(o)
    o.location = (-13.5, -(BLOK * 59 + 62), 17)
    o.rotation_euler = (V((6, 40, 62)) - o.location).to_track_quat("-Z", "Y").to_euler()
    s.camera = o


def cycles(s):
    s.render.engine = "CYCLES"
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.use_denoising = 128, True, .02, True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces = 8, 3, 4, 4, 1
    c.volume_step_rate, c.volume_max_steps, c.sample_clamp_indirect = 2.0, 128, 8.0
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = 1920, 1080


def utama():
    s = bpy.context.scene
    kol = bpy.data.collections.get(KOLEKSI)
    if kol:
        bpy.data.batch_remove(list(kol.objects))
    else:
        kol = bpy.data.collections.new(KOLEKSI)
        s.collection.children.link(kol)
    for m in [m for m in bpy.data.meshes if m.users == 0]:
        bpy.data.meshes.remove(m)
    B.clear()
    x, y, h = kota(random.Random(BENIH), kol)
    cahaya(s, (x, y), kol)
    kamera(s, kol, h)
    cycles(s)
    print("BLOK JAKARTA selesai:", len(kol.objects), "objek", flush=True)


if __name__ == "__main__":
    utama()
