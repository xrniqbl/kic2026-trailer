"""Look sinematik Garuda bertengger: bahan, cahaya senja dari belakang, kabut emas, bara, kamera, dan compositor. Blender 4.2 - 5.x, Cycles.

CARA PAKAI: buka scene, pindah ke frame saat burung sudah bertengger, lalu Scripting > Open > berkas ini > Run Script.
Tidak memulai render, bentuk model dan animasi tidak diubah, dan aman dijalankan ulang.

NAMA DI FILE ANDA BERBEDA?
  Burung dan stadion : tambahkan nama objeknya di BURUNG dan STADION (tulis persis seperti di Outliner).
  Mata, paruh, dll.  : BAGIAN mencari potongan kata di nama material, lalu di nama objek mesh.
                       Contoh: mata Anda bernama "Ball_01" -> tambahkan "ball_01" ke daftar "mata".
                       Yang tidak dikenali dianggap bulu. Hasil pengenalan dicetak di konsol (baris "BAHAN").

TERLALU TERANG / GELAP?
  seluruh gambar     EKSPOSUR   -0.3 lebih gelap, +0.3 lebih terang
  cahaya matahari    MATAHARI   kekuatan rim light emas
  langit, bayangan   LANGIT     naikkan bila sisi depan burung terlalu gelap
  wajah dan mahkota  FILL       lampu lembut dari depan-atas; 0 = mati
  kabut kota         HAZE       naikkan = kota makin pudar
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

BURUNG = ("Hero_Garuda", "Hero_Bird", "Garuda")
STADION = ("Tennis_Indoor_Senayan", "Tennis Indoor Senayan", "Tennis Indoor")
BAGIAN = {                                        # urutan penting: yang pertama cocok dipakai
    "mata": ("iris", "mata", "eye", "pupil"),
    "tanduk": ("paruh", "beak", "cakar", "claw", "talon", "kuku"),
    "emas": ("mahkota", "crown", "ornamen", "perunggu", "bronze", "emas", "gold"),
    "kulit": ("kulit", "skin", "kaki", "leg"),
    "bulu": ("bulu", "feather", "sayap", "wing", "ekor", "tail"),
}
METER = None                 # satuan scene per meter; None = dihitung dari lebar atap 66 m
FRAME = None                 # frame yang dipakai menata kamera; None = frame sekarang

EKSPOSUR = 0.0
MATAHARI = 0.55              # kekuatan cakram matahari
LANGIT = 0.30
FILL = 1.0
ELEVASI = 10.0               # derajat, 8-12
SUDUT_MATAHARI = 13.0        # matahari digeser dari garis kamera-burung; + = ke kanan gambar
HAZE = 0.0012                # per meter
ANISOTROPI = 0.65
HAZE_LAMA = ("KIC | Kabut", "GBK udara", "Kabut kota", "Atmosfer")      # volume lama disembunyikan supaya kabut tidak dobel

LENSA = 32.0                 # mm, 28-35
SUDUT_KAMERA = None          # kamera digeser dari lurus depan wajah, derajat; None = dicari supaya LANDMARK terlihat di samping burung
LANDMARK = ("LOC_Monas", "Monas")
ISI = 0.80                   # bagian bingkai yang diisi burung
FSTOP = 2.8
BLUR_LATAR = 5.0             # blur kota dalam piksel pada lebar 1920. None = murni FSTOP (nyaris tajam, karena burungnya sebesar gedung)
SHUTTER = 0.5
BARA = 90                    # jumlah bara; 0 = mati
SAMPEL = 256
NAMA = "KIC | Look Garuda"

LAMA = bpy.app.version < (5, 0, 0)


# ================================================================ alat

def cari(nama, wajib=True):
    for n in nama:
        o = bpy.data.objects.get(n) or bpy.data.collections.get(n)
        if o:
            return o
    if wajib:
        raise RuntimeError("Objek tidak ditemukan. Isi daftar nama di atas skrip: " + ", ".join(nama))


def keluarga(o):
    L = o.all_objects if isinstance(o, bpy.types.Collection) else (o, *o.children_recursive)
    return [x for x in L if x.type == "MESH"]


def titik(o):
    """Titik mesh setelah rangka, di ruang dunia."""
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    q = np.empty(len(m.vertices) * 3, "f4")
    m.vertices.foreach_get("co", q)
    M = np.array(e.matrix_world)
    e.to_mesh_clear()
    return q.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def baru(nama, data=None):
    k = bpy.data.collections.get(NAMA)
    if not k:
        k = bpy.data.collections.new(NAMA)
        bpy.context.scene.collection.children.link(k)
    o = bpy.data.objects.new(nama, data)
    k.objects.link(o)
    return o


class P:
    """Pembuat simpul bahan."""

    def __init__(self, pohon):
        self.t = pohon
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

    def atribut(self, nama, keluar="Fac"):
        return self.n("ShaderNodeAttribute", attribute_name=nama).outputs[keluar]

    def objek(self, regang=(1, 1, 1)):
        o = self.n("ShaderNodeTexCoord").outputs["Object"]
        return self.n("ShaderNodeVectorMath", {0: o, 1: regang}, operation="MULTIPLY").outputs[0]

    def ao(self, jarak):
        return self.n("ShaderNodeAmbientOcclusion", {"Distance": jarak}, samples=6).outputs["AO"]

    def bump(self, tinggi, kuat, jarak):
        return self.n("ShaderNodeBump", {"Strength": kuat, "Distance": jarak, "Height": tinggi}).outputs[0]

    def selesai(self, **masuk):
        b = self.n("ShaderNodeBsdfPrincipled", {k.replace("_", " "): v for k, v in masuk.items()})
        self.n("ShaderNodeOutputMaterial", {0: b.outputs[0]})


# ================================================================ 1. bahan
# U = tinggi burung dalam satuan objek; semua skala derau dan bump mengikuti ukuran ini.

def bahan_bulu(t, U, serat):
    """Perunggu gelap di pangkal, emas metalik di ujung dan di tepi yang menyerong ke kamera."""
    p = P(t)
    tepi = p.halus(p.n("ShaderNodeLayerWeight", {"Blend": .42}).outputs["Facing"], .45, .95)
    pos = p.objek()
    besar, kecil = p.derau(pos, 5.0 / U, 4.0), p.derau(pos, 95.0 / U, 5.0)
    if serat:                                                        # tiap helai punya UV: u melintang, v dari pangkal ke ujung
        uv = p.n("ShaderNodeSeparateXYZ", {0: p.n("ShaderNodeTexCoord").outputs["UV"]}).outputs
        acak = p.n("ShaderNodeSeparateColor", {0: p.atribut("sifat", "Color")}).outputs[1]
        sisi = p.h("ABSOLUTE", p.h("MULTIPLY_ADD", uv[0], 2.0, -1.0))
        miring = p.h("SUBTRACT", uv[1], p.h("MULTIPLY", sisi, .07))
        gores = p.h("SINE", p.h("MULTIPLY", miring, 420.0))          # serat halus miring dari batang ke tepi
        ujung = p.h("ADD", p.halus(uv[1], .52, 1.0), p.h("MULTIPLY", p.h("MULTIPLY", p.halus(sisi, .55, 1.0), p.halus(uv[1], .25, .8)), .55), jepit=True)
        batang = p.halus(sisi, .02, .09, 1.0, 0.0)
        tinggi = p.h("ADD", p.h("MULTIPLY", gores, .32), p.h("ADD", p.h("MULTIPLY", batang, 1.1), p.h("MULTIPLY", kecil, .6)))
    else:
        acak, gores, batang = besar, p.derau(p.objek((9.0, 1.4, 9.0)), 60.0 / U, 4.0), 0.0
        ujung, tinggi = p.halus(besar, .52, .74), p.h("ADD", gores, kecil)
    ujung = p.h("MULTIPLY", ujung, p.h("MULTIPLY_ADD", acak, .75, .45), jepit=True)
    emas = p.h("ADD", p.h("MULTIPLY", ujung, .80), p.h("MULTIPLY", tepi, .32), jepit=True)
    r = p.n("ShaderNodeValToRGB", {0: emas})
    e = r.color_ramp.elements
    e[0].position, e[0].color = .0, (.046, .024, .0125, 1)           # cokelat tua
    e[1].position, e[1].color = 1.0, (.86, .50, .150, 1)             # emas hangat
    e.new(.38).color = (.135, .066, .0270, 1)                        # perunggu gelap
    e.new(.72).color = (.400, .205, .065, 1)                         # tembaga
    c = p.campur(p.h("MULTIPLY", p.halus(besar, .38, .66), .45), r.outputs[0], p.campur(1.0, r.outputs[0], (.62, .56, .54), "MULTIPLY"))
    c = p.campur(p.halus(p.ao(.035 * U), .25, .85, .72, 0.0), c, (.010, .006, .004))
    kasar = p.h("ADD", p.halus(kecil, .30, .70, .34, .55), p.h("MULTIPLY", emas, -.05))
    p.selesai(Base_Color=c, Metallic=p.halus(emas, .20, .85, .04, .56), Roughness=kasar, Normal=p.bump(tinggi, .42, .0011 * U),
              Subsurface_Weight=.10, Subsurface_Radius=(1.0, .42, .14), Subsurface_Scale=.008 * U, Sheen_Weight=.10, Sheen_Roughness=.45)


def bahan_mata(t, U):
    """Pupil bulat, iris amber berserat, cincin gelap di tepinya, dan kornea basah."""
    p = P(t)
    q = p.n("ShaderNodeSeparateXYZ", {0: p.atribut("arah_mata", "Vector")}).outputs      # z = seberapa searah pandangan, 1 di tengah pupil
    r = p.h("DIVIDE", p.h("ARCCOSINE", p.h("MINIMUM", q[2], .99999)), math.radians(62))
    s = p.h("ARCTAN2", q[1], q[0])
    k = p.n("ShaderNodeCombineXYZ", {0: p.h("MULTIPLY", p.h("COSINE", s), 5.0), 1: p.h("MULTIPLY", p.h("SINE", s), 5.0), 2: p.h("MULTIPLY", r, .9)}).outputs[0]
    serat = p.derau(k, 2.6, 6.0, .7)
    c = p.campur(p.halus(r, .34, .80), (1.0, .56, .060), (.62, .185, .012))
    c = p.campur(p.halus(serat, .36, .64), p.campur(1.0, c, (.34, .25, .20), "MULTIPLY"), c)
    c = p.campur(p.halus(r, .76, .96), c, (.012, .006, .004))
    pupil = p.halus(r, .345, .385, 1.0, 0.0)
    c = p.campur(pupil, c, (.0015, .0012, .001))
    iris = p.h("MULTIPLY", p.h("SUBTRACT", 1.0, pupil), p.halus(r, .74, .92, 1.0, 0.0))
    p.selesai(Base_Color=c, Roughness=.02, IOR=1.376, Coat_Weight=1.0, Coat_Roughness=.02, Coat_IOR=1.376, Emission_Color=c, Emission_Strength=p.h("MULTIPLY", iris, .4))


def bahan_tanduk(t, U):
    """Keratin lapuk: pangkal zaitun-kuning, makin gelap ke ujung, dengan kotoran di celah dan garis tumbuh."""
    p = P(t)
    pos = p.objek()
    u = p.atribut("ujung_tanduk")                                    # 0 di pangkal, 1 di ujung paruh atau cakar
    a, b = p.derau(pos, 9.0 / U, 7.0), p.derau(pos, 120.0 / U, 6.0, .7)
    garis = p.h("SINE", p.h("ADD", p.h("MULTIPLY", u, 95.0), p.h("MULTIPLY", a, 9.0)))
    c = p.campur(p.halus(p.h("ADD", u, p.h("MULTIPLY_ADD", a, .5, -.25)), .12, .62), (.235, .150, .055), (.022, .018, .016))
    c = p.campur(p.h("MULTIPLY", p.halus(b, .52, .70), .35), c, (.30, .23, .14))
    c = p.campur(p.halus(p.ao(.03 * U), .30, .90, .88, 0.0), c, (.010, .007, .005))
    tinggi = p.h("ADD", b, p.h("ADD", p.h("MULTIPLY", garis, .22), p.h("MULTIPLY", p.halus(p.derau(pos, 34.0 / U, 3.0), .56, .62), -.7)))
    p.selesai(Base_Color=c, Roughness=p.halus(b, .30, .70, .35, .50), Normal=p.bump(tinggi, .5, .0016 * U), Coat_Weight=.12, Coat_Roughness=.35)


def bahan_emas(t, U):
    """Emas antik: goresan halus dan patina gelap di lekukan ukiran."""
    p = P(t)
    pos = p.objek()
    gores = p.derau(p.objek((1.0, 14.0, 5.0)), 40.0 / U, 6.0, .75)
    kotor = p.derau(pos, 14.0 / U, 8.0, .65)
    celah = p.h("MAXIMUM", p.halus(p.ao(.022 * U), .35, .95, .94, 0.0), p.h("MULTIPLY", p.halus(kotor, .54, .72), .55))
    c = p.campur(celah, p.campur(kotor, (.90, .60, .215), (.74, .43, .125)), (.045, .024, .010))
    r = p.h("ADD", p.h("ADD", .28, p.h("MULTIPLY", p.halus(gores, .50, .68), .15)), p.h("MULTIPLY", celah, .34))
    ukir = p.n("ShaderNodeTexVoronoi", {"Vector": pos, "Scale": 46.0 / U}, feature="DISTANCE_TO_EDGE").outputs[0]      # pahatan halus
    tinggi = p.h("ADD", p.h("MULTIPLY", p.halus(ukir, .0, .10), .7), p.h("MULTIPLY", gores, .30))
    p.selesai(Base_Color=c, Metallic=.92, Roughness=r, Normal=p.bump(tinggi, .45, .0022 * U))


def bahan_kulit(t, U):
    """Kulit kaki dan pangkal paruh: bersisik, kuning tua, gelap di sela sisik."""
    p = P(t)
    pos = p.objek()
    v = p.n("ShaderNodeTexVoronoi", {"Vector": pos, "Scale": 70.0 / U}, feature="DISTANCE_TO_EDGE").outputs[0]
    n = p.derau(pos, 12.0 / U, 7.0)
    c = p.campur(p.halus(n, .36, .66), (.110, .066, .022), (.300, .185, .062))
    c = p.campur(p.h("MAXIMUM", p.halus(v, .0, .09, .85, 0.0), p.halus(p.ao(.03 * U), .3, .9, .8, 0.0)), c, (.014, .009, .006))
    p.selesai(Base_Color=c, Roughness=p.halus(n, .3, .7, .42, .62), Normal=p.bump(p.halus(v, .0, .14), .6, .0030 * U), Subsurface_Weight=.05, Subsurface_Scale=.004 * U)


def pulau(muka, n):
    """Kelompok titik yang tersambung."""
    induk = list(range(n))

    def akar(i):
        while induk[i] != i:
            induk[i] = induk[induk[i]]
            i = induk[i]
        return i
    for f in muka:
        for i in f[1:]:
            induk[akar(i)] = akar(f[0])
    G = {}
    for i in {i for f in muka for i in f}:
        G.setdefault(akar(i), []).append(i)
    return [np.array(g) for g in G.values()]


def pasang_bahan(L, pusat, depan):
    """Kenali bagian burung, buat bahannya, dan simpan arah mata serta pangkal-ujung tanduk sebagai atribut mesh."""
    dapat, mata = {}, []

    def jenis(m, o):
        for teks in (m.name.lower() if m else "", o.name.lower()):
            for k, kata in BAGIAN.items():
                if any(w in teks for w in kata):
                    return k
        return "bulu"
    for o in L:
        me = o.data
        if not len(me.materials):
            me.materials.append(bpy.data.materials.new("Look " + o.name))      # namanya mengikuti objek, jadi "Mata_kiri" tetap dikenali sebagai mata
        X = titik(o)
        W = np.linalg.inv(np.array(o.matrix_world.to_3x3()))
        U = float(np.ptp(X[:, 2])) / max(1e-9, abs(o.matrix_world.to_scale().z)) if len(L) == 1 else TINGGI / max(1e-9, abs(o.matrix_world.to_scale().z))
        J = [jenis(m, o) for m in me.materials]
        muka = {k: [tuple(f.vertices) for f in me.polygons if J[min(f.material_index, len(J) - 1)] == k] for k in ("mata", "tanduk")}
        if muka["mata"]:
            A = np.zeros((len(X), 3), "f4")
            A[:, 2] = -1
            lain = BVHTree.FromPolygons([V(x) for x in X], [tuple(f.vertices) for f in me.polygons if J[min(f.material_index, len(J) - 1)] != "mata"] or [(0, 0, 0)])
            G = pulau(muka["mata"], len(X))
            besar = max(len(g) for g in G)
            for g in [g for g in G if len(g) > .3 * besar]:
                c = (X[g].min(0) + X[g].max(0)) / 2
                r = np.linalg.norm(X[g] - c, axis=1).max()
                N = (X[g] - c) / np.maximum(1e-9, np.linalg.norm(X[g] - c, axis=1))[:, None]
                buka = np.array([lain.ray_cast(V(c + d * r * 1.02), V(d), r * 6)[0] is None for d in N])      # bagian bola mata yang tidak tertutup kelopak
                arah = N[buka].mean(0) if buka.sum() > 6 else np.array(depan)
                arah = arah / np.linalg.norm(arah) * .55 + np.array(depan) * .75                               # pandangan pemangsa mengarah ke depan
                arah /= np.linalg.norm(arah)
                x = np.cross([0, 0, 1], arah)
                x /= np.linalg.norm(x)
                A[g] = N @ np.stack([x, np.cross(arah, x), arah]).T
                mata.append((o, g, c))
            a = me.attributes.get("arah_mata") or me.attributes.new("arah_mata", "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("vector", A.ravel())
        if muka["tanduk"]:
            T = np.zeros(len(X), "f4")
            for g in pulau(muka["tanduk"], len(X)):
                c = X[g] - X[g].mean(0)
                d = np.linalg.eigh(np.cov(c.T))[1][:, 2]
                t = c @ d
                lebar = [np.linalg.norm(c[q] - np.outer(t[q], d), axis=1).mean() for q in (t < np.percentile(t, 25), t > np.percentile(t, 75))]
                t = t if lebar[0] > lebar[1] else -t                 # ujung = sisi yang lebih ramping
                T[g] = (t - t.min()) / max(1e-9, np.ptp(t))
            a = me.attributes.get("ujung_tanduk") or me.attributes.new("ujung_tanduk", "FLOAT", "POINT")
            a.data.foreach_set("value", T)
        serat = bool(me.uv_layers) and "sifat" in me.attributes
        for m, k in zip(me.materials, J):
            if not m or m.name in dapat:
                continue
            m.use_nodes = True
            (bahan_bulu(m.node_tree, U, serat) if k == "bulu" else {"mata": bahan_mata, "tanduk": bahan_tanduk, "emas": bahan_emas, "kulit": bahan_kulit}[k](m.node_tree, U))
            dapat[m.name] = k
    print("BAHAN", dapat, "| bola mata", len(mata))
    if not mata:
        print("PERIKSA: mata tidak dikenali. Tambahkan nama materialnya ke BAGIAN['mata']; fokus kamera memakai kepala.")
    return mata


# ================================================================ 2. cahaya

def langit(s, arah):
    """Matahari rendah di belakang burung. arah = arah pandang kamera (mendatar)."""
    w = bpy.data.worlds.get("KIC | Look senja") or bpy.data.worlds.new("KIC | Look senja")
    s.world, w.use_nodes = w, True
    p = P(w.node_tree)
    k = p.n("ShaderNodeTexSky")
    jenis = [e.identifier for e in k.bl_rna.properties["sky_type"].enum_items]
    k.sky_type = "NISHITA" if "NISHITA" in jenis else "MULTIPLE_SCATTERING"      # Blender 5 mengganti nama Nishita
    k.sun_disc, k.sun_size, k.sun_intensity = True, math.radians(.55), MATAHARI       # cakram kecil = bayangan cakar tajam
    k.sun_elevation = math.radians(ELEVASI)
    k.sun_rotation = (math.atan2(arah.x, arah.y) + math.radians(SUDUT_MATAHARI)) % (2 * math.pi)
    k.altitude, k.air_density, k.ozone_density = 20.0, 1.25, 1.3
    setattr(k, "dust_density" if hasattr(k, "dust_density") else "aerosol_density", 2.6)
    p.n("ShaderNodeOutputWorld", {0: p.n("ShaderNodeBackground", {0: k.outputs[0], 1: LANGIT}).outputs[0]})
    try:
        w.cycles.sampling_method, w.cycles.sample_map_resolution = "MANUAL", 2048
    except (AttributeError, TypeError):
        pass


def fill(kepala, arah, jauh):
    if FILL <= 0:
        return
    d = bpy.data.lights.new("Fill wajah", "AREA")
    d.shape, d.size = "DISK", jauh * .85
    d.energy, d.color = FILL * 24.0 * jauh * jauh, (1.0, .80, .58)
    d.volume_factor = 0.0                                            # tidak membuat kabut di depan wajah menyala
    o = baru("Fill wajah", d)
    o.location = kepala - arah * jauh * .85 + V((0, 0, jauh * .62))
    o.rotation_euler = (kepala - o.location).to_track_quat("-Z", "Y").to_euler()


# ================================================================ 3. kabut dan bara

def kabut(s, S, dasar):
    for o in s.objects:
        if o.name.startswith(HAZE_LAMA):
            o.animation_data_clear()
            o.hide_render = o.hide_viewport = True
    L = [o.matrix_world @ V(b) for o in s.objects if o.type == "MESH" and not o.hide_render and max(o.dimensions) < 4000 * S for b in (o.bound_box[0], o.bound_box[6])]
    lo, hi = (V([f(p[i] for p in L) for i in range(3)]) for f in (min, max))
    z = dasar + 420 * S
    m = bpy.data.materials.get("Look | Haze") or bpy.data.materials.new("Look | Haze")
    m.use_nodes = True
    p = P(m.node_tree)
    q = p.n("ShaderNodeSeparateXYZ", {0: p.n("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2]
    v = p.n("ShaderNodeVolumePrincipled", {"Color": (1.0, .90, .74, 1), "Anisotropy": ANISOTROPI, "Density": p.halus(q, dasar, z, HAZE / S, 0.0)})
    p.t.links.new(v.outputs[0], p.n("ShaderNodeOutputMaterial").inputs["Volume"])
    me = bpy.data.meshes.new("Look haze")
    a, b, r = lo, hi, 80 * S
    me.from_pydata([(x, y, h) for h in (dasar - 3 * S, z) for x, y in ((a.x - r, a.y - r), (b.x + r, a.y - r), (b.x + r, b.y + r), (a.x - r, b.y + r))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.materials.append(m)
    o = baru("Look haze", me)
    o.display_type, o.hide_select = "WIRE", True


def bara(kam, tengah, tinggi):
    """Serpih bara: Geometry Nodes tanpa simulasi. Tiap serpih lahir kecil, melayang, lalu padam sebelum berulang."""
    if BARA <= 0:
        return
    r = np.random.default_rng(7)
    n, ke = BARA, np.array(tengah - kam)
    u = np.where(r.random(n) < .30, r.uniform(.10, .55, n), r.uniform(.55, 1.45, n))      # 30% di foreground
    k, naik = np.cross(ke, [0, 0, 1]), np.array([0, 0, 1.0])
    k /= np.linalg.norm(k)
    jauh = np.linalg.norm(ke) * u
    X = np.array(kam) + ke * u[:, None] + k * (r.uniform(-.62, .62, n) * jauh)[:, None] + naik * (r.uniform(-.30, .40, n) * jauh)[:, None]
    me = bpy.data.meshes.new("Bara emas")
    me.from_pydata(X.tolist(), [], [])
    for nama, jenis, x in (("arah", "FLOAT_VECTOR", tinggi * np.stack([r.normal(0, .0016, n), r.normal(0, .0016, n), r.uniform(.0008, .0034, n)], 1)), ("hidup", "FLOAT", r.uniform(70, 170, n)),
                           ("fase", "FLOAT", r.random(n)), ("besar", "FLOAT", tinggi * r.uniform(.0016, .0048, n) * (1 + .8 * (r.random(n) > .94)))):
        me.attributes.new(nama, jenis, "POINT").data.foreach_set("vector" if jenis == "FLOAT_VECTOR" else "value", x.astype("f4").ravel())
    lama = bpy.data.node_groups.get("Look | Bara")
    if lama:
        bpy.data.node_groups.remove(lama)
    t = bpy.data.node_groups.new("Look | Bara", "GeometryNodeTree")
    t.is_modifier = True
    for a in ("INPUT", "OUTPUT"):
        t.interface.new_socket("Geometry", in_out=a, socket_type="NodeSocketGeometry")
    p = P(t)

    def atr(nama, jenis="FLOAT"):
        x = p.n("GeometryNodeInputNamedAttribute", data_type=jenis)
        x.inputs["Name"].default_value = nama
        return next(o for o in x.outputs if o.enabled and o.name == "Attribute")

    def kali(v, f):
        x = p.n("ShaderNodeVectorMath", {0: v}, operation="SCALE")
        p.isi(x.inputs["Scale"], f)
        return x.outputs[0]
    masuk, keluar = p.n("NodeGroupInput"), p.n("NodeGroupOutput")
    w = p.n("GeometryNodeInputSceneTime").outputs["Frame"]
    umur = p.h("FRACT", p.h("ADD", p.h("DIVIDE", w, atr("hidup")), atr("fase")))
    pos = p.n("GeometryNodeInputPosition").outputs[0]
    olak = p.n("ShaderNodeTexNoise", {"Vector": p.n("ShaderNodeVectorMath", {0: pos, 1: p.n("ShaderNodeCombineXYZ", {2: p.h("MULTIPLY", w, .006 * tinggi)}).outputs[0]}, operation="ADD").outputs[0], "Scale": 1.6 / tinggi, "Detail": 1.0}).outputs[1]
    olak = kali(p.n("ShaderNodeVectorMath", {0: olak, 1: (.5, .5, .5)}, operation="SUBTRACT").outputs[0], .55 * tinggi)
    geser = p.n("ShaderNodeVectorMath", {0: kali(atr("arah", "FLOAT_VECTOR"), p.h("MULTIPLY", p.h("SUBTRACT", umur, .5), atr("hidup"))), 1: olak}, operation="ADD").outputs[0]
    g = p.n("GeometryNodeSetPosition", {"Geometry": masuk.outputs[0], "Offset": geser})
    b = p.n("GeometryNodeMeshIcoSphere", {0: 1.0, 1: 1})
    e = p.h("MULTIPLY", atr("besar"), p.h("POWER", p.h("SINE", p.h("MULTIPLY", umur, math.pi)), .6))
    skala = p.n("ShaderNodeCombineXYZ", {0: e, 1: p.h("MULTIPLY", e, .18), 2: p.h("MULTIPLY", e, 1.7)}).outputs[0]      # pipih memanjang seperti serpih
    putar = kali(p.n("ShaderNodeCombineXYZ", {0: atr("fase"), 1: p.h("MULTIPLY", atr("fase"), 7.3), 2: p.h("ADD", p.h("MULTIPLY", atr("fase"), 3.1), p.h("MULTIPLY", w, .012))}).outputs[0], 6.283)
    i = p.n("GeometryNodeInstanceOnPoints", {"Points": p.n("GeometryNodeMeshToPoints", {0: g.outputs[0]}).outputs[0], "Instance": b.outputs[0], "Rotation": putar, "Scale": skala})
    m = bpy.data.materials.get("Look | Bara") or bpy.data.materials.new("Look | Bara")
    m.use_nodes = True
    q = P(m.node_tree)
    c = q.n("ShaderNodeValToRGB", {0: q.derau(q.n("ShaderNodeNewGeometry").outputs["Position"], 9.0 / tinggi, 3.0)})
    c.color_ramp.elements[0].position, c.color_ramp.elements[0].color, c.color_ramp.elements[1].position, c.color_ramp.elements[1].color = .35, (1.0, .15, .02, 1), .65, (1.0, .58, .18, 1)
    q.n("ShaderNodeOutputMaterial", {0: q.n("ShaderNodeEmission", {0: c.outputs[0], 1: 4.5}).outputs[0]})
    x = p.n("GeometryNodeSetMaterial", {0: p.n("GeometryNodeRealizeInstances", {0: i.outputs[0]}).outputs[0]})
    x.inputs["Material"].default_value = m
    t.links.new(x.outputs[0], keluar.inputs[0])
    me.materials.append(m)
    o = baru("Bara emas", me)
    o.modifiers.new("Bara", "NODES").node_group = t
    o.visible_shadow = False


# ================================================================ 4. kamera

def cari_sudut(X, depan, s):
    """Sudut terkecil dari depan wajah yang menaruh landmark di celah antara burung dan tepi gambar."""
    m = cari(LANDMARK, False)
    if not m or isinstance(m, bpy.types.Collection):
        return 9.0
    c, a = X.mean(0), np.array(m.matrix_world.translation) - X.mean(0)
    a = math.degrees(math.atan2(a[1], a[0]))
    fov, hasil = math.degrees(math.atan(18 / LENSA)), []
    for q in np.arange(-34, 34.1, 1.0):
        d = Matrix.Rotation(math.radians(q), 3, "Z") @ depan
        k = np.array([-d.y, d.x, 0])
        lebar = np.percentile(np.abs((X - c) @ k), 99)
        jauh = max(2 * lebar * LENSA / 36, np.ptp(X[:, 2]) * LENSA / 20.25) / ISI
        ke = math.degrees(math.atan2(-d.y, -d.x))
        beda = (a - ke + 180) % 360 - 180                            # posisi landmark di layar, derajat dari tengah
        burung = math.degrees(math.atan(lebar / jauh))
        if burung + 2.5 < abs(beda) < fov - 3:
            hasil.append((abs(q), q))
    return min(hasil)[1] if hasil else 9.0


def kamera(s, X, kepala, mata, depan, S):
    """Lensa lebar, sedikit di bawah dada, menghadap wajah. Naik sendiri bila atap menutupi cakar."""
    sudut = SUDUT_KAMERA if SUDUT_KAMERA is not None else cari_sudut(X, V(depan), s)
    putar = Matrix.Rotation(math.radians(sudut), 3, "Z") @ V(depan)
    kiri = V((-putar.y, putar.x, 0))
    Q = X @ np.array(kiri)
    lebar, tinggi = float(np.ptp(np.percentile(Q, (1, 99)))), float(np.ptp(X[:, 2]))
    aspek = s.render.resolution_y / s.render.resolution_x
    jauh = max(lebar * LENSA / 36, tinggi * LENSA / (36 * aspek)) / ISI
    kaki, tengah = float(X[:, 2].min()), V((float((X @ np.array([1, 0, 0])).mean()), float(X[:, 1].mean()), 0))
    tengah = tengah + kiri * (float((Q.min() + Q.max()) / 2) - tengah.dot(kiri))
    jauh += max(0.0, float((X @ np.array(putar)).max()) - tengah.dot(putar)) * .5
    d = bpy.data.cameras.get("KIC_Look_Kamera") or bpy.data.cameras.new("KIC_Look_Kamera")
    d.lens, d.sensor_width, d.clip_start, d.clip_end = LENSA, 36, .02 * S, 20000 * S
    o = baru("KIC_Look_Kamera", d)
    burung = {x.name for x in keluarga(cari(BURUNG))}
    dg = bpy.context.evaluated_depsgraph_get()
    for naik in np.linspace(.10, .85, 26):                           # 0 = setinggi cakar, 1 = setinggi puncak jambul
        p = tengah + putar * jauh + V((0, 0, kaki + naik * tinggi))
        halang = False
        for z in (.03, .25, .6):
            a = tengah + V((0, 0, kaki + z * tinggi)) - p
            ok, *_, kena, _ = s.ray_cast(dg, p, a.normalized(), distance=a.length * .97)
            halang |= ok and kena.name not in burung and kena.type == "MESH" and kena.display_type != "WIRE" and not kena.name.startswith("Bara")
        if not halang:
            break
    sasaran = tengah + V((0, 0, kaki + .52 * tinggi))
    o.location = p
    o.rotation_euler = (sasaran - p).to_track_quat("-Z", "Y").to_euler()
    # fokus menempel pada titik mesh mata, jadi ikut bergerak bersama kepala
    f = baru("Fokus mata")
    f.empty_display_size = .02 * tinggi
    if mata:
        m, g, _ = min(mata, key=lambda q: (V(q[2]) - p).length)
        f.parent, f.parent_type, f.parent_vertices[0] = m, "VERTEX", int(g[0])
    else:
        f.location = kepala
    k = d.dof
    k.use_dof, k.focus_object, k.aperture_blades, k.aperture_fstop = True, f, 9, FSTOP
    bpy.context.view_layer.update()
    if BLUR_LATAR:
        k.aperture_fstop = (LENSA / 1000) ** 2 / ((f.matrix_world.translation - p).length * BLUR_LATAR / 1920 * .036)
    s.camera = o
    for m in [m for m in s.timeline_markers if m.name == "Look Garuda"]:
        s.timeline_markers.remove(m)
    if any(m.camera for m in s.timeline_markers):                    # scene berisi beberapa shot: kamera ini berlaku mulai frame ini
        m = s.timeline_markers.new("Look Garuda", frame=s.frame_current)
        m.camera = o
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, SHUTTER
    print(f"KAMERA {LENSA:.0f} mm, {sudut:.0f} derajat dari depan wajah, jarak {jauh / S:.0f} m, di {(p.z - kaki) / S:.1f} m di atas cakar, f-stop {k.aperture_fstop:.2f}")
    return o, (sasaran - p)


# ================================================================ 5. render, warna, compositor

def render(s):
    s.render.engine = "CYCLES"
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = SAMPEL, True, .015
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces, c.transparent_max_bounces = 7, 3, 3, 3, 1, 8
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.blur_glossy, c.use_light_tree = 6.0, .5, True
    s.render.use_persistent_data = True
    v = s.view_settings
    v.view_transform, v.look = "AgX", "AgX - Medium High Contrast"
    v.exposure, v.gamma = EKSPOSUR, 1.0


def compositor(s):
    if LAMA:
        s.use_nodes = True
        t = s.node_tree
        t.nodes.clear()
        keluar = t.nodes.new("CompositorNodeComposite")
    else:
        t = bpy.data.node_groups.get("KIC | Look") or bpy.data.node_groups.new("KIC | Look", "CompositorNodeTree")
        t.nodes.clear()
        if not len(t.interface.items_tree):
            t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        s.compositing_node_group, keluar = t, t.nodes.new("NodeGroupOutput")

    def isi(n, soket, nilai, jenis=None):
        for i in n.inputs:
            if i.name == soket and (jenis is None or i.type == jenis):
                i.default_value = nilai
                return True
        return False
    r, g, b, d, e, f = (t.nodes.new("CompositorNode" + k) for k in ("RLayers", "Glare", "ColorBalance", "Lensdist", "EllipseMask", "Blur"))
    r.scene = s
    # a. Glare: threshold 1.2, size 7, mix -0.6
    if LAMA:
        g.glare_type, g.quality, b.correction_method, f.filter_type = "FOG_GLOW", "HIGH", "LIFT_GAMMA_GAIN", "FAST_GAUSS"
    else:
        for n, k, v in ((g, "Type", "Fog Glow"), (g, "Quality", "High"), (b, "Type", "Lift/Gamma/Gain"), (f, "Type", "Fast Gaussian")):
            isi(n, k, v)
    if isi(g, "Threshold", 1.2):                                     # 4.4 ke atas: size 7 = 0.25, mix -0.6 = kekuatan 0.4
        isi(g, "Size", .25)
        isi(g, "Strength", .4)
    else:
        g.threshold, g.size, g.mix = 1.2, 7, -.6
    # b. bayangan teal, cahaya emas
    for k, v in (("Lift", (.955, .990, 1.030)), ("Gamma", (1.01, 1.00, .985)), ("Gain", (1.060, 1.015, .930))):
        if not isi(b, k, (*v, 1.0), "RGBA"):
            setattr(b, k.lower(), v)
    # c. aberasi warna
    isi(d, "Dispersion", .006)
    if not isi(d, "Fit", True):
        d.use_fit = True
    # d. vignette
    w, h = .90, .90 * s.render.resolution_y / s.render.resolution_x * 1.12
    if not isi(e, "Size", (w, h)):
        a = ("mask_width", "mask_height") if hasattr(e, "mask_width") else ("width", "height")
        setattr(e, a[0], w)
        setattr(e, a[1], h)
    px = 250 * s.render.resolution_x * s.render.resolution_percentage / 192000
    if f.inputs["Size"].type == "VECTOR":
        f.inputs["Size"].default_value = (px, px)
    else:
        f.size_x = f.size_y = round(px)
    m = t.nodes.new("CompositorNodeMixRGB" if LAMA else "ShaderNodeMix")
    if not LAMA:
        m.data_type = "RGBA"
    m.blend_type, m.inputs[0].default_value = "MULTIPLY", .20
    i, o = ((1, 2), 0) if LAMA else ((6, 7), 2)
    lihat = t.nodes.new("CompositorNodeViewer")
    for x, y in ((r.outputs["Image"], g.inputs["Image"]), (g.outputs["Image"], b.inputs["Image"]), (b.outputs["Image"], d.inputs["Image"]), (e.outputs[0], f.inputs["Image"]),
                 (d.outputs["Image"], m.inputs[i[0]]), (f.outputs[0], m.inputs[i[1]]), (m.outputs[o], keluar.inputs[0]), (m.outputs[o], lihat.inputs[0])):
        t.links.new(x, y)
    for k, n in enumerate((r, g, b, d, e, f, m, keluar, lihat)):
        n.location = (230 * k, 0 if k < 7 else 140 * (k - 7.5))
    s.render.use_compositing = True


# ================================================================ jalankan

TINGGI = 1.0


def utama():
    global TINGGI
    s = bpy.context.scene
    if FRAME is not None:
        s.frame_set(FRAME)
    lama = bpy.data.collections.get(NAMA)
    if lama:
        D = [o.data for o in lama.objects if o.type in ("MESH", "LIGHT")]
        bpy.data.batch_remove(list(lama.objects))
        bpy.data.batch_remove([d for d in D if d and not d.users])
    bpy.context.view_layer.update()
    burung, stadion = cari(BURUNG), cari(STADION, False)
    L = [o for o in keluarga(burung) if not o.hide_render]
    if not L:
        raise RuntimeError("Burung tidak berisi mesh: " + burung.name)
    S = METER
    if not S and stadion:
        A = keluarga(stadion)
        A = [o for o in A if any(k in o.name.lower() for k in ("membran", "roof"))] or [o for o in A if "atap" in o.name.lower()] or A
        o = max(A, key=lambda x: x.dimensions.x * x.dimensions.y)       # diukur di sumbu atapnya sendiri, jadi tetap benar bila stadion diputar
        S = min(o.dimensions.x, o.dimensions.y) / 66
    S = S or 1.0
    X = np.concatenate([titik(o) for o in L])
    TINGGI = float(np.ptp(X[:, 2]))
    # arah hadap: dari badan ke mata bila mata dikenali, kalau tidak ke bagian tertinggi (kepala)
    pusat = X.mean(0)
    M = [titik(o)[sorted({i for f in o.data.polygons if o.data.materials and any(w in (o.data.materials[min(f.material_index, len(o.data.materials) - 1)] or o).name.lower() for w in BAGIAN["mata"]) for i in f.vertices})] for o in L]
    M = np.concatenate(M) if M else np.zeros((0, 3))
    kepala = V(M.mean(0)) if len(M) else V(X[X[:, 2] > X[:, 2].max() - .18 * TINGGI].mean(0))
    d = kepala - V(pusat)
    depan = V((d.x, d.y, 0)).normalized() if math.hypot(d.x, d.y) > 1e-4 else V((0, -1, 0))
    mata = pasang_bahan(L, pusat, tuple(depan))
    kam, arah = kamera(s, X, kepala, mata, depan, S)
    datar = V((arah.x, arah.y, 0)).normalized()
    langit(s, datar)
    fill(kepala, datar, arah.length * .55)
    dasar = min((o.matrix_world @ V(b)).z for o in (keluarga(stadion) if stadion else L) for b in o.bound_box)
    kabut(s, S, dasar)
    bara(kam.location, V((*(kam.location + arah).xy, float(X[:, 2].min()) + .5 * TINGGI)), TINGGI)
    render(s)
    compositor(s)
    print(f"LOOK GARUDA selesai: frame {s.frame_current}, tinggi burung {TINGGI / S:.0f} m, 1 m = {S:.3f} satuan")


if __name__ == "__main__":
    utama()
