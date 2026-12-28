"""Suasana stadion GBK untuk Tennis Indoor Senayan: atap dan plaza PBR, lampu sorot hangat, lampu langit, pepohonan, kabut. Blender 4.2 - 5.x, Cycles.

CARA PAKAI: buka scene yang berisi model stadion, lalu Scripting > Open > Run Script. Nama objek atau koleksi stadion ada di STADION.
Bagian atap dan plaza dikenali dari nama objeknya; bila stadion hanya satu mesh, atap dikenali dari arah bidangnya.
Tidak memulai render. Aman dijalankan ulang: isi koleksi "KIC | Suasana GBK" diganti.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector as V

STADION = ("Tennis_Indoor_Senayan", "Tennis Indoor Senayan", "Tennis Indoor")
ATAP = ("atap membran", "atap", "roof", "membran")
PLAZA = ("plaza", "trotoar", "lantai", "floor", "ground")
METER = None                # satuan scene per meter; None = dihitung dari lebar atap 66 m
LAMPU_PILAR = 40            # jumlah spot di kaki bangunan
WATT_PILAR = 16000.0        # daya tiap spot pada skala meter
WATT_LANGIT = 6.0e6         # daya tiap lampu sorot langit pada skala meter
SUHU = 3200                 # Kelvin
KABUT = .0020               # kerapatan volume di sekitar stadion, per meter
BASAH = .42                 # bagian lantai yang tergenang tipis
POHON = 64
TIANG = 26
MATAHARI = None             # (elevasi awal, akhir) derajat untuk shot stadion; None = langit tidak diubah
BEBAS = []                  # [(x, y, jari)] tempat yang tidak boleh ditanami, misalnya di depan kamera
FSTOP = 2.8
NAMA = "KIC | Suasana GBK"
BENIH = 12


def atur(**kw):
    globals().update(kw)


def cari(nama):
    for n in nama:
        o = bpy.data.objects.get(n) or bpy.data.collections.get(n)
        if o:
            return o
    raise RuntimeError("Stadion tidak ditemukan. Isi STADION di atas skrip: " + ", ".join(nama))


def keluarga(o):
    return [x for x in (o.all_objects if isinstance(o, bpy.types.Collection) else (o, *o.children_recursive)) if x.type == "MESH"]


class P:
    """Pembuat simpul bahan."""

    def __init__(self, nama):
        self.m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()

    def n(self, jenis, masuk=None, **atur_):
        x = self.t.nodes.new(jenis)
        k = len(self.t.nodes)
        x.location = (200 * (k % 12), -280 * (k // 12))
        for a, b in atur_.items():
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

    def meter(self, S, arah=(1, 1, 1)):
        """Posisi dunia dalam meter, bisa diregangkan per sumbu."""
        g = self.n("ShaderNodeNewGeometry").outputs["Position"]
        return self.n("ShaderNodeVectorMath", {0: g, 1: tuple(k / S for k in arah)}, operation="MULTIPLY").outputs[0]

    def selesai(self, **masuk):
        b = self.n("ShaderNodeBsdfPrincipled", {k.replace("_", " "): v for k, v in masuk.items()})
        self.n("ShaderNodeOutputMaterial", {0: b.outputs[0]})
        return self.m


# ================================================================ 1. bahan

def bahan_atap(S):
    """Membran putih: roughness 0,25-0,45 dari derau, jelaga di lekukan lewat AO, dan bekas aliran hujan."""
    p = P("GBK | Atap putih")
    pos = p.meter(S)
    kasar = p.halus(p.derau(pos, .55, 9.0), .30, .70, .25, .45)
    ao = p.n("ShaderNodeAmbientOcclusion", {"Distance": 1.6 * S}, samples=6).outputs["AO"]
    lekuk = p.halus(ao, .45, .98, .75, 0.0)
    bercak = p.h("MULTIPLY", p.halus(p.derau(pos, .16, 10.0, .68), .50, .72), .38)
    alir = p.h("MULTIPLY", p.halus(p.derau(p.meter(S, (1.6, .10, .10)), 1.0, 5.0), .54, .74), .30)
    kotor = p.h("MAXIMUM", lekuk, p.h("MAXIMUM", bercak, alir))
    c = p.campur(p.derau(pos, .05, 3.0), (.76, .765, .75), (.84, .835, .81))
    c = p.campur(kotor, c, (.30, .275, .235))
    garis = p.h("ABSOLUTE", p.h("SUBTRACT", p.h("FRACT", p.h("MULTIPLY", p.n("ShaderNodeSeparateXYZ", {0: p.n("ShaderNodeTexCoord").outputs["Object"]}).outputs[0], 1 / 1.1)), .5))
    lipit = p.halus(garis, .46, .50)                                # sambungan lembar membran tiap 1,1 m
    c = p.campur(p.h("MULTIPLY", lipit, .35), c, (.42, .41, .39))
    b = p.n("ShaderNodeBump", {"Strength": .35, "Distance": .03 * S, "Height": p.h("ADD", p.h("MULTIPLY", p.derau(pos, 1.7, 7.0), .5), lipit)})
    return p.selesai(Base_Color=c, Roughness=p.h("ADD", kasar, p.h("MULTIPLY", kotor, .18)), Normal=b.outputs[0], Coat_Weight=.10, Coat_Roughness=.22)


def bahan_plaza(S):
    """Batu andesit bersusun. Genangan tipis dari Noise + ColorRamp: gelap, licin, dan permukaannya rata."""
    p = P("GBK | Plaza basah")
    pos = p.meter(S)
    b = p.n("ShaderNodeTexBrick", {"Vector": pos, "Scale": 1.0, "Mortar Size": .010, "Brick Width": 1.2, "Row Height": .6, "Color1": (.155, .150, .142, 1), "Color2": (.225, .218, .205, 1), "Mortar": (.045, .042, .038, 1)})
    c = p.campur(1.0, b.outputs[0], p.campur(p.derau(pos, .35, 9.0), (.72, .71, .70), (1.12, 1.10, 1.06)), "MULTIPLY")
    r = p.n("ShaderNodeValToRGB", {0: p.derau(pos, .085, 7.0, .56)})
    r.color_ramp.interpolation = "EASE"
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .60 - .36 * BASAH, .69 - .36 * BASAH + .02
    basah = r.outputs[0]                                             # 0 kering, 1 tergenang
    lembap = p.halus(basah, 0.0, .5)
    ao = p.halus(p.n("ShaderNodeAmbientOcclusion", {"Distance": 1.2 * S}, samples=4).outputs["AO"], .35, .95, .7, 0.0)
    c = p.campur(ao, c, (.050, .044, .036))
    c = p.campur(1.0, c, p.campur(lembap, (1.0, 1.0, 1.0), (.42, .43, .45)), "MULTIPLY")
    kering = p.halus(p.derau(pos, 2.4, 6.0), .3, .7, .52, .80)
    kasar = p.h("ADD", p.h("MULTIPLY", kering, p.h("SUBTRACT", 1.0, lembap)), p.h("MULTIPLY", p.h("ADD", .035, p.h("MULTIPLY", p.derau(pos, .8), .06)), lembap))
    tinggi = p.h("MULTIPLY", p.h("SUBTRACT", p.h("MULTIPLY", p.derau(pos, 9.0, 8.0), .5), b.outputs["Fac"]), p.h("SUBTRACT", 1.0, p.h("MULTIPLY", basah, .97)))
    n = p.n("ShaderNodeBump", {"Strength": .5, "Distance": .012 * S, "Height": tinggi})
    return p.selesai(Base_Color=c, Roughness=kasar, IOR=1.40, Normal=n.outputs[0], Coat_Weight=p.h("MULTIPLY", basah, .85), Coat_Roughness=.03, Coat_IOR=1.33)


def pasang_bahan(L, S):
    """Bagian atap dan plaza dari nama objek; bila hanya satu mesh, dari arah dan tinggi bidangnya."""
    atap, plaza = bahan_atap(S), bahan_plaza(S)
    pilih = lambda kata: next((q for q in ([o for o in L if k in o.name.lower()] for k in kata) if q), [])
    A, Z = pilih(ATAP), pilih(PLAZA)
    if len(L) == 1 or not A:
        for o in L:
            m = o.data
            N = o.matrix_world.to_3x3().inverted().transposed()
            z = [(o.matrix_world @ f.center).z for f in m.polygons]
            a, b = min(z), max(z)
            for x in (atap, plaza):
                if x.name not in m.materials:
                    m.materials.append(x)
            ia, ip = m.materials.find(atap.name), m.materials.find(plaza.name)
            for f, h in zip(m.polygons, z):
                if (N @ f.normal).normalized().z > .35:
                    if h > a + .70 * (b - a):
                        f.material_index = ia
                    elif h < a + .06 * (b - a):
                        f.material_index = ip
        return "dari arah bidang"
    for G, m in ((A, atap), (Z, plaza)):
        for o in G:
            o.data.materials.clear()
            o.data.materials.append(m)
            o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
    return [o.name for o in A], [o.name for o in Z]


# ================================================================ alat bentuk

class Jaring:
    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def tambah(self, v, f, m):
        k = len(self.v)
        self.v += [tuple(p) for p in v]
        self.f += [tuple(i + k for i in q) for q in f]
        self.m += [m] * len(f)

    def pipa(self, titik, jari, m=0, n=7):
        T = [V(p) for p in titik]
        r = jari if isinstance(jari, (list, tuple)) else [jari] * len(T)
        v = []
        for i, p in enumerate(T):
            q = (T[min(len(T) - 1, i + 1)] - T[max(0, i - 1)]).to_track_quat("Z", "Y")
            v += [p + q @ V((r[i] * math.cos(2 * math.pi * k / n), r[i] * math.sin(2 * math.pi * k / n), 0)) for k in range(n)]
        e = (len(T) - 1) * n
        self.tambah(v, [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(T) - 1) for k in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(e, e + n))], m)

    def helai(self, p, u, w, a, b, m):
        self.tambah([p - u * a - w * b, p + u * a - w * b, p + u * a * .65 + w * b, p - u * a * .65 + w * b], [(0, 1, 2, 3)], m)

    def mesh(self, nama, bahan):
        me = bpy.data.meshes.get(nama)
        if me:
            bpy.data.meshes.remove(me)
        me = bpy.data.meshes.new(nama)
        me.from_pydata(self.v, [], self.f)
        for b in bahan:
            me.materials.append(b)
        me.polygons.foreach_set("material_index", self.m)
        return me


def pohon(i, kulit, daun):
    """Trembesi bertajuk payung (0-2) dan palem raja (3-4), dalam meter."""
    r, j = random.Random(300 + i), Jaring()
    if i < 3:
        t = r.uniform(3.4, 4.6)
        d = V((r.uniform(-.4, .4), r.uniform(-.4, .4), t))
        j.pipa([(0, 0, -.6), d * .5 + V((r.uniform(-.2, .2), 0, 0)), d], [.36, .25, .22], 0, 9)
        n = r.randint(6, 8)
        for k in range(n):
            a = 2 * math.pi * k / n + r.uniform(-.3, .3)
            u, L = V((math.cos(a), math.sin(a), 0)), r.uniform(2.6, 4.6)
            e = d + u * L + V((0, 0, r.uniform(1.6, 3.0)))
            j.pipa([d, d + u * L * .45 + V((0, 0, 1.3)), e], [.16, .09, .035], 0, 6)
            for _ in range(3):
                c, R = e + V((r.uniform(-1.5, 1.5), r.uniform(-1.5, 1.5), r.uniform(-.3, .8))), r.uniform(1.1, 1.9)
                for _ in range(110):
                    q = V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * R * r.random() ** .4
                    q.z *= .5
                    nr = (q + V((r.gauss(0, .5), r.gauss(0, .5), .9))).normalized()
                    w = nr.cross(V((r.gauss(0, 1), r.gauss(0, 1), .1))).normalized()
                    j.helai(c + q, w, nr.cross(w), r.uniform(.10, .17), r.uniform(.17, .30), 1)
    else:
        t, g = r.uniform(8.5, 11.5), r.uniform(-.5, .5)
        j.pipa([(0, 0, -.6), (g * .15, 0, t * .3), (g * .5, 0, t * .7), (g, 0, t)], [.28, .22, .19, .15], 0, 12)
        j.pipa([(g, 0, t), (g, 0, t + 1.2)], [.16, .10], 1, 10)
        for k in range(18):
            a, e, L = 2.4 * k, r.uniform(.05, 1.0), r.uniform(2.7, 3.5)
            u = V((math.cos(a), math.sin(a), 0))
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
                    j.helai(p + w * pj * .5, (u + V((0, 0, .3 * sg))).normalized(), w, .030, pj * .5, 1)
    return j.mesh(f"GBK pohon {i}", [kulit, daun])


def tiang(logam, nyala):
    j = Jaring()
    j.pipa([(0, 0, -.4), (0, 0, .5), (0, 0, .55), (0, 0, 5.4)], [.13, .13, .07, .05], 0, 10)
    for sg in (-1, 1):
        j.pipa([(0, 0, 5.1), (sg * .35, 0, 5.45), (sg * .85, 0, 5.5)], [.035, .03, .025], 0, 8)
        j.pipa([(sg * .85, 0, 5.55), (sg * .85, 0, 5.46)], [.05, .20], 0, 14)
        j.pipa([(sg * .85, 0, 5.45), (sg * .85, 0, 5.33), (sg * .85, 0, 5.24)], [.15, .15, .07], 1, 14)
    return j.mesh("GBK tiang lampu", [logam, nyala])


def rumah_lampu(logam, kaca):
    """Badan lampu sorot kecil di lantai, menghadap +Z lokal."""
    j = Jaring()
    j.pipa([(0, 0, -.25), (0, 0, .16)], [.15, .19], 0, 16)
    j.pipa([(0, 0, .13), (0, 0, .15)], [.165, .165], 1, 16)
    j.pipa([(0, 0, .16), (0, 0, .18)], [.20, .20], 0, 16)
    return j.mesh("GBK rumah lampu", [logam, kaca])


# ================================================================ susunan

def tempat(L, stadion):
    """Denah stadion: pusat, sumbu, setengah ukuran atap, puncak, lantai plaza, dan setengah ukuran plaza."""
    pilih = lambda kata: next((q for q in ([o for o in L if k in o.name.lower()] for k in kata) if q), [])
    at = max(pilih(ATAP) or L, key=lambda o: o.dimensions.x * o.dimensions.y)
    putar = at.matrix_world.to_quaternion().to_matrix()
    balik = putar.transposed()
    B = [balik @ (at.matrix_world @ V(b)) for b in at.bound_box]
    lo, hi = V([min(b[i] for b in B) for i in range(3)]), V([max(b[i] for b in B) for i in range(3)])
    c = (lo + hi) / 2
    a, b = (hi.x - lo.x) / 2, (hi.y - lo.y) / 2
    pl = pilih(PLAZA)
    if pl:
        Q = [balik @ (o.matrix_world @ V(k)) for o in pl for k in o.bound_box]
        z = max(q.z for q in Q)
        pa, pb = max(abs(q.x - c.x) for q in Q), max(abs(q.y - c.y) for q in Q)
    else:
        z = min((o.matrix_world @ V(k)).z for o in L for k in o.bound_box)
        pa, pb = a * 1.75, b * 1.78
    pusat = putar @ V((c.x, c.y, 0))
    return dict(pusat=V((pusat.x, pusat.y, 0)), putar=putar, a=a, b=b, puncak=hi.z, z=z, pa=pa, pb=pb, ada_plaza=bool(pl))


def keliling(a, b, r, n, geser=0.0):
    """n titik berjarak sama di persegi bersudut bulat, dengan normal ke luar (ruang lokal stadion)."""
    T = []
    for cx, cy, t in ((a - r, -b + r, -90), (a - r, b - r, 0), (-a + r, b - r, 90), (-a + r, -b + r, 180)):
        T += [(V((cx + r * math.cos(math.radians(t + 9 * i)), cy + r * math.sin(math.radians(t + 9 * i)), 0)), V((math.cos(math.radians(t + 9 * i)), math.sin(math.radians(t + 9 * i)), 0))) for i in range(11)]
    P_ = [(T[i][0] - T[(i + 1) % len(T)][0]).length for i in range(len(T))]
    out = []
    for k in range(n):
        s = sum(P_) * ((k + geser) / n % 1)
        for i, q in enumerate(P_):
            if s <= q and q > 1e-9:
                (p, u), (w, x) = T[i], T[(i + 1) % len(T)]
                out.append((p.lerp(w, s / q), u.lerp(x, s / q).normalized()))
                break
            s -= q
    return out


def lampu(kol, nama, loc, arah, watt, warna, sudut, lembut, jari):
    d = bpy.data.lights.new(nama, "SPOT")
    d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = watt, warna, math.radians(sudut), lembut, jari
    o = bpy.data.objects.new(nama, d)
    kol.objects.link(o)
    o.location, o.rotation_mode = loc, "QUATERNION"
    o.rotation_quaternion = V(arah).to_track_quat("-Z", "Y")
    return o


def kelvin(k):
    """Warna lampu dari suhu (pendekatan Planck, dinormalkan ke merah = 1, ruang linear)."""
    t = k / 100
    g = (99.47 * math.log(t) - 161.12) if t <= 66 else 288.12 * (t - 60) ** -.0755
    b = 0 if t <= 19 else (138.52 * math.log(t - 10) - 305.04) if t < 66 else 255
    return tuple((max(0, min(255, x)) / 255) ** 2.2 for x in (255, g, b))


def suasana():
    s = bpy.context.scene
    kol = bpy.data.collections.get(NAMA)
    if kol:
        L = [o.data for o in kol.objects if o.type == "LIGHT"]
        bpy.data.batch_remove(list(kol.objects))
        bpy.data.batch_remove(L)
    else:
        kol = bpy.data.collections.new(NAMA)
        s.collection.children.link(kol)
    bpy.context.view_layer.update()
    st = cari(STADION)
    L = keluarga(st)
    T = tempat(L, st)
    S = METER or 2 * min(T["a"], T["b"]) / 66
    r = random.Random(BENIH)
    dunia = lambda p, z=0.0: T["pusat"] + T["putar"] @ V((p[0], p[1], 0)) + V((0, 0, T["z"] + z))
    if not T["ada_plaza"]:
        j = Jaring()
        K = [dunia(p) for p, _ in keliling(T["pa"], T["pb"], .4 * T["pa"], 72)]
        j.tambah(K + [p - V((0, 0, .4 * S)) for p in K], [tuple(range(72))] + [(i, 72 + i, 72 + (i + 1) % 72, (i + 1) % 72) for i in range(72)], 0)
        o = bpy.data.objects.new("GBK plaza", j.mesh("GBK plaza", [bahan_plaza(S)]))
        kol.objects.link(o)
        L.append(o)
    print("BAHAN", pasang_bahan([o for o in L if o.name != "GBK plaza"], S))

    def bahan(nama, rona, kasar=.5, logam=0.0, kuat=0.0):
        return P(nama).selesai(Base_Color=rona, Roughness=kasar, Metallic=logam, Emission_Color=rona, Emission_Strength=kuat)
    hangat = kelvin(SUHU)
    gelap, nyala, kulit = bahan("GBK | Logam gelap", (.035, .037, .042), .4, .8), bahan("GBK | Bohlam", hangat, .4, 0, 26.0), bahan("GBK | Kulit pohon", (.10, .078, .058), .92)
    daun = []
    for nama, muda, tua in (("GBK | Daun trembesi", (.060, .110, .018), (.014, .036, .008)), ("GBK | Daun palem", (.070, .110, .026), (.020, .048, .010))):
        p = P(nama)
        c = p.campur(p.n("ShaderNodeNewGeometry").outputs["Random Per Island"], tua, muda)
        x = p.n("ShaderNodeMixShader", {0: .32, 1: p.n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .48}).outputs[0], 2: p.n("ShaderNodeBsdfTranslucent", {0: c}).outputs[0]})
        p.n("ShaderNodeOutputMaterial", {0: x.outputs[0]})
        daun.append(p.m)
    # 2a. sorot hangat dari kaki pilar ke atas
    rumah = rumah_lampu(gelap, nyala)
    sudut = .41 * T["a"]
    for i, (p, n) in enumerate(keliling(T["a"] + 3.0 * S, T["b"] + 3.0 * S, sudut + 3.0 * S, LAMPU_PILAR, .5)):
        a = (T["putar"] @ (-n * .20) + V((0, 0, 1))).normalized()
        w = dunia(p, .95 * S)
        lampu(kol, f"Sorot pilar {i + 1}", w + a * .22 * S, a, WATT_PILAR * S * S, hangat, 52, .85, .10 * S)
        o = bpy.data.objects.new("Rumah lampu", rumah)
        kol.objects.link(o)
        o.location, o.scale, o.rotation_mode = w, (S,) * 3, "QUATERNION"
        o.rotation_quaternion = a.to_track_quat("Z", "Y")
    # 2b. empat lampu sorot langit di sudut plaza, condong keluar supaya tidak menembak burung di atap
    besar = rumah_lampu(gelap, bahan("GBK | Lensa sorot", (.85, .92, 1.0), .3, 0, 60.0))
    besar.name = "GBK lampu langit"
    for i, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        w = dunia((x * T["pa"] * .80, y * T["pb"] * .80), .9 * S)
        for _ in range(30):                                          # digeser melingkar bila berdiri di bidang pandang kamera
            if all(math.hypot(w.x - p, w.y - q) > r_ + 8 * S for p, q, r_ in BEBAS):
                break
            w = T["pusat"] + Matrix.Rotation(math.radians(9), 3, "Z") @ (w - T["pusat"])
        keluar = T["putar"].transposed() @ (w - T["pusat"])
        x, y = math.copysign(1, keluar.x), math.copysign(1, keluar.y)
        a = (T["putar"] @ V((x * r.uniform(.30, .42), y * r.uniform(.20, .38), 0)) + V((0, 0, 1))).normalized()
        q = lampu(kol, f"Sorot langit {i + 1}", w + a * 1.2 * S, a, WATT_LANGIT * S * S, (.80, .89, 1.0), 3.2, .35, .55 * S)
        o = bpy.data.objects.new("Rumah sorot langit", besar)
        kol.objects.link(o)
        o.location, o.scale, o.rotation_mode = w, (5.5 * S,) * 3, "QUATERNION"
        o.rotation_quaternion = a.to_track_quat("Z", "Y")
        q.rotation_mode = "XYZ"                                      # ayunan pelan, beda irama tiap lampu
        e = q.rotation_quaternion.to_euler()
        for k in (0, 1):
            d = q.driver_add("rotation_euler", k).driver
            d.type, d.expression = "SCRIPTED", f"{e[k]:.5f} + {.050:.3f} * sin(frame * {.013 + .003 * i:.4f} + {1.7 * i + k:.2f})"
        q.rotation_euler.z = e.z
        # bayangan kerucut tidak perlu dihitung untuk badan lampunya sendiri
        o.visible_shadow = False
    # 3. pepohonan dan tiang lampu di tepi plaza
    M = [pohon(i, kulit, daun[i > 2]) for i in range(5)]
    tg, isi = tiang(gelap, nyala), []
    kosong = lambda w, jr: all(math.hypot(w.x - x, w.y - y) > jr + q for x, y, q in (*BEBAS, *isi))
    for i, (p, n) in enumerate(keliling(T["pa"] - 3.0 * S, T["pb"] - 3.0 * S, .72 * T["pa"], TIANG)):
        w = dunia(p)
        if kosong(w, .5 * S):
            o = bpy.data.objects.new("Tiang lampu", tg)
            kol.objects.link(o)
            o.location, o.scale, o.rotation_euler.z = w, (S,) * 3, math.atan2((T["putar"] @ n).y, (T["putar"] @ n).x)
            isi.append((w.x, w.y, 1.3 * S))
    nt = len(isi)
    for i, (p, n) in enumerate(keliling(T["pa"] - 4.5 * S, T["pb"] - 4.5 * S, .72 * T["pa"], POHON, .3)):
        for _ in range(4):
            q = p - n * r.uniform(0, 5.0) * S + V((r.uniform(-1.2, 1.2), r.uniform(-1.2, 1.2), 0)) * S
            w = dunia(q)
            if abs(q.x) < 15 * S and q.y < 0:                        # jalan masuk dibiarkan terbuka
                break
            if kosong(w, 1.9 * S):
                o = bpy.data.objects.new("Pohon plaza", M[r.choice((0, 1, 2, 3, 3, 4))])
                kol.objects.link(o)
                o.location, o.rotation_euler.z, o.scale = w, r.uniform(0, 6.28), (S * r.uniform(.75, 1.1),) * 3
                isi.append((w.x, w.y, 1.9 * S))
                break
    print("LAMPU", LAMPU_PILAR, "+ 4 | TIANG", nt, "| POHON", len(isi) - nt)
    # 4. udara tipis di sekitar stadion, menipis ke tepi dan ke atas supaya batasnya tidak terlihat
    p = P("GBK | Udara")
    R, H = 3.6 * T["a"], 9.0 * T["a"]
    g = p.n("ShaderNodeVectorMath", {0: p.n("ShaderNodeNewGeometry").outputs["Position"], 1: (T["pusat"].x, T["pusat"].y, T["z"])}, operation="SUBTRACT").outputs[0]
    x = p.n("ShaderNodeSeparateXYZ", {0: g}).outputs
    jr = p.h("SQRT", p.h("ADD", p.h("MULTIPLY", x[0], x[0]), p.h("MULTIPLY", x[1], x[1])))
    d = p.h("MULTIPLY", p.halus(jr, .45 * R, R, 1.0, 0.0), p.halus(x[2], 0.0, H, 1.0, 0.0))
    d = p.h("MULTIPLY", d, p.halus(p.derau(p.n("ShaderNodeVectorMath", {0: g, 1: (1 / S, 1 / S, 2 / S)}, operation="MULTIPLY").outputs[0], .035, 4.0), .25, .75, .65, 1.35))
    v = p.n("ShaderNodeVolumeScatter", {"Color": (.93, .94, .96, 1), "Density": p.h("MULTIPLY", d, KABUT / S), "Anisotropy": .55})
    o = p.n("ShaderNodeOutputMaterial")
    p.t.links.new(v.outputs[0], o.inputs["Volume"])
    j = Jaring()
    K = [(R * math.cos(2 * math.pi * i / 32), R * math.sin(2 * math.pi * i / 32)) for i in range(32)]
    j.tambah([T["pusat"] + V((a, b, z)) for z in (T["z"] - .3 * S, T["z"] + H) for a, b in K], [tuple(range(31, -1, -1)), tuple(range(32, 64))] + [(i, (i + 1) % 32, 32 + (i + 1) % 32, 32 + i) for i in range(32)], 0)
    o = bpy.data.objects.new("GBK udara", j.mesh("GBK udara", [p.m]))
    kol.objects.link(o)
    o.display_type = "WIRE"
    return T, S, kol


def langit(s, F0=None, F1=None):
    """Matahari turun dari jam emas ke jam biru selama shot stadion. Sebelum F0 langit tidak berubah."""
    if not MATAHARI or not s.world or not s.world.use_nodes:
        return
    t = s.world.node_tree
    k = next((n for n in t.nodes if n.type == "TEX_SKY"), None)
    if not k:
        return
    a, b = F0 or s.frame_start, F1 or s.frame_end
    j = f'nodes["{k.name}"].sun_elevation'
    lama = k.get("kic_elevasi") or k.sun_elevation
    k["kic_elevasi"] = lama
    t.animation_data_clear()
    for f, x in ((a - 1, lama), (a, math.radians(MATAHARI[0])), (b, math.radians(MATAHARI[1]))) if a > s.frame_start else ((a, math.radians(MATAHARI[0])), (b, math.radians(MATAHARI[1]))):
        k.sun_elevation = x
        t.keyframe_insert(j, frame=f)


def akhir(s, compositor=True):
    s.render.engine = "CYCLES"
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    s.cycles.use_light_tree = True
    s.cycles.volume_bounces = max(1, s.cycles.volume_bounces)
    for c in {m.camera for m in s.timeline_markers if m.camera} | ({s.camera} if s.camera else set()):
        d = c.data.dof
        d.use_dof = True
        if not d.focus_object and not c.data.animation_data:
            d.focus_distance = max(.1, (tempat(keluarga(cari(STADION)), None)["pusat"] - c.matrix_world.translation).length)
        if not c.data.animation_data:
            d.aperture_fstop = FSTOP / max(.01, METER or min(1.0, tempat(keluarga(cari(STADION)), None)["a"] / 33))        # f-stop mengikuti skala scene
    if not compositor:
        return
    if hasattr(s, "node_tree"):
        s.use_nodes = True
        t = s.node_tree
        if any(n.type == "GLARE" for n in t.nodes):                  # compositor yang sudah berisi glare dipertahankan
            return
        t.nodes.clear()
        keluar = t.nodes.new("CompositorNodeComposite")
    else:
        if s.compositing_node_group and any(n.type == "GLARE" for n in s.compositing_node_group.nodes):
            return
        t = bpy.data.node_groups.get("KIC | Compositor") or bpy.data.node_groups.new("KIC | Compositor", "CompositorNodeTree")
        t.nodes.clear()
        if not len(t.interface.items_tree):
            t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        s.compositing_node_group, keluar = t, t.nodes.new("NodeGroupOutput")
    r, g = t.nodes.new("CompositorNodeRLayers"), t.nodes.new("CompositorNodeGlare")
    if g.inputs.get("Threshold"):
        try:
            g.glare_type = "FOG_GLOW"
        except (AttributeError, TypeError):
            g.inputs["Type"].default_value = "Fog Glow"
        for k, v in (("Threshold", 1.2), ("Size", .6), ("Strength", .5)):
            if g.inputs.get(k):
                g.inputs[k].default_value = v
    else:
        g.glare_type, g.threshold, g.size, g.mix = "FOG_GLOW", 1.2, 8, -.55
    t.links.new(r.outputs["Image"], g.inputs["Image"])
    t.links.new(g.outputs[0], keluar.inputs[0])


def utama():
    s = bpy.context.scene
    T, S, kol = suasana()
    f = next((m.frame for m in s.timeline_markers if m.name == "Shot Stadion"), None)
    langit(s, f)
    akhir(s)
    print("SUASANA GBK selesai:", len(kol.objects), "objek, 1 m =", round(S, 3), "satuan")


if __name__ == "__main__":
    utama()
