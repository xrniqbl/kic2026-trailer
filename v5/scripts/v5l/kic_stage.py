"""Garuda memutari arena KIC lalu melayang di atas piala, dengan satu kamera menerus: kejar, sapuan, orbit. Blender 4.2 - 5.x.

CARA PAKAI: buka scene stage berisi "Hero_Garuda" dan "Piala_KIC", lalu Scripting > Open > Run Script. Tidak memulai render.
Hasil: Stage_Flight_Path, Cam_Path, Cam_Target, KIC_Stage_Cam, dan lampu sorot. Aman dijalankan ulang.
Jalur burung dan kamera menyempit sendiri bila ada dinding, layar, rangka lampu, atau penonton di dekatnya.
Kepakan sayap memakai animasi rangka model Anda. Pita emas dan hujan bara dibuat bila kic_kolosal.py ada di folder yang sama.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.geometry import interpolate_bezier

BURUNG = ("Hero_Garuda", "Hero_Bird", "Garuda_Rig", "Garuda")
PIALA = ("Piala_KIC", "trophy3d", "Piala")
FRAME, FPS = 240, 24                 # semua waktu di bawah ditulis untuk 240 frame dan ikut meregang bila FRAME diubah
TIBA = 180                           # burung berhenti di atas piala
KEJAR, SAPU = 100, 170               # akhir bagian kejar, akhir bagian sapuan
MELAYANG = 4.0                       # meter dari puncak piala ke badan burung
RADIUS = (12.0, 13.0)                # jari-jari putaran terluar (x, y), meter
GESER = (0.0, -5.0)                  # pusat putaran terluar dari piala; -y = ke arah penonton
PUTARAN = 1.75                       # jumlah putaran sebelum masuk ke tengah
TINGGI = (9.0, 4.4)                  # tinggi awal dan tinggi saat memutar, dari lantai panggung
PENONTON = -90.0                     # arah penonton dari piala, derajat
MODEL_MENGHADAP = "+Y"               # arah kepala model saat rotasinya nol: +Y, -Y, +X, atau -X
TEGAK = 35.0                         # badan mendongak saat melayang, derajat
LENSA = 24.0
ORBIT = (180.0, 6.3, .70, 1.25)      # besar putaran (derajat), jari-jari, tinggi awal dan akhir kamera dari lantai
MIRING = .45                         # bagian kemiringan burung yang diikuti kamera
GETAR = 1.0
SELA = (.35, .70)                    # jarak aman ke benda lain: sayap, kamera (meter)
FSTOP = 2.8
ABAIKAN = ("beam", "fog", "pool", "haze", "volume")      # awalan nama benda tembus: berkas cahaya, asap
METER = 1.0                          # satuan scene per meter
NAMA = "KIC | Stage"


def atur(**kw):
    globals().update(kw)


# ================================================================ alat

def cari(nama):
    for n in nama:
        o = bpy.data.objects.get(n)
        if o:
            return o
    raise RuntimeError("Objek tidak ditemukan. Isi daftar nama di atas skrip: " + ", ".join(nama))


def anak(o):
    return [o, *o.children_recursive]


def ss(x, a=0.0, b=1.0):
    x = np.clip((np.asarray(x, "f8") - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def lembut(X, sigma):
    X = np.asarray(X, "f8")
    r = int(3 * sigma) + 1
    w = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    Y = np.pad(X.reshape(len(X), -1), ((r, r), (0, 0)), mode="reflect", reflect_type="odd")
    return np.stack([np.convolve(Y[:, i], w / w.sum(), "valid") for i in range(Y.shape[1])], 1).reshape(X.shape)


def kurva_f(blok, jalur, i=0):
    a = blok.animation_data or blok.animation_data_create()
    if not a.action:
        a.action = bpy.data.actions.new("Stage " + blok.name)
    if hasattr(a.action, "fcurve_ensure_for_datablock"):
        return a.action.fcurve_ensure_for_datablock(blok, jalur, index=i)
    return a.action.fcurves.find(jalur, index=i) or a.action.fcurves.new(jalur, index=i)


def kunci(blok, jalur, F, X):
    X, L = np.asarray(X, "f8").reshape(len(F), -1), []
    for i in range(X.shape[1]):
        c = kurva_f(blok, jalur, i)
        for m in list(c.modifiers):
            c.modifiers.remove(m)
        c.keyframe_points.clear()
        c.keyframe_points.add(len(F))
        c.keyframe_points.foreach_set("co", np.stack([F, X[:, i]], 1).ravel())
        for k in c.keyframe_points:
            k.interpolation, k.handle_left_type, k.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
        c.update()
        L.append(c)
    return L


def koleksi():
    k = bpy.data.collections.get(NAMA)
    if not k:
        k = bpy.data.collections.new(NAMA)
        bpy.context.scene.collection.children.link(k)
    return k


def baru(nama, data=None):
    o = bpy.data.objects.new(nama, data)
    koleksi().objects.link(o)
    return o


# ================================================================ kurva Bezier dan panjang busurnya

RES = 24


def bezier(nama, X, T):
    """Kurva Bezier melalui X dengan singgungan T (perpindahan per ruas). Mengembalikan objek dan contoh titiknya persis seperti Blender."""
    lama = bpy.data.curves.get(nama)
    if lama:
        bpy.data.curves.remove(lama)
    c = bpy.data.curves.new(nama, "CURVE")
    c.dimensions, c.resolution_u, c.use_path, c.path_duration = "3D", RES, True, FRAME
    s = c.splines.new("BEZIER")
    s.bezier_points.add(len(X) - 1)
    H = []
    for p, x, t in zip(s.bezier_points, X, T):
        p.co, p.handle_left_type, p.handle_right_type = x, "ALIGNED", "ALIGNED"
        p.handle_left, p.handle_right = V(x) - V(t) / 3, V(x) + V(t) / 3
        H.append((V(x), V(x) - V(t) / 3, V(x) + V(t) / 3))
    Q = [H[0][0]]
    for a, b in zip(H, H[1:]):
        Q += interpolate_bezier(a[0], a[2], b[1], b[0], RES + 1)[1:]
    Q = np.array([tuple(q) for q in Q])
    o = baru(nama, c)
    o.hide_render = True
    return o, Q, np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]


def lewat(nama, X, akhir=None):
    """Kurva Bezier melalui posisi per frame X. Mengembalikan objek kurva, posisi 0-1 tiap frame, dan panjangnya."""
    a = akhir or len(X) - 1
    n = np.unique(np.r_[np.arange(0, a, 6), a])
    T = np.gradient(X, axis=0)[n] * np.gradient(n.astype("f8"))[:, None]
    if akhir:
        T[-1] = (X[n[-1]] - X[n[-2]]) * .5
    o, Q, L = bezier(nama, X[n], T)
    u = np.interp(np.arange(len(X)), n, np.arange(len(n))) * RES
    return o, np.interp(u, np.arange(len(Q)), L) / L[-1], L[-1]


def ikut(o, jalan, F, u):
    """Follow Path dengan posisi (0-1) yang dikunci tiap frame."""
    for c in [c for c in o.constraints if c.type in ("FOLLOW_PATH", "TRACK_TO")]:
        o.constraints.remove(c)
    c = o.constraints.new("FOLLOW_PATH")
    c.name, c.target, c.use_fixed_location, c.use_curve_follow = "Follow Path", jalan, True, False
    kunci(o, 'constraints["Follow Path"].offset_factor', F, u)
    return c


# ================================================================ ruang kosong

class Ruang:
    """Sinar ke benda padat di scene. Burung, piala, asap, dan berkas cahaya disembunyikan selama pengukuran."""

    def __init__(self, s, *lewati):
        self.s, self.sembunyi = s, []
        L = {x for o in lewati for x in anak(o)}
        for o in s.objects:
            tembus = o.type in ("MESH", "CURVE") and (o.name.lower().startswith(ABAIKAN) or o.display_type == "WIRE" or self.asap(o))
            if (o in L or tembus or o.hide_render) and not o.hide_viewport:
                o.hide_viewport = True
                self.sembunyi.append(o)
        bpy.context.view_layer.update()
        self.dg = bpy.context.evaluated_depsgraph_get()

    @staticmethod
    def asap(o):
        M = [m for m in o.data.materials if m and m.use_nodes and m.node_tree]
        K = [n for m in M for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"]
        return bool(K) and all(n.inputs["Volume"].is_linked and not n.inputs["Surface"].is_linked for n in K)

    def jarak(self, p, arah, maks=80.0):
        ok, q, *_ = self.s.ray_cast(self.dg, V(p), V(arah).normalized(), distance=maks * METER)
        return (q - V(p)).length if ok else maks * METER

    def selesai(self):
        for o in self.sembunyi:
            o.hide_viewport = False
        bpy.context.view_layer.update()


class Halangan:
    """Benda padat sebagai kotak; benda yang mengelilingi arena (cangkang gedung) sebagai permukaan mesh."""

    def __init__(self, dg, tengah):
        A, self.kulit = [], []
        for i in dg.object_instances:
            o = i.object
            if o.type not in ("MESH", "CURVE", "FONT"):
                continue
            W = np.array([tuple(i.matrix_world @ V(b)) for b in o.bound_box])
            lo, hi = W.min(0), W.max(0)
            if np.all(lo < tengah) and np.all(tengah < hi):
                if o.type == "MESH":
                    M = i.matrix_world.copy()
                    self.kulit.append(BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]))
            elif (hi - lo).max() > .02 * METER:
                A.append((lo, hi))
        self.lo, self.hi = np.array([a[0] for a in A]).reshape(-1, 3), np.array([a[1] for a in A]).reshape(-1, 3)

    def dorong(self, T, sela, badan=None):
        """Geseran terkecil yang mengeluarkan titik T (n x 3) dari semua benda. badan = titik yang harus tetap di sisi asalnya."""
        D = [np.zeros(3)]
        k = np.all(self.lo - sela < T.max(0), 1) & np.all(self.hi + sela > T.min(0), 1)
        for lo, hi in zip(self.lo[k] - sela, self.hi[k] + sela):
            q = T[np.all(T > lo, 1) & np.all(T < hi, 1)]
            if len(q):
                turun, naik = (q - lo).max(0), (hi - q).max(0)       # geser semua titik ke sisi terdekat
                if badan is not None and np.any((badan < lo) | (badan > hi)):
                    turun, naik = np.full(3, 1e9), np.full(3, 1e9)   # sayap yang sudah tembus ditarik balik ke sisi badan
                    for j in range(3):
                        a, b = [i for i in range(3) if i != j]
                        w = T[(T[:, a] > lo[a]) & (T[:, a] < hi[a]) & (T[:, b] > lo[b]) & (T[:, b] < hi[b])][:, j]
                        if badan[j] < lo[j]:
                            turun[j] = w.max() - lo[j]
                        elif badan[j] > hi[j]:
                            naik[j] = hi[j] - w.min()
                j = int(np.minimum(turun, naik).argmin())
                d = np.zeros(3)
                d[j] = naik[j] if naik[j] < turun[j] else -turun[j]
                D.append(d)
        for b in self.kulit:
            for p in T[::3]:
                q, _, _, jauh = b.find_nearest(V(p), sela)
                if q and jauh > 1e-6:
                    D.append(np.array(V(p) - q) * (sela / jauh - 1))
        D = np.array(D)
        return D.max(0) + D.min(0)


def titik_burung(s, F, burung):
    """Contoh titik mesh burung tiap frame, relatif terhadap badan dan sudah berskala."""
    X = []
    for f in F:
        s.frame_set(int(f))
        dg = bpy.context.evaluated_depsgraph_get()
        M = burung.matrix_world
        balik, L = Matrix.LocRotScale(M.translation, M.to_quaternion(), None).inverted(), []
        for o in anak(burung):
            if o.type == "MESH":
                e = o.evaluated_get(dg)
                m = e.to_mesh()
                q = np.empty(len(m.vertices) * 3, "f4")
                m.vertices.foreach_get("co", q)
                e.to_mesh_clear()
                q = q.reshape(-1, 3)
                q = np.concatenate([q[::max(1, len(q) // 1200)], q[q.argmin(0)], q[q.argmax(0)]])
                N = np.array(balik @ e.matrix_world)
                L.append(q @ N[:3, :3].T + N[:3, 3])
        X.append(np.concatenate(L))
    return X


def ukuran(s, burung, piala):
    """Pusat piala, puncak piala, dan bentang sayap terlebar."""
    bpy.context.view_layer.update()
    W = [o.matrix_world @ V(b) for o in anak(piala) if o.type in ("MESH", "CURVE") for b in o.bound_box]
    if not W:
        raise RuntimeError("Piala tidak berisi mesh")
    lo, hi = V([min(w[i] for w in W) for i in range(3)]), V([max(w[i] for w in W) for i in range(3)])
    lebar, f0 = 0, s.frame_current
    for f in np.linspace(1, FRAME, 25):
        s.frame_set(int(f))
        dg = bpy.context.evaluated_depsgraph_get()
        balik = burung.matrix_world.to_quaternion().inverted()
        for o in anak(burung):
            if o.type == "MESH":
                e = o.evaluated_get(dg)
                X = [(balik @ (e.matrix_world @ V(b))) for b in e.bound_box]
                lebar = max(lebar, *(max(x[i] for x in X) - min(x[i] for x in X) for i in (0, 1)))
    s.frame_set(f0)
    return V(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 0)), hi.z, lebar


# ================================================================ 1. jalur burung

def spiral(R, pusat, lantai, tuju, bentang):
    """Titik kendali: atas belakang arena, memutar, menyempit, lalu masuk ke atas piala."""
    m = METER
    n = max(12, round(PUTARAN * 14))
    u = np.linspace(0, 1, n)
    sudut = math.radians(PENONTON) + u * PUTARAN * 2 * math.pi
    luas = .13 + .87 * (1 - ss(u, .50, 1.0))
    X = []
    for t, k, w in zip(sudut, luas, u):
        c = pusat + V((GESER[0], GESER[1], 0)) * m * float(1 - ss(w, .45, .95))
        a, b = RADIUS[0] * m * k, RADIUS[1] * m * k
        d = V((a * math.cos(t), b * math.sin(t), 0))
        z = lantai + m * TINGGI[0] + (m * (TINGGI[1] - TINGGI[0])) * float(ss(w, 0, .34))
        z += (tuju.z + .10 * bentang - z) * float(ss(w, .62, 1.0))
        # sisi luar sayap naik saat berbelok: ukur ruang di tiga ketinggian
        bebas = min(R.jarak(c + V((0, 0, z + h * bentang)), d) for h in (-.08, .10, .32))
        r = min(d.length, max(.18 * bentang, bebas - .50 * bentang))
        X.append(c + d.normalized() * r + V((0, 0, z)))
    X = lembut(np.array([tuple(x) for x in X]), .8)
    X = np.concatenate([X, [tuple(tuju)]])
    T = np.gradient(X, axis=0)
    T[-1] = (X[-1] - X[-2]) * .8
    return X, T


def waktu_terbang(F, K):
    """Laju tetap, lalu mengerem halus sampai nol tepat di TIBA."""
    a, b = 1 + (108 - 1) * K, 1 + (TIBA - 1) * K
    v = 1 / ((a - 1) + (b - a) / 3)
    x = np.clip((F - a) / (b - a), 0, 1)
    return np.minimum(1.0, np.where(F < a, v * (F - 1), v * (a - 1) + v * (b - a) / 3 * (1 - (1 - x) ** 3)))


def arah_burung(F, P, D, K, mata):
    """Rotasi dunia tiap frame: menukik ikut jalur, miring di belokan, lalu tegak menghadap penonton dan sedikit menoleh ke kamera."""
    acc = lembut(np.gradient(np.gradient(P, axis=0), axis=0) * FPS ** 2, 5 * K)
    diam = ss(F, 1 + 146 * K, 1 + 184 * K)
    Q, miring = [], []
    dasar = {"+Y": 0, "-Y": math.pi, "+X": math.pi / 2, "-X": -math.pi / 2}[MODEL_MENGHADAP]
    depan = math.radians(PENONTON)
    for i in range(len(F)):
        f = V(D[i]).normalized()
        g = V((0, 0, 9.8 * METER))
        naik = g + V(acc[i]) * .8
        samping = f.cross(naik).normalized()
        datar = f.cross(V((0, 0, 1))).normalized()
        b = math.copysign(min(math.radians(55), samping.angle(datar, 0)), -samping.z)
        naik = datar.cross(f)
        x = Matrix.Rotation(b, 3, f) @ datar
        q = Matrix((x, f, x.cross(f))).transposed().to_quaternion()
        ke = V(mata[i]) - V(P[i])
        beda = (math.atan2(ke.y, ke.x) - depan + math.pi) % (2 * math.pi) - math.pi
        h = depan + max(-1.0, min(1.0, .5 * beda)) * float(ss(F[i], 1 + 160 * K, 1 + 190 * K))
        t = math.radians(TEGAK)
        fh = V((math.cos(h) * math.cos(t), math.sin(h) * math.cos(t), math.sin(t)))
        xh = V((math.sin(h), -math.cos(h), 0))
        q = q.slerp(Matrix((xh, fh, xh.cross(fh))).transposed().to_quaternion(), float(diam[i]))
        miring.append(b * (1 - float(diam[i])))
        q = q @ Quaternion((0, 0, 1), dasar)
        if Q and Q[-1].dot(q) < 0:
            q.negate()
        Q.append(q)
    X = lembut(np.array([tuple(q) for q in Q]), 3 * K)
    return X / np.linalg.norm(X, axis=1)[:, None], lembut(np.array(miring), 5 * K)


# ================================================================ 2. kamera

def lintasan_kamera(R, H, F, P, D, K, pusat, lantai, puncak, tuju, bentang):
    """Posisi kamera tiap frame, dihitung melingkari piala supaya perpindahan antarbagian tidak pernah memotong piala."""
    m, w = METER, bentang
    datar = D * [1, 1, 0]
    datar = lembut(datar / np.maximum(1e-6, np.linalg.norm(datar, axis=1))[:, None], 4 * K)
    dalam = np.stack([-datar[:, 1], datar[:, 0], np.zeros(len(F))], 1)
    A = P - datar * (.80 * w) + dalam * (.30 * w) + np.array([0, 0, .13 * w])
    c = A - np.array(pusat)
    sa, ra, za = np.unwrap(np.arctan2(c[:, 1], c[:, 0])), np.hypot(c[:, 0], c[:, 1]), A[:, 2]
    k, j = 1 + (KEJAR - 1) * K, 1 + (SAPU - 1) * K
    besar = math.radians(ORBIT[0])
    x = (F - j) / (FRAME - j)
    g = np.where(x < 0, 1.3 * x, 1.3 * x - .3 * x * x)
    tengah = math.radians(PENONTON)                                  # orbit berpusat di sisi penonton
    mulai = tengah - besar / 2
    i = min(len(F) - 1, int(k) - 1)
    laju = (sa[i] - sa[i - int(12 * K)]) / int(12 * K)
    sa = np.where(F <= F[i], sa, sa[i] + laju * (F - F[i]))
    ra, za = np.where(F <= F[i], ra, ra[i]), np.where(F <= F[i], za, za[i])
    while mulai < sa[i] + math.radians(200):                         # selalu mendahului burung, tidak pernah berbalik arah
        mulai += 2 * math.pi
    so = mulai + besar * g
    t = ss(F, k, j)
    sd = sa[i] + (sa - sa[i]) * (1 - t) + (so - sa[i]) * t
    # pertahankan arah putar: haluskan dan paksa selalu maju
    sd = lembut(np.maximum.accumulate(lembut(np.where(F <= k, sa, sd), 5 * K)), 3 * K)
    ro, zo = ORBIT[1] * m, lantai + m * (ORBIT[2] + (ORBIT[3] - ORBIT[2]) * ss(F, j, FRAME))
    r = ra + (ro - ra) * ss(F, k, j)
    z = za + (zo - za) * ss(F, k - 4 * K, k + .72 * (j - k))
    for i in range(len(F)):
        d = V((math.cos(sd[i]), math.sin(sd[i]), 0))
        p = V((pusat.x, pusat.y, z[i])) + d * 1.6 * m
        r[i] = min(r[i], max(2.6 * m, 1.6 * m + min(R.jarak(p + V((0, 0, h)), d) for h in (-.15 * m, .25 * m)) - .8 * m))
        z[i] = max(z[i], z[i] + .40 * m - R.jarak(V((pusat.x, pusat.y, z[i])) + d * r[i], (0, 0, -1)))
    r, z = lembut(r, 5 * K), lembut(z, 4 * K)
    C = np.stack([pusat.x + r * np.cos(sd), pusat.y + r * np.sin(sd), z], 1)
    for _ in range(14):                                              # jauhkan dari meja, kursi, dan penonton
        g = np.array([H.dorong(c[None], SELA[1] * m) for c in C])
        if np.abs(g).max() < .02 * m:
            break
        C = C + lembut(g, 4 * K) * 1.35
        C[:, 2] = np.maximum(C[:, 2], lantai + .5 * m)
    C = lembut(C, 2.5 * K)
    # sasaran: burung, lalu titik tengah antara piala dan burung
    t = ss(F, k, 1 + 184 * K)[:, None]
    tg = np.array([pusat.x, pusat.y, (puncak - .5 * m + tuju.z + .12 * w) / 2])
    Tj = lembut(P * (1 - t) + tg * t, 2 * K)
    jauh = np.hypot(C[:, 0] - pusat.x, C[:, 1] - pusat.y)
    atas, bawah = np.arctan2(tuju.z + .36 * w - C[:, 2], jauh), np.arctan2(puncak - 1.3 * m - C[:, 2], jauh)
    muat = 10.125 / np.tan(np.clip((atas - bawah) / 2 * 1.06, .1, 1.2))      # lensa yang memuat piala sekaligus burung
    lensa = LENSA + (np.clip(muat, 17, 30) - LENSA) * ss(F, k + 20 * K, j + 6 * K)
    return C, Tj, lembut(lensa, 5 * K)


def pasang_kamera(s, F, K, C, Tj, lensa, miring, P, bentang):
    """KIC_Stage_Cam mengikuti Cam_Path dan mengarah ke Cam_Target. Kemiringan datang dari sumbu Z Cam_Target."""
    d = bpy.data.cameras.get("KIC_Stage_Cam") or bpy.data.cameras.new("KIC_Stage_Cam")
    d.animation_data_clear()
    cam = baru("KIC_Stage_Cam", d)
    jalan, u, _ = lewat("Cam_Path", C)
    ikut(cam, jalan, F, u)
    e = baru("Cam_Target")
    e.empty_display_type, e.empty_display_size, e.rotation_mode = "SPHERE", .4 * METER, "QUATERNION"
    U, lama = [], None
    for c, t, b in zip(C, Tj, miring):
        a = (V(t) - V(c)).normalized()
        naik = Matrix.Rotation(b * MIRING, 3, a) @ V((0, 0, 1))
        q = V((0, 0, 1)).rotation_difference(naik)
        if lama and lama.dot(q) < 0:
            q.negate()
        lama = q
        U.append(tuple(q))
    G = kunci(e, "location", F, Tj)
    kunci(e, "rotation_quaternion", F, U)
    t = cam.constraints.new("TRACK_TO")
    t.target, t.track_axis, t.up_axis, t.use_target_z = e, "TRACK_NEGATIVE_Z", "UP_Y", True
    kunci(d, "lens", F, lensa)
    H = kunci(cam, "location", F[[0, -1]], np.zeros((2, 3)))
    # guncangan tipis, memuncak ketika burung paling dekat dengan kamera
    jarak = np.linalg.norm(C - P, axis=1)
    dekat = int(F[int(np.argmin(jarak[:int(TIBA * K)]))])
    for L_, kuat in ((H, .010 * METER), (G, .016 * METER)):
        for i, c in enumerate(L_):
            for tahap, skala, kali in ((None, 11.0, 1.0), ((dekat - 16 * K, dekat + 20 * K), 3.4, 3.2)):
                x = c.modifiers.new("NOISE")
                x.scale, x.phase, x.depth, x.strength = skala * (1 + .17 * i), 13.7 * i + (5 if L_ is G else 0), 1, 2 * kuat * kali * GETAR
                if tahap:
                    x.use_restricted_range, x.frame_start, x.frame_end = True, *tahap
                    x.blend_in = x.blend_out = 14 * K
    d.sensor_width, d.clip_start, d.clip_end = 36, .05 * METER, 500 * METER
    d.dof.use_dof, d.dof.focus_object, d.dof.aperture_fstop, d.dof.aperture_blades = True, e, FSTOP / METER, 9
    s.camera = cam
    return cam, e, dekat, jarak


# ================================================================ 3. lampu dan efek

def lampu(s, R, pusat, lantai, tuju, piala, burung, ada_asap):
    """Dua sorot ke piala dari depan atas (tidak terhalang burung yang melayang), tiga follow-spot ke burung."""
    m = METER
    a = math.radians(PENONTON)
    titik = baru("Titik piala")
    titik.empty_display_size = .2 * m
    titik.location = (pusat.x, pusat.y, piala - .5 * m)
    z = lantai + min(11.0 * m, R.jarak((pusat.x, pusat.y, tuju.z), (0, 0, 1)) + tuju.z - lantai - .6 * m)
    for i, (sudut, jauh, sasaran, warna, watt, lebar) in enumerate(((-28, 7.5, titik, (1.0, .78, .45), 5200, 13), (28, 7.5, titik, (1.0, .78, .45), 5200, 13),
                                                                   (-62, 9.5, burung, (1.0, .86, .66), 9000, 34), (62, 9.5, burung, (.55, .78, 1.0), 9000, 34), (180, 4.0, burung, (1.0, .60, .26), 7000, 48))):
        d = bpy.data.lights.new(f"Sorot stage {i + 1}", "SPOT")
        d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = watt * m * m, warna, math.radians(lebar), .45, .12 * m
        d.volume_factor = 1.6
        o = baru(d.name, d)
        o.location = (pusat.x + jauh * m * math.cos(a + math.radians(sudut)), pusat.y + jauh * m * math.sin(a + math.radians(sudut)), z)
        t = o.constraints.new("TRACK_TO")
        t.target, t.track_axis, t.up_axis = sasaran, "TRACK_NEGATIVE_Z", "UP_Y"
    if not ada_asap:                                                 # udara tipis supaya berkas lampu terlihat
        M = bpy.data.materials.get("Stage | Udara") or bpy.data.materials.new("Stage | Udara")
        M.use_nodes = True
        t = M.node_tree
        t.nodes.clear()
        v, k = t.nodes.new("ShaderNodeVolumePrincipled"), t.nodes.new("ShaderNodeOutputMaterial")
        v.inputs["Density"].default_value, v.inputs["Anisotropy"].default_value = .012 / m, .5
        t.links.new(v.outputs[0], k.inputs["Volume"])
        me = bpy.data.meshes.new("Stage udara")
        x, y = 22 * m, 24 * m
        me.from_pydata([(pusat.x + i * x, pusat.y + GESER[1] * m + j * y, h) for h in (lantai - 2 * m, lantai + 14 * m) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        me.materials.append(M)
        baru("Stage udara", me).display_type = "WIRE"


def efek(s, F, K, burung, pusat, puncak, tuju, bentang):
    """Pita emas dari ujung sayap, bara emas, dan percik holografik yang jatuh ke piala."""
    tempat = [os.path.dirname(bpy.path.abspath(t.filepath)) for t in bpy.data.texts if t.filepath] + [os.path.dirname(os.path.abspath(globals().get("__file__", "")))]
    sys.path[:0] = [p for p in tempat if os.path.exists(os.path.join(p, "kic_kolosal.py")) and p not in sys.path]
    try:
        import kic_kolosal as KO
    except ImportError:
        print("EFEK dilewati: kic_kolosal.py tidak ada di folder yang sama")
        return
    KO.atur(NAMA=NAMA)
    s.frame_set(int(F[len(F) // 3]))
    lebar, uj, U = 0, (0, 0), []
    for f in F[::9]:
        s.frame_set(int(f))
        q = KO.ukur(burung, burung)
        a = 0 if np.ptp(q[:, 0]) >= np.ptp(q[:, 1]) else 1
        if np.ptp(q[:, a]) > lebar:
            lebar, uj = np.ptp(q[:, a]), (int(q[:, a].argmax()), int(q[:, a].argmin()))
    for f in F:
        s.frame_set(int(f))
        U.append(KO.ukur(burung)[list(uj)])
    j, b = bentang / 2, 1 + (TIBA - 1) * K
    KO.pita(F, np.array(U), int(b), METER * .5, j)
    r = np.random.default_rng(8)
    for nama, n, muda, tua, kuat in (("Bara emas", 1500, (1.0, .56, .15), (1.0, .14, .02), 22.0), ("Percik holografik", 700, (.45, .92, 1.0), (.40, .20, 1.0), 16.0)):
        a, d = r.uniform(0, 2 * math.pi, n), np.sqrt(r.random(n)) * .42 * bentang
        v = np.stack([pusat.x + d * np.cos(a), pusat.y + d * np.sin(a), tuju.z + r.uniform(-.12, .20, n) * bentang], 1)
        ke = np.stack([-np.cos(a) * d, -np.sin(a) * d, np.zeros(n)], 1) * .022 + r.normal(0, .006, (n, 3)) * METER
        KO.butiran(nama, v, r.uniform(b - 22 * K, FRAME - 4, n), r.uniform(48, 84, n), ke, METER * r.uniform(.006, .022, n), KO.bahan_pita("Stage | " + nama, muda, tua, kuat), -.0011 * METER, METER, j)
    print("EFEK pita, bara, dan percik terpasang")


# ================================================================ jalankan

def utama():
    s = bpy.context.scene
    burung, piala = cari(BURUNG), cari(PIALA)
    K = (FRAME - 1) / 239
    lama = bpy.data.collections.get(NAMA)
    if lama:
        D = [o.data for o in lama.objects if o.data]
        bpy.data.batch_remove(list(lama.objects))
        bpy.data.batch_remove([d for d in D if d.users == 0])
    bpy.data.batch_remove([a for a in bpy.data.actions if a.name.startswith("Stage ") and not a.users])
    s.frame_start, s.frame_end, s.render.fps, s.render.fps_base = 1, FRAME, FPS, 1
    F = np.arange(1, FRAME + 1, dtype="f8")
    pusat, puncak, bentang = ukuran(s, burung, piala)
    tuju = V((pusat.x, pusat.y, puncak + MELAYANG * METER))
    ada_asap = any(o.type == "MESH" and not o.hide_render and Ruang.asap(o) for o in s.objects)
    Lb = titik_burung(s, F, burung)
    R = Ruang(s, burung, piala)
    try:
        lantai = min(puncak, max(puncak - R.jarak((pusat.x + 2.5 * METER * math.cos(a), pusat.y + 2.5 * METER * math.sin(a), puncak), (0, 0, -1), 6) for a in np.linspace(0, 5.5, 8)))
        X, T = spiral(R, pusat, lantai, tuju, bentang)
        _j, Q, L = bezier("Stage_Flight_Path", X, T)
        bpy.data.objects.remove(_j)
        H = Halangan(R.dg, np.array(tuju))
        W = np.array([tuple(o.matrix_world @ V(b)) for o in anak(piala) if o.type in ("MESH", "CURVE") for b in o.bound_box])
        H.lo, H.hi = np.vstack([H.lo, W.min(0) - .35 * METER]), np.vstack([H.hi, W.max(0) + .35 * METER])      # piala ikut dihindari
        u = waktu_terbang(F, K)
        P = np.stack([np.interp(u * L[-1], L, Q[:, i]) for i in range(3)], 1)
        G = np.gradient(Q, L, axis=0)
        D = np.stack([np.interp(u * L[-1], L, G[:, i]) for i in range(3)], 1)
        # geser jalur sampai sayap yang sedang mengepak dan miring tidak menyentuh apa pun
        n = np.arange(0, int(1 + (TIBA - 1) * K))
        for _ in range(40):
            q, _m = arah_burung(F, P, D, K, P + [0, -8, 0])
            g = np.zeros((len(F), 3))
            for i, l in zip(n, Lb):
                g[i] = H.dorong(l @ np.array(Quaternion(q[i]).to_matrix()).T + P[i], SELA[0] * METER, P[i])
            if np.abs(g).max() < .03 * METER:
                break
            P = P + lembut(g, 5 * K) * 1.5 * (1 - ss(F, 1 + 166 * K, 1 + (TIBA - 1) * K))[:, None]
            v = lembut(np.gradient(P, axis=0), 2 * K)
            laju = np.linalg.norm(v, axis=1)[:, None]
            D = np.where(laju > .02 * METER, v / np.maximum(laju, 1e-9), D)
        sisa = float(np.abs(g).max())
        P = P + (np.array(tuju) - P) * ss(F, 1 + 168 * K, 1 + (TIBA - 1) * K)[:, None]
        jalan, u, panjang = lewat("Stage_Flight_Path", P, int(round((TIBA - 1) * K)))
        C, Tj, lensa = lintasan_kamera(R, H, F, P, D, K, pusat, lantai, puncak, tuju, bentang)
        lampu(s, R, pusat, lantai, tuju, puncak, burung, ada_asap)
    finally:
        R.selesai()
    # burung
    q, miring = arah_burung(F, P, D, K, C)
    burung.rotation_mode = "QUATERNION"
    ikut(burung, jalan, F, u)
    kunci(burung, "rotation_quaternion", F, q)
    naik = .022 * bentang * np.sin((F - (1 + (TIBA - 1) * K)) * 2 * math.pi / 40) * ss(F, 1 + 170 * K, 1 + 196 * K)
    kunci(burung, "location", F, np.stack([0 * F, 0 * F, naik], 1))
    cam, e, dekat, jarak = pasang_kamera(s, F, K, C, Tj, lensa, miring, P, bentang)
    efek(s, F, K, burung, pusat, puncak, tuju, bentang)
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .5
    s.frame_set(1)
    print(f"STAGE selesai: bentang {bentang / METER:.1f} m, jalur {panjang / METER:.0f} m, melayang di {(tuju.z - puncak) / METER:.1f} m di atas piala, burung terdekat ke kamera frame {dekat} ({jarak.min() / METER:.1f} m)")
    if sisa > .3 * METER:
        print("PERIKSA: ada ruang yang lebih sempit dari bentang sayap. Kecilkan RADIUS atau ubah TINGGI.")


if __name__ == "__main__":
    utama()
