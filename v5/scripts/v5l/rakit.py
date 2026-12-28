"""Garuda-Jakarta v5l: buka Garuda.blend v5k, ganti kota dan landmark dengan model baru, lalu pasang LookDev.

blender -b Garuda.blend --python rakit.py -- <keluaran.blend>
Jalur terbang, rangka, kamera, dan penanda frame v5k tidak diubah. Tinggi dan posisi landmark mengikuti titik terbang yang sudah ada.
"""
import json
import math
import os
import random
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
os.environ.setdefault("KIC_TEKSTUR", os.path.join(D, "tekstur"))
import bpy
import numpy as np
from mathutils import Matrix, Vector as V

import kic_blok as BK
import kic_gbk as GB
import kic_grading as GR
import kic_kolosal as KO
import kic_landmark as LM
import kic_lookdev as LD
import kic_scbd as SC

s = bpy.context.scene
r = random.Random(77)
MONAS_Z = 46.13                       # puncak api di v5k; orbit Garuda mengelilingi tinggi ini
S_MONAS = MONAS_Z / 132.0
S_KOTA = .30                          # satuan scene per meter gedung (scene v5k adalah kota mini)
SENAYAN, PUTAR = V((150, 120, 15)), 2.28

# ---------------------------------------------------------------- buang bentuk lama
BUANG = ("Undakan", "Monas", "Tugu", "Api kemerdekaan", "Sorot tugu", "Menara kaca", "Sabuk fasad", "Sirip kaca", "Mahkota", "Kota", "Sirip atap", "Kisi", "LED fasad", "Arena", "Papan nama",
         "Atmosfer", "Rim Senayan", "Pantulan langit", "Cahaya senja", "Distrik dan taman Senayan", "Dasar Jakarta", "Arteri", "Lajur",
         "Jejak emas", "Bara sumber", "Bara naik", "Pijar", "Debu atap", "Orbit emas 1", "Orbit emas 2", "Orbit emas 3")       # efek lama diganti efek kic_kolosal
hapus = [o for o in bpy.data.objects if o.name.split(".")[0] in BUANG and o.name != "LOC_Monas"]
bpy.data.batch_remove(hapus)
print("DIBUANG", len(hapus), flush=True)

# ---------------------------------------------------------------- landmark
m = LM.monas(S_MONAS, (0, 0, 0), math.radians(12), halaman=True)
t = LM.tennis(S_KOTA, SENAYAN, PUTAR + math.pi / 2, puncak_di_nol=True)
# lantai plaza berada di bawah tanah datar kota: kota di sekitar Senayan diangkat menjadi undakan taman
z_plaza = SENAYAN.z - 21.6 * S_KOTA
print("PLAZA di z", round(z_plaza, 2), flush=True)

# ---------------------------------------------------------------- Garuda kolosal, kamera, efek, dan ruang bebasnya
hero = bpy.data.objects["Hero_Bird"]


def tatap(awal, lama, tunduk=-20.0, toleh=38.0):
    """Setelah mendarat, kepala menunduk dan menoleh ke kamera shot stadion supaya wajahnya terlihat dari bawah. Leher ikut melengkung bertahap."""
    rig = bpy.data.objects["Garuda_Rig"]
    F = range(awal, s.frame_end + 1)
    nama = ("leher1", "leher2", "kepala", "jambul")
    asal = {n: rig.data.bones[n].head_local.copy() for n in nama}
    di = lambda p, q: Matrix.Translation(p) @ q @ Matrix.Translation(-p)
    X = {n: [] for n in nama}
    for f in F:
        s.frame_set(f)
        u = min(1.0, max(0.0, (f - awal) / lama))
        u = u * u * (3 - 2 * u)
        M = {n: Matrix.Translation(asal[n]) @ rig.pose.bones[n].matrix_basis @ Matrix.Translation(-asal[n]) for n in nama}
        d = M["kepala"].to_quaternion() @ V((0, 1, 0))
        naik, arah = math.degrees(math.asin(max(-1, min(1, d.z)))), math.degrees(math.atan2(-d.x, d.y))      # + = menoleh ke kiri burung
        a, b = (tunduk - naik) * u, (toleh - arah) * u
        C = Matrix.Identity(4)
        for n, k in (("leher1", .22), ("leher2", .33), ("kepala", .45)):
            p = C @ (M[n] @ asal[n])
            C = di(p, Matrix.Rotation(math.radians(b * k), 4, "Z") @ Matrix.Rotation(math.radians(a * k), 4, "X")) @ C
            X[n].append(C @ M[n])
        X["jambul"].append(C @ M["jambul"])
    for n in nama:
        pb, lalu = rig.pose.bones[n], None
        for f, m in zip(F, X[n]):
            b = Matrix.Translation(-asal[n]) @ m @ Matrix.Translation(asal[n])
            q = b.to_quaternion()
            if lalu and lalu.dot(q) < 0:
                q.negate()
            lalu = q
            pb.location, pb.rotation_quaternion = b.translation, q
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
    s.frame_set(1)


W = KO.gerak()
tatap(W["L"] - 4, 34)
SHOT = KO.sinema(W)
print("BULU", KO.bulu(hero, S_KOTA), flush=True)
B, U = W["B"], W["U"]
E, garis = [], []
for o, K, f0, f1 in SHOT:
    for f in range(max(0, f0 - 1), min(f1, len(K))):
        E.append(V(K[f]))
        if f % 3 == 0:                                       # garis pandang kamera ke badan dan kedua ujung sayap
            for q in (B[f], U[f, 0], U[f, 1]):
                garis += [K[f] + (q - K[f]) * x for x in np.linspace(.08, .95, 14)]
sayap = np.concatenate([B[:, None] + (U[:, [i]] - B[:, None]) * np.linspace(0, 1, 6)[None, :, None] for i in (0, 1)], 1).reshape(-1, 3)
mata, garis = np.array([tuple(p) for p in E]), np.array(garis)


def bebas(x, y, z, jari, sela):
    """Tabung setinggi z di (x, y) tidak menyentuh sapuan sayap, tidak dekat kamera, dan tidak memotong garis pandang."""
    for Q, r_, bawah in ((sayap, 2.2, 1.6), (mata, max(3.5, sela * .7), 1.5), (garis, .6, .5)):
        if ((np.hypot(Q[:, 0] - x, Q[:, 1] - y) < jari + r_) & (Q[:, 2] < z + bawah)).any():
            return False
    return True



# ---------------------------------------------------------------- gedung: denah asli koridor Sudirman-SCBD
kol = bpy.data.collections.get("SCBD_Buildings") or bpy.data.collections.new("SCBD_Buildings")
if kol.name not in s.collection.children:
    s.collection.children.link(kol)
menara = [q for q in json.load(open(os.path.join(D, "menara_scbd.json"), encoding="utf8")) if q["tinggi"] > 95]


def prisma(nama, denah, z0, z1, mundur=None):
    """Gedung dari denah: badan, dan bila diminta mahkota yang mundur. Dasar dibuka supaya ringan."""
    v, f = [], []
    lapis = [(1.0, z0), (1.0, z1)] if not mundur else [(1.0, z0), (1.0, z0 + (z1 - z0) * mundur[1]), (mundur[0], z0 + (z1 - z0) * mundur[1]), (mundur[0], z1)]
    n = len(denah)
    for k, z in lapis:
        v += [(x * k, y * k, z) for x, y in denah]
    for k in range(len(lapis) - 1):
        f += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    f.append(tuple(range((len(lapis) - 1) * n, len(lapis) * n)))
    me = bpy.data.meshes.new(nama)
    me.from_pydata(v, [], f)
    me.validate()
    return me


BESAR = []                                                       # (x, y, jari) yang sudah terisi


def tempat(x, y, jari):
    if math.hypot(x, y) < 58 + jari or math.hypot(x - SENAYAN.x, y - SENAYAN.y) < 40 + jari:
        return False
    return all(math.hypot(x - a, y - b) > (jari + c) * .82 for a, b, c in BESAR)


def dirikan(x, y, q, z0=0.0, skala=S_KOTA, sela=9.0, nama="Menara"):
    d = np.array(q["denah"]) * skala
    jari = float(np.hypot(d[:, 0], d[:, 1]).max())
    h = z0 + q["tinggi"] * skala
    if not tempat(x, y, jari) or not bebas(x, y, h, jari, sela):
        return None
    a = r.uniform(-.15, .15) + .715
    d = d @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    o = bpy.data.objects.new(f"{nama} {q.get('nama') or len(BESAR)}", prisma(nama, d.tolist(), z0, h, (r.uniform(.62, .84), r.uniform(.72, .90)) if r.random() < .45 and q["tinggi"] > 130 else None))
    o.location = (x, y, 0)
    kol.objects.link(o)
    BESAR.append((x, y, jari))
    return o


# 1. koridor yang dilewati Garuda di antara menara (frame 119-181): kiri dan kanan jalur
kor = V((.755, .656)).normalized()
sisi = V((-kor.y, kor.x))
r.shuffle(menara)
# 0. menara berdetail geometri penuh (empat siluet kic_blok) di baris terdekat; tiap model dipakai ulang sebagai instans koleksi
MODEL, rb = [], random.Random(41)
for k in range(16):
    kk = bpy.data.collections.new(f"Model menara {k + 1}")
    jenis = BK.JENIS[k % 4]
    _, jr, th = BK.gedung(jenis, rb, S_KOTA, round(18 + 32 * ((k * 7) % 16) / 15), None, kk)
    MODEL.append((kk, jenis, jr, th))
k, dipakai = 0, []
for jarak in (17, 24, 33, 47, 64):
    for u in np.arange(-88, 100, 11.0):
        for sg in (-1, 1):
            c = V((80, 60)) + kor * float(u + r.uniform(-2.5, 2.5)) + sisi * sg * (jarak + r.uniform(-1.5, 2.5))
            for coba in range(4):                                # bila satu model terlalu besar atau terlalu tinggi, coba siluet berikutnya
                kk, jenis, jr, th = MODEL[(k * 5 + coba) % 16]
                if tempat(c.x, c.y, jr / .82) and bebas(c.x, c.y, th, jr, 6.5):
                    o = bpy.data.objects.new(f"Menara {jenis} {k + 1}", None)
                    o.instance_type, o.instance_collection, o.location = "COLLECTION", kk, (c.x, c.y, 0)
                    o.rotation_euler.z = .715 + r.randrange(4) * math.pi / 2 + r.uniform(-.06, .06)
                    s.collection.objects.link(o)
                    BESAR.append((c.x, c.y, jr / .82))
                    dipakai.append(jenis)
                    k += 1
                    break
print("MENARA DETAIL", len(dipakai), {j: dipakai.count(j) for j in BK.JENIS}, flush=True)
i = 0
for jarak in (17, 30, 45, 62, 82):
    for u in np.arange(-86, 96, 9.5):
        for sg in (-1, 1):
            q = menara[i % len(menara)]
            i += 1
            c = V((80, 60)) + kor * float(u + r.uniform(-3, 3)) + sisi * sg * (jarak + r.uniform(-2, 3))
            dirikan(c.x, c.y, q, sela=6.5)
dekat = len(BESAR) - len(dipakai)
# 2. menara latar sampai cakrawala, makin jarang
for _ in range(1500):
    a, d = r.uniform(0, 2 * math.pi), 95 + 420 * r.random() ** .8
    q = r.choice(menara)
    if r.random() < .30 + 60 / d:
        dirikan(75 + d * math.cos(a), 60 + d * math.sin(a), q, skala=S_KOTA * r.uniform(.8, 1.1), sela=12)
print("MENARA", dekat, "koridor +", len(BESAR) - dekat - len(dipakai), "latar", flush=True)

L = sorted(kol.objects, key=lambda o: min((o.location.xy - e.xy).length for e in E[::6]))
kaca = SC.kaca_dan_beton(S=S_KOTA)
k1, k2 = SC.aset_atap(S_KOTA)
grup = SC.grup_atap(k1, k2, bpy.data.materials["Atap | Beton"], S_KOTA)
SC.pasang(L[:190], S=S_KOTA, seed=100, viewport=False, bahan_=kaca, grup=grup)
jauh = SC.kaca_dan_beton("SCBD | Kaca latar", S=S_KOTA, ao=False)      # menara jauh: tanpa AO supaya render lebih cepat
for o in L[190:]:
    o.data.materials.clear()
    o.data.materials.append(jauh)

# ---------------------------------------------------------------- lautan rumah dan ruko, jalan, pepohonan
def bahan_kota():
    p = LM.P("Kota | Atap dan dinding")
    g = p.n("ShaderNodeNewGeometry")
    a = p.n("ShaderNodeAttribute", attribute_name="acak").outputs["Fac"]
    nz = p.n("ShaderNodeSeparateXYZ", {0: g.outputs["Normal"]}).outputs[2]
    q = p.n("ShaderNodeSeparateXYZ", {0: g.outputs["Position"]}).outputs
    n = p.derau(g.outputs["Position"], 2.2, 6.0)
    ramp = p.n("ShaderNodeValToRGB", {0: a})
    e = ramp.color_ramp
    e.interpolation = "CONSTANT"
    e.elements[0].color, e.elements[1].position, e.elements[1].color = (.23, .075, .035, 1), .46, (.30, .28, .26, 1)
    for x, c in ((.30, (.15, .055, .032, 1)), (.62, (.40, .39, .37, 1)), (.78, (.10, .11, .125, 1)), (.90, (.12, .19, .17, 1))):
        e.elements.new(x).color = c
    dinding = p.campur(a, (.40, .37, .32), (.62, .60, .56))
    c = p.campur(p.halus(nz, .4, .6), dinding, ramp.outputs[0])
    ao = p.n("ShaderNodeAmbientOcclusion", {"Distance": .9}, samples=3)
    kotor = p.h("MAXIMUM", p.h("MULTIPLY", p.halus(n, .45, .7), .5), p.halus(ao.outputs["AO"], .3, .9, .7, 0.0))
    c = p.campur(kotor, c, (.07, .058, .045))
    u = p.h("ADD", q[0], q[1])                                   # jendela kecil yang mulai menyala
    jendela = p.h("MULTIPLY", p.h("LESS_THAN", p.h("ABSOLUTE", p.h("SUBTRACT", p.h("FRACT", p.h("MULTIPLY", u, 1.1)), .5)), .26), p.h("LESS_THAN", p.h("ABSOLUTE", p.h("SUBTRACT", p.h("FRACT", p.h("MULTIPLY", q[2], .95)), .55)), .24))
    w = p.n("ShaderNodeCombineXYZ", {0: p.h("FLOOR", p.h("MULTIPLY", u, 1.1)), 1: p.h("FLOOR", p.h("MULTIPLY", q[2], .95)), 2: p.h("MULTIPLY", a, 77.0)})
    acak = p.n("ShaderNodeTexWhiteNoise", {0: w.outputs[0]}, noise_dimensions="3D").outputs["Value"]
    nyala = p.h("MULTIPLY", p.h("MULTIPLY", jendela, p.h("LESS_THAN", acak, .26)), p.h("LESS_THAN", nz, .3))
    c = p.campur(p.h("MULTIPLY", jendela, p.h("LESS_THAN", nz, .3)), c, (.03, .035, .04))
    return p.selesai(Base_Color=c, Roughness=.78, Emission_Color=(1.0, .55, .24), Emission_Strength=p.h("MULTIPLY", nyala, 1.6))


rk = np.random.default_rng(31)
v, f, ac = [], [], []
BLOK = 15.5
ISI = np.array(BESAR)
n_rumah = 0
sudut = .20
cs, sn = math.cos(sudut), math.sin(sudut)
for bx in np.arange(-430, 560, BLOK):
    for by in np.arange(-430, 520, BLOK):
        cx, cy = 70 + bx * cs - by * sn, 50 + bx * sn + by * cs
        d = math.hypot(cx - 70, cy - 50)
        if d > 470 or math.hypot(cx, cy) < 66 or math.hypot(cx - SENAYAN.x, cy - SENAYAN.y) < 42:
            continue
        n = 15 if d < 170 else 11 if d < 300 else 7
        for _ in range(n):
            u, w = rk.uniform(-BLOK / 2 + 1.6, BLOK / 2 - 1.6, 2)
            x, y = cx + u * cs - w * sn, cy + u * sn + w * cs
            a, b = rk.uniform(1.1, 2.6), rk.uniform(1.1, 2.9)
            h = float(rk.choice([rk.uniform(1.0, 2.6), rk.uniform(2.6, 5.5), rk.uniform(6, 13)], p=[.72, .23, .05]))
            if (np.hypot(ISI[:, 0] - x, ISI[:, 1] - y) < ISI[:, 2] + 1.8).any() or not bebas(x, y, h, 2, 5):
                continue
            t0 = sudut + rk.choice([0, math.pi / 2]) + rk.normal(0, .03)
            c0, s0 = math.cos(t0), math.sin(t0)
            pt = [(x + p * c0 - q * s0, y + p * s0 + q * c0) for p, q in ((-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2))]
            k = len(v)
            v += [(*p, 0) for p in pt] + [(*p, h) for p in pt]
            f += [(k, k + 1, k + 5, k + 4), (k + 1, k + 2, k + 6, k + 5), (k + 2, k + 3, k + 7, k + 6), (k + 3, k, k + 4, k + 7)]
            if h < 3 and rk.random() < .7:                       # atap pelana genting
                z = h + a * .34
                m1, m2 = tuple((np.array(pt[0]) + pt[1]) / 2), tuple((np.array(pt[2]) + pt[3]) / 2)
                v += [(*m1, z), (*m2, z)]
                f += [(k + 4, k + 8, k + 9, k + 7), (k + 8, k + 5, k + 6, k + 9), (k + 4, k + 5, k + 8), (k + 6, k + 7, k + 9)]
                ac += [rk.uniform(0, .46)] * 10
            else:
                f.append((k + 4, k + 5, k + 6, k + 7))
                ac += [rk.uniform(.46, 1)] * 8
            n_rumah += 1
me = bpy.data.meshes.new("Kota rendah")
me.from_pydata(v, [], f)
me.attributes.new("acak", "FLOAT", "POINT").data.foreach_set("value", np.array(ac, "f4"))
me.materials.append(bahan_kota())
s.collection.objects.link(bpy.data.objects.new("Kota rendah", me))
print("RUMAH", n_rumah, "titik", len(v), flush=True)


def tanah():
    """Tanah dengan jalan berpola blok yang sama dengan deretan rumah: aspal, marka, dan kendaraan malam-senja."""
    p = LM.P("Kota | Tanah dan jalan")
    pos = p.n("ShaderNodeNewGeometry").outputs["Position"]
    q = p.n("ShaderNodeSeparateXYZ", {0: pos}).outputs
    X, Y = p.h("SUBTRACT", q[0], 70.0), p.h("SUBTRACT", q[1], 50.0)
    a = p.h("ADD", p.h("MULTIPLY", X, cs), p.h("MULTIPLY", Y, sn))
    b = p.h("SUBTRACT", p.h("MULTIPLY", Y, cs), p.h("MULTIPLY", X, sn))
    jx, jy = (p.h("PINGPONG", p.h("ADD", x, BLOK / 2), BLOK / 2) for x in (a, b))      # 0 di tengah jalan
    aspal = p.halus(p.h("MINIMUM", jx, jy), .78, .84, 1.0, 0.0)
    marka = p.h("MULTIPLY", p.halus(p.h("MINIMUM", jx, jy), .025, .04, 1.0, 0.0), p.h("GREATER_THAN", p.h("FRACT", p.h("MULTIPLY", p.h("ADD", a, b), .55)), .45))
    n = p.derau(pos, .5, 8.0)
    halaman = p.campur(p.halus(n, .42, .60), (.055, .075, .030), (.20, .17, .13))
    foto = p.gambar("asphalt_02_diff", pos, .5) or p.campur(n, (.03, .03, .032), (.075, .073, .07))
    c = p.campur(aspal, halaman, foto)
    c = p.campur(p.h("MULTIPLY", marka, .7), c, (.5, .5, .47))
    return p.selesai(Base_Color=c, Roughness=p.campur(aspal, (.92, .92, .92), p.campur(p.halus(n, .4, .65), (.42, .42, .42), (.78, .78, .78))))


me = bpy.data.meshes.new("Tanah kota")
q = 2600
me.from_pydata([(-q, -q, -.02), (q, -q, -.02), (q, q, -.02), (-q, q, -.02)], [], [(0, 1, 2, 3)])
me.materials.append(tanah())
s.collection.objects.link(bpy.data.objects.new("Tanah kota", me))

# bukit plaza Senayan: dudukan landai dari tanah ke lantai plaza supaya arena tidak melayang
v, f = [], []
N = 96
for z, k in ((-.02, 34), (z_plaza * .55, 28.5), (z_plaza - .13, 24.5), (z_plaza - .10, 8)):
    v += [(SENAYAN.x + k * math.cos(2 * math.pi * i / N), SENAYAN.y + k * math.sin(2 * math.pi * i / N), z) for i in range(N)]
f = [(k * N + i, k * N + (i + 1) % N, (k + 1) * N + (i + 1) % N, (k + 1) * N + i) for k in range(3) for i in range(N)] + [tuple(range(3 * N, 4 * N))]
me = bpy.data.meshes.new("Taman Senayan")
me.from_pydata(v, [], f)
p = LM.P("Kota | Rumput")
pos = p.n("ShaderNodeNewGeometry").outputs["Position"]
me.materials.append(p.selesai(Base_Color=p.campur(p.halus(p.derau(pos, 1.1, 8.0), .35, .65), (.028, .055, .014), (.085, .115, .035)), Roughness=.95))
s.collection.objects.link(bpy.data.objects.new("Taman Senayan", me))

# pepohonan: instans pohon asli (Poly Haven, CC0) bila ada; kalau tidak, gumpalan daun
pohon = []
f_pohon = os.path.join(os.environ["KIC_TEKSTUR"], "island_tree_02.blend")
if os.path.exists(f_pohon):
    with bpy.data.libraries.load(f_pohon) as (a_, b_):
        b_.objects = [n for n in a_.objects if "LOD1" in n] or list(a_.objects)[:1]
    pohon = [o for o in b_.objects if o and o.type == "MESH"]
if not pohon:
    me = bpy.data.meshes.get("Kanopi Merdeka")
    print("POHON memakai gumpalan bawaan", flush=True)
else:
    lama = bpy.data.objects.get("Kanopi Merdeka")
    if lama:
        bpy.data.objects.remove(lama)
    titik = []
    for _ in range(9000):
        if len(titik) >= 1900:
            break
        w = r.random()
        if w < .40:                                              # Taman Merdeka
            x, y = r.uniform(-62, 62), r.uniform(-62, 62)
            if max(abs(x), abs(y)) < 25 or abs(x) < 3.4 or abs(y) < 3.4:
                continue
            z = 0
        elif w < .74:                                            # sekeliling Senayan
            a, d = r.uniform(math.radians(142), math.radians(418)), r.uniform(20.5, 41)      # sisi kamera shot stadion dibiarkan terbuka
            x, y = SENAYAN.x + d * math.cos(a), SENAYAN.y + d * math.sin(a)
            z = max(0, z_plaza * min(1, max(0, (34 - d) / 9.5)) - .15)
        else:                                                    # di sela permukiman dekat jalur kamera
            e = r.choice(E)
            x, y, z = e.x + r.gauss(0, 34), e.y + r.gauss(0, 34), 0
            if math.hypot(x, y) < 64 or math.hypot(x - SENAYAN.x, y - SENAYAN.y) < 41 or (np.hypot(ISI[:, 0] - x, ISI[:, 1] - y) < ISI[:, 2] + .8).any():
                continue
        if bebas(x, y, z + 4.5, 1.2, 1.6):
            titik.append((x, y, z))
    tg = max(o.dimensions.z for o in pohon) or 1
    for x, y, z in titik:
        o = bpy.data.objects.new("Pohon", r.choice(pohon).data)
        k = r.uniform(2.6, 4.6) / tg
        o.location, o.rotation_euler.z, o.scale = (x, y, z), r.uniform(0, 6.28), (k * r.uniform(.9, 1.15), k * r.uniform(.9, 1.15), k)
        s.collection.objects.link(o)
    print("POHON", len(titik), "instans", flush=True)

# ---------------------------------------------------------------- LookDev
LD.cycles(s, 128)
LD.warna(s, -.35)
LD.langit(s, 12.0, 222.0)
LD.kabut(s, S_KOTA * 1.0, LD.KABUT, LD.ANISOTROPI, 420.0, (V((-480, -480, 0)), V((620, 600, 160))))
s.render.use_motion_blur, s.render.motion_blur_shutter, s.render.motion_blur_position = True, .5, "CENTER"
GR.warna(s)                                                       # grading yang sama dari awan sampai Senayan
GR.grading(s)
bebas_ = [(SENAYAN.x + d * math.cos(math.radians(q)), SENAYAN.y + d * math.sin(math.radians(q)), 1.7) for q in range(66, 137, 5) for d in (12, 15, 18)]
GB.atur(METER=S_KOTA, BEBAS=bebas_, MATAHARI=(8.0, 2.5))         # bidang pandang shot 3 dibiarkan terbuka
GB.suasana()
GB.langit(s, SHOT[2][2], s.frame_end)
bg = next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND")      # cahaya langit dinaikkan khusus di shot stadion supaya burung terbaca
for f, k in ((SHOT[2][2] - 1, bg.inputs[1].default_value), (SHOT[2][2], .50), (s.frame_end, .85)):
    bg.inputs[1].default_value = k
    bg.inputs[1].keyframe_insert("default_value", frame=f)
GB.akhir(s, compositor=False)
for o, *_ in SHOT:
    o.data.dof.aperture_fstop = 2.0 / S_KOTA
s.frame_set(1)
d = bpy.data.lights.new("Tepi hangat Senayan", "AREA")            # menjaga siluet burung terbaca saat mendarat
d.energy, d.color, d.size = 21000, (1, .56, .26), 9
o = bpy.data.objects.new("Tepi hangat Senayan", d)
s.collection.objects.link(o)
o.location = (125, 97, 25)
o.rotation_euler = (V((150, 120, 17)) - o.location).to_track_quat("-Z", "Y").to_euler()
o.light_linking.receiver_collection = bpy.data.collections.new("Hanya Garuda")
for x in hero.children_recursive:
    if x.type == "MESH":
        o.light_linking.receiver_collection.objects.link(x)

keluar = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
print("ISI", len(s.objects), "objek", flush=True)
if keluar:
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=keluar, compress=True)
    print("TERSIMPAN", keluar, flush=True)
