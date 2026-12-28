"""Garuda kolosal: skala, berat gerak, kamera rendah, pita emas, bara, gelombang debu, dan bahan bulu. Blender 4.2 - 5.x, Cycles.

CARA PAKAI: buka scene yang berisi burung beranimasi Follow Path dan stadion, lalu Scripting > Open > Run Script.
Nama objek yang dikenali ada di BURUNG dan STADION. Tidak memulai render. Aman dijalankan ulang: ukuran dan waktu asli disimpan di objek burung.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector as V

BURUNG = ("Hero_Garuda", "Hero_Bird", "Garuda")
STADION = ("Tennis_Indoor_Senayan", "Tennis Indoor Senayan", "Tennis Indoor")
AWAN = ("Cumulus", "Awan", "Cloud")
HINDARI = ("Monas",)         # tugu yang dilewati di atasnya; jalur dinaikkan bila sayap akan menyentuhnya
RASIO = 1.2                 # bentang sayap dibanding lebar atap stadion
LAMBAT = 2.0                # pengali durasi semua gerak; 2 = kepakan dua kali lebih lambat
TAHAN = 24                  # frame tambahan untuk diam setelah gerak terakhir
METER = None                # satuan scene per meter; None = dihitung dari lebar atap 66 m
POTONG = None               # (frame potong 1, frame potong 2) sesudah diperlambat; None = otomatis
LENSA = (26.0, 24.0, 28.0)  # shot awan, kota, stadion (mm)
SUDUT_AWAN = 249.0          # arah kamera dari burung di shot awan, derajat
SUDUT_STADION = (118.0, 84.0)        # arah kamera dari stadion, awal dan akhir shot 3
GETAR = 1.0                 # pengali guncangan kamera
SHUTTER = 0.5
NAMA = "KIC | Kolosal"
BENIH = 5


def atur(**kw):
    globals().update(kw)


# ================================================================ alat

def cari(nama, wajib=True):
    for n in nama:
        o = bpy.data.objects.get(n) or bpy.data.collections.get(n)
        if o:
            return o
    if wajib:
        raise RuntimeError("Objek tidak ditemukan. Isi daftar nama di atas skrip: " + ", ".join(nama))


def keluarga(o):
    return [x for x in (o.all_objects if isinstance(o, bpy.types.Collection) else (o, *o.children_recursive)) if x.type == "MESH"]


def koleksi():
    k = bpy.data.collections.get(NAMA)
    if not k:
        k = bpy.data.collections.new(NAMA)
        bpy.context.scene.collection.children.link(k)
    return k


def kurva(blok, jalur, i=0):
    """F-curve untuk satu properti, di Blender 4 maupun 5."""
    a = blok.animation_data or blok.animation_data_create()
    if not a.action:
        a.action = bpy.data.actions.new("Kolosal " + blok.name)
    if hasattr(a.action, "fcurve_ensure_for_datablock"):
        return a.action.fcurve_ensure_for_datablock(blok, jalur, index=i)
    return a.action.fcurves.find(jalur, index=i) or a.action.fcurves.new(jalur, index=i)


def semua_kurva(act):
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    return [c for l in act.layers for q in l.strips for b in q.channelbags for c in b.fcurves]


def kunci(blok, jalur, F, nilai, interp="LINEAR"):
    nilai = np.asarray(nilai, "f8").reshape(len(F), -1)
    L = []
    for i in range(nilai.shape[1]):
        c = kurva(blok, jalur, i)
        for m in list(c.modifiers):
            c.modifiers.remove(m)
        c.keyframe_points.clear()
        c.keyframe_points.add(len(F))
        c.keyframe_points.foreach_set("co", np.stack([F, nilai[:, i]], 1).ravel())
        for k in c.keyframe_points:
            k.interpolation = interp
        c.update()
        L.append(c)
    return L


def ss(x, a=0.0, b=1.0):
    x = np.clip((np.asarray(x, "f8") - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def lembut(X, sigma):
    X = np.asarray(X, "f8")
    r = int(3 * sigma) + 1
    w = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    Y = np.pad(X.reshape(len(X), -1), ((r, r), (0, 0)), mode="edge")
    return np.stack([np.convolve(Y[:, i], w / w.sum(), "valid") for i in range(Y.shape[1])], 1).reshape(X.shape)


class P:
    """Pembuat simpul bahan."""

    def __init__(self, nama):
        self.m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.t.animation_data_clear()

    def n(self, jenis, masuk=None, **atur_):
        x = self.t.nodes.new(jenis)
        k = len(self.t.nodes)
        x.location = (200 * (k % 14), -280 * (k // 14))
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

    def vek(self, op, a, b=(0, 0, 0), hasil=0):
        return self.n("ShaderNodeVectorMath", {0: a, 1: b}, operation=op).outputs[hasil]

    def skala(self, a, k):
        x = self.n("ShaderNodeVectorMath", {0: a}, operation="SCALE")
        self.isi(x.inputs["Scale"], k)
        return x.outputs[0]

    def halus(self, v, a, b, c=0.0, d=1.0):
        x = self.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for k, q in (("Value", v), ("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            self.isi(x.inputs[k], q)
        return x.outputs[0]

    def derau(self, pos, skala, detail=6.0, kasar=.6, hasil=0):
        return self.n("ShaderNodeTexNoise", {"Vector": pos, "Scale": skala, "Detail": detail, "Roughness": kasar}).outputs[hasil]

    def pisah(self, v):
        return self.n("ShaderNodeSeparateXYZ", {0: v}).outputs

    def nilai(self, nama, F, x):
        """Angka yang berubah tiap frame."""
        n = self.n("ShaderNodeValue")
        n.name = n.label = nama
        kunci(self.t, f'nodes["{nama}"].outputs[0].default_value', F, x)
        return n.outputs[0]

    def titik(self, nama, F, X):
        return self.n("ShaderNodeCombineXYZ", {i: self.nilai(f"{nama} {'xyz'[i]}", F, np.asarray(X)[:, i]) for i in range(3)}).outputs[0]


# ================================================================ 1. skala dan berat gerak

def ukur(o, induk=None):
    """Titik mesh (sesudah rangka) dalam ruang dunia, atau ruang `induk`."""
    dg = bpy.context.evaluated_depsgraph_get()
    L = []
    for x in keluarga(o):
        e = x.evaluated_get(dg)
        m = e.to_mesh()
        q = np.empty(len(m.vertices) * 3, "f4")
        m.vertices.foreach_get("co", q)
        e.to_mesh_clear()
        M = np.array((induk.matrix_world.inverted() if induk else Matrix.Identity(4)) @ e.matrix_world)
        L.append(q.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(L)


def atap(stadion):
    """(pusat, lebar, puncak, dasar, jari-jari) atap dalam satuan scene."""
    L = keluarga(stadion)
    A = [o for o in L if any(k in o.name.lower() for k in ("atap membran", "roof"))] or [o for o in L if "atap" in o.name.lower()] or L
    o = max(A, key=lambda x: x.dimensions.x * x.dimensions.y)
    B = [V(b) for b in o.bound_box]
    sk = o.matrix_world.to_scale()
    p, l = [(max(b[i] for b in B) - min(b[i] for b in B)) * abs(sk[i]) for i in (0, 1)]
    W = [o.matrix_world @ b for b in B]
    c = sum(W, V()) / 8
    zmin = min((x.matrix_world @ V(b)).z for x in L for b in x.bound_box)
    return V((c.x, c.y, 0)), min(p, l), max(w.z for w in W), zmin, .5 * (p + l) / 2


def lepas(burung, jalur):
    """Hapus kunci sebuah properti."""
    a = burung.animation_data and burung.animation_data.action
    for c in [c for c in semua_kurva(a) if c.data_path == jalur] if a else []:
        if hasattr(a, "fcurves"):
            a.fcurves.remove(c)
        else:
            for b in (b for l in a.layers for q in l.strips for b in q.channelbags):
                if c in list(b.fcurves):
                    b.fcurves.remove(c)
                    break


def simpan_asli(s, burung):
    """Catat posisi Follow Path yang asli sekali saja, supaya perhitungan ulang tidak menumpuk."""
    c = next((c for c in burung.constraints if c.type == "FOLLOW_PATH"), None)
    if not c or "kic_offset" in burung:
        return
    j = f'constraints["{c.name}"].offset_factor'
    F = np.arange(s.frame_start, s.frame_end + 1)
    if burung.animation_data and burung.animation_data.action and any(x.data_path == j for x in semua_kurva(burung.animation_data.action)):
        f = kurva(burung, j)
        o = [f.evaluate(x) for x in F]
    else:                                                            # Follow Path tanpa kunci: laju tetap sampai 85% durasi
        o = np.clip((F - F[0]) / (.85 * (F[-1] - F[0])), 0, 1).tolist()
    burung["kic_offset"], burung["kic_awal"] = [float(x) for x in o], int(F[0])


def perlambat(s, burung):
    """Regangkan semua aksi, penanda, dan rentang scene. Nilai pertama disimpan supaya aman diulang."""
    k = LAMBAT / burung.get("kic_lambat", 1.0)
    if abs(k - 1) > 1e-6:
        for act in bpy.data.actions:
            if act.get("kic_efek"):
                continue
            for c in semua_kurva(act):
                n = len(c.keyframe_points)
                for kolom in ("co", "handle_left", "handle_right"):
                    q = np.empty(n * 2, "f4")
                    c.keyframe_points.foreach_get(kolom, q)
                    q[::2] = (q[::2] - 1) * k + 1
                    c.keyframe_points.foreach_set(kolom, q)
                if n > 60:                                           # kunci rapat dibuat melengkung, bukan patah-patah
                    for p in c.keyframe_points:
                        p.interpolation, p.handle_left_type, p.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
                c.update()
        for m in s.timeline_markers:
            m.frame = round((m.frame - 1) * k + 1)
        s.frame_end = round((s.frame_end - burung.get("kic_tahan", 0) - 1) * k + 1) + TAHAN
        burung["kic_lambat"], burung["kic_tahan"] = LAMBAT, TAHAN


def rem(s, burung):
    """Perlambatan kubik menuju atap: kecepatan masuk dipertahankan, nol tepat saat mendarat. Mengembalikan frame mendarat."""
    c = next((c for c in burung.constraints if c.type == "FOLLOW_PATH"), None)
    F = np.arange(s.frame_start, s.frame_end + 1)
    if not c:
        return F, int(F[-1])
    j = f'constraints["{c.name}"].offset_factor'
    c.use_fixed_location = True
    asli = np.array(burung["kic_offset"])
    o = np.interp((F - 1) / LAMBAT + 1, burung["kic_awal"] + np.arange(len(asli)), asli)
    akhir = o[-1]
    L = int(np.argmax(o >= akhir - 1e-5 * abs(akhir)))
    v = np.gradient(o)
    a = [i for i in range(int(L * .55), L - 6) if v[i] > 1e-7 and i + 3 * (akhir - o[i]) / v[i] <= L]
    if a:                                                            # titik mulai mengerem yang berakhir tepat di L
        a = a[0]
        u = np.clip((np.arange(len(o)) - a) / (L - a), 0, 1)
        baru = o[a] + (akhir - o[a]) * (1 - (1 - u) ** 3)
        o = np.where(np.arange(len(o)) < a, o, baru)
    o[L:] = akhir
    kunci(burung, j, F, o)
    return F, int(F[L])


def tugu(s, jari):
    """(x, y, jari-jari, puncak) bagian atas tiap tugu yang harus dilewati."""
    out = []
    for n in HINDARI:
        T = [o for o in s.objects if o.type == "MESH" and o.name.startswith(n)]
        if not T:
            continue
        Q = np.concatenate([ukur_satu(o) for o in T])
        p = Q[:, 2].max()
        a = Q[Q[:, 2] > p - .9 * jari]                               # hanya bagian setinggi sayap yang turun
        c = (a[:, :2].min(0) + a[:, :2].max(0)) / 2
        out.append((c[0], c[1], np.hypot(*(a[:, :2] - c).T).max() + .06 * jari, p))
    return out


def ukur_satu(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    q = np.empty(len(m.vertices) * 3, "f4")
    m.vertices.foreach_get("co", q)
    e.to_mesh_clear()
    M = np.array(e.matrix_world)
    return q.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def rekam(s, burung, F, L, zp, pusat, jari):
    """Satu kali jalan: jalur badan, ujung sayap kiri-kanan, dan titik terendah tiap frame. Lalu angkat jalur supaya tidak ada yang menembus atap."""
    lepas(burung, "location")
    if "kic_lokasi" not in burung:                                   # lokasi asli, supaya pengulangan tidak menumpuk geseran
        burung["kic_lokasi"] = tuple(burung.location)
    burung.location = (burung["kic_lokasi"][0], burung["kic_lokasi"][1], 0)
    s.frame_set(int(F[-1]))
    q = ukur(burung)
    dekat = np.hypot(q[:, 0] - pusat.x, q[:, 1] - pusat.y) < .22 * jari
    cakar = np.flatnonzero(dekat & (q[:, 2] < q[dekat, 2].min() + .012 * jari))
    s.frame_set(int(F[len(F) // 3]))
    lebar, uj = 0, (0, 0)
    for f in F[::max(1, len(F) // 40)]:
        s.frame_set(int(f))
        q = ukur(burung, burung)
        if np.ptp(q[:, 0]) > lebar:
            lebar, uj = np.ptp(q[:, 0]), (int(q[:, 0].argmax()), int(q[:, 0].argmin()))
    B, U, R, rendah, tapak = [], [], [], [], []
    T = tugu(s, jari)
    tinggi = [[] for _ in T]
    for f in F:
        s.frame_set(int(f))
        q = ukur(burung)
        B.append(tuple(burung.matrix_world.translation))
        U.append(q[list(uj)])
        R.append(np.array(burung.matrix_world.to_3x3().normalized()))
        tapak.append(q[cakar, 2].min())
        for k, (x, y, rr, p) in enumerate(T):
            d = np.hypot(q[:, 0] - x, q[:, 1] - y) < rr
            tinggi[k].append(max(0, p + .10 * jari - q[d, 2].min()) if d.any() else 0)
        d = np.hypot(q[:, 0] - pusat.x, q[:, 1] - pusat.y) < jari * 1.35
        rendah.append(q[d, 2].min() if d.any() else 1e9)
    B, U, R, rendah, tapak = np.array(B), np.array(U), np.array(R), np.array(rendah), np.array(tapak)
    i = L - int(F[0])
    kontak = zp - .004 * jari - tapak[i]                             # cakar menancap tipis di punggung atap
    n = np.arange(len(F))
    sela = .05 * jari * ss(i - n, 0, 34)
    kurang = np.where(n < i, np.maximum(0, zp + sela - rendah - kontak), 0)
    w = 14
    naik = np.array([kurang[max(0, a - w):min(i, a + w + 1)].max() if a < i else 0 for a in n])
    naik = lembut(naik, 6) * ss(i - n, 0, 16)
    naik = np.maximum(naik, kurang * ss(i - n, 0, 3))
    z = kontak + lembut(naik, 1.2) * (n < i)
    for k, h in enumerate(tinggi):                                   # naik landai sebelum tugu, turun landai sesudahnya
        h, w = np.maximum(0, np.array(h) - kontak * (np.array(h) > 0)), 40
        a = np.array([h[max(0, j - w):j + w + 1].max() for j in n])
        z += np.maximum(lembut(a, 16), 0) * ss(i - n, 0, 60)
        print("TUGU", HINDARI[k], "jalur dinaikkan sampai", round(float(a.max()), 2))
    z[i:] = zp - .004 * jari - tapak[i:]                             # cakar tetap di atap selagi kaki menekuk menahan beban
    geser = []                                                       # Follow Curve ikut memutar lokasi objek, jadi kenaikan dihitung di ruang jalur
    for f, dz in zip(F, z):
        s.frame_set(int(f))
        C = (burung.matrix_world.to_quaternion().to_matrix() @ burung.matrix_basis.to_quaternion().to_matrix().transposed())
        geser.append(tuple(V((burung["kic_lokasi"][0], burung["kic_lokasi"][1], 0)) + C.transposed() @ V((0, 0, dz))))
    kunci(burung, "location", F, geser)
    B[:, 2] += z
    U[:, :, 2] += z[:, None]
    print("ANGKAT jalur", round(float(z.min()), 2), "-", round(float(z.max()), 2), "| terendah di atas atap sebelum mendarat", round(float((rendah + z - zp)[:i - 4].min()), 2))
    return B, U, R


# ================================================================ 2. kamera

def kamera(s, F, B, L, potong, pusat, zp, zd, S, jari):
    """Tiga kamera lebar dari bawah, masing-masing terikat penanda, dengan guncangan yang memuncak saat menembus awan dan mendarat."""
    a, b = potong
    kol = koleksi()
    v = np.gradient(lembut(B, 5), axis=0)
    h = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
    cepat = np.hypot(v[:, 0], v[:, 1]) > .02 * jari / 10
    h = lembut(np.interp(np.arange(len(F)), np.flatnonzero(cepat), h[cepat]), 14)
    halus = lembut(B, 4)
    arah = lambda t: np.stack([np.cos(t), np.sin(t), np.zeros_like(t)], 1)
    q = 2.4 * jari                                                   # jarak dasar: sekitar 1x bentang sayap
    n = F.astype("f8")
    # awan: jatuh bersama burung, tetap di bawahnya, mendongak
    u = ss(n, F[0], a)
    t1 = np.radians(SUDUT_AWAN + 26 * u)
    K1 = halus + arah(t1) * (q * (.92 + .10 * u))[:, None] + np.array([0, 0, 1]) * (-(.52 - .10 * u) * q)[:, None]
    # kota: mengitari dari belakang luar orbit ke depan wajah, sedikit di bawah
    u = np.clip((n - a) / (b - a), 0, 1)
    sudut = np.interp(u, [0, .30, .58, .80, 1.0], [-152, -112, -78, -34, -16])
    t2 = h + np.radians(lembut(sudut, 10))
    K2 = halus + arah(t2) * (q * (1.06 + .10 * np.sin(math.pi * u)))[:, None] + np.array([0, 0, 1]) * (-(.24 + .10 * ss(u, .55, .85)) * q)[:, None]
    # stadion: dari dekat tanah, lalu mundur, naik, dan mengitar pelan
    u = ss(n, L - 6, F[-1])
    t3 = np.radians(SUDUT_STADION[0] + (SUDUT_STADION[1] - SUDUT_STADION[0]) * ss(n, b - 10, F[-1] + 25))
    K3 = np.array([pusat.x, pusat.y, 0]) + arah(t3) * (jari * (3.05 + 1.05 * u))[:, None] + np.array([0, 0, 1]) * (zd + 4.0 * S + (zp - zd + 3 * S) * .95 * u)[:, None]
    sasaran3 = lembut(halus * (1 - .42 * u)[:, None] + np.array([pusat.x, pusat.y, zp]) * (.42 * u)[:, None], 4)
    for m in [m for m in s.timeline_markers if m.name.startswith("Shot ")]:
        s.timeline_markers.remove(m)
    A = [(o.matrix_world @ V(k)).z for o in s.objects if o.type == "MESH" and o.name.startswith(AWAN) for k in o.bound_box]
    awan = float(F[int(np.argmax(B[:, 2] < max(A) - .5 * jari))]) if A else F[0] + .35 * (a - F[0])      # badan masuk ke puncak awan
    hasil, L_ = [], (("Awan", K1, halus + np.array([0, 0, .03 * q]), F[0], a, LENSA[0]), ("Kota", K2, halus + np.array([0, 0, -.02 * q]), a, b, LENSA[1]), ("Stadion", K3, sasaran3, b, F[-1] + 1, LENSA[2]))
    for i, (nama, K, T, f0, f1, lensa) in enumerate(L_):
        d = bpy.data.cameras.new("Shot " + nama)
        o = bpy.data.objects.new("Shot " + nama, d)
        kol.objects.link(o)
        d.lens, d.sensor_width, d.clip_start, d.clip_end = lensa, 36, .05, 6000 * S
        d.dof.use_dof, d.dof.focus_object, d.dof.aperture_fstop, d.dof.aperture_blades = True, cari(BURUNG), 2.0 / S, 9        # dibagi skala: blur sekuat f/2 di dunia nyata, supaya kota tidak tampak seperti miniatur
        m = (F >= f0 - 3) & (F <= f1 + 3)
        E, lama = [], None
        for p, t in zip(K[m], T[m]):
            e = (V(t) - V(p)).to_track_quat("-Z", "Y").to_euler("XYZ", *([lama] if lama else []))
            lama = e
            E.append(tuple(e))
        cl, cr = kunci(o, "location", F[m], K[m], "BEZIER"), kunci(o, "rotation_euler", F[m], np.array(E), "BEZIER")
        P_ = [(None, None, 0, 34.0, .006, .0016)]                    # getar tangan halus sepanjang shot
        if i == 0:
            P_.append((awan - 12, awan + 30, 12, 4.6, .055, .013))
        if i == 2:
            P_.append((L - 1, L + 34, 3, 3.6, .075, .017))           # hentakan mendarat: naik cepat, reda pelan
        for fa, fb, masuk, skala, kl, kr in P_:
            for j, c in enumerate((*cl, *cr)):
                x = c.modifiers.new("NOISE")
                x.scale, x.depth, x.phase = skala * (1 + .13 * j), 1, 31.7 * j + 7 * i
                x.strength = GETAR * (kl * jari if j < 3 else kr) * 2
                if fa is not None:
                    x.use_restricted_range, x.frame_start, x.frame_end, x.blend_in, x.blend_out = True, fa, fb, masuk, (fb - fa) - masuk
        k = s.timeline_markers.new("Shot " + nama, frame=int(f0))
        k.camera = o
        hasil.append((o, K, int(f0), int(f1)))
    s.camera = hasil[0][0]
    return hasil


# ================================================================ 3. efek (Geometry Nodes)

class G:
    """Pembuat simpul geometri."""

    def __init__(self, nama):
        lama = bpy.data.node_groups.get(nama)
        if lama:
            bpy.data.node_groups.remove(lama)
        self.t = bpy.data.node_groups.new(nama, "GeometryNodeTree")
        self.t.is_modifier = True
        for a in ("INPUT", "OUTPUT"):
            self.t.interface.new_socket("Geometry", in_out=a, socket_type="NodeSocketGeometry")
        self.masuk, self.keluar = self.n("NodeGroupInput"), self.n("NodeGroupOutput")

    n, isi, h = P.n, P.isi, P.h

    def atribut(self, nama, jenis="FLOAT"):
        x = self.n("GeometryNodeInputNamedAttribute", data_type=jenis)
        x.inputs["Name"].default_value = nama
        return next(o for o in x.outputs if o.enabled and o.name == "Attribute")

    def simpan(self, geo, nama, v):
        x = self.n("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
        self.isi(x.inputs["Geometry"], geo)
        x.inputs["Name"].default_value = nama
        self.isi(next(i for i in x.inputs if i.enabled and i.name == "Value"), v)
        return x.outputs[0]

    def vek(self, op, a, b=(0, 0, 0)):
        return self.n("ShaderNodeVectorMath", {0: a, 1: b}, operation=op).outputs[0]

    skala = P.skala

    def halus(self, v, a, b, c=0.0, d=1.0):
        return P.halus(self, v, a, b, c, d)


def benda(nama, v, e, atribut, grup, bahan):
    me = bpy.data.meshes.new(nama)
    me.from_pydata([tuple(map(float, p)) for p in v], [tuple(map(int, q)) for q in e], [])
    for k, x in atribut.items():
        x = np.asarray(x, "f4")
        me.attributes.new(k, "FLOAT_VECTOR" if x.ndim == 2 else "FLOAT", "POINT").data.foreach_set("vector" if x.ndim == 2 else "value", x.ravel())
    me.materials.append(bahan)
    o = bpy.data.objects.new(nama, me)
    koleksi().objects.link(o)
    o.modifiers.new(nama, "NODES").node_group = grup
    return o


def rapatkan(X, k):
    """Kurva Catmull-Rom lewat titik per frame, k titik per frame."""
    X = np.asarray(X, "f8")
    t = np.linspace(0, len(X) - 1, (len(X) - 1) * k + 1)
    i = np.minimum(t.astype(int), len(X) - 2)
    u = (t - i)[:, None]
    p = lambda j: X[np.clip(i + j, 0, len(X) - 1)]
    a, b, c, d = p(-1), p(0), p(1), p(2)
    return t, .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)


def bahan_pita(nama, muda, tua, kuat):
    p = P(nama)
    u = p.n("ShaderNodeAttribute", attribute_name="umur").outputs["Fac"]
    r = p.n("ShaderNodeValToRGB", {0: u})
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*muda, 1), (*tua, 1)
    e = p.n("ShaderNodeEmission", {0: r.outputs[0], 1: p.h("MULTIPLY", p.h("POWER", p.h("SUBTRACT", 1.0, u, jepit=True), 1.6), kuat)})
    x = p.n("ShaderNodeMixShader", {0: p.halus(u, .25, 1.0, .92, 0.0), 1: p.n("ShaderNodeBsdfTransparent").outputs[0], 2: e.outputs[0]})
    p.n("ShaderNodeOutputMaterial", {0: x.outputs[0]})
    return p.m


def pita(F, U, L, S, jari):
    """Tiga helai cahaya dari tiap ujung sayap; menipis dan bergelombang sesudah ditinggalkan."""
    g = G("Kolosal | Pita emas")
    t = g.n("GeometryNodeInputSceneTime").outputs["Frame"]
    umur = g.h("DIVIDE", g.h("SUBTRACT", t, g.atribut("lahir")), g.atribut("panjang"))
    geo = g.simpan(g.masuk.outputs[0], "umur", umur)
    u = g.atribut("umur")
    x = g.n("GeometryNodeDeleteGeometry", {0: geo, 1: g.h("ADD", g.h("LESS_THAN", u, 0.0), g.h("GREATER_THAN", u, 1.0))}, domain="POINT")
    pos = g.n("GeometryNodeInputPosition").outputs[0]
    acak = g.n("ShaderNodeTexNoise", {"Vector": g.vek("ADD", pos, g.atribut("geser", "FLOAT_VECTOR")), "Scale": .55 / jari, "Detail": 1.0}).outputs[1]
    d = g.skala(g.vek("SUBTRACT", acak, (.5, .5, .5)), g.h("MULTIPLY", g.h("POWER", u, 1.2), jari * .55))
    x = g.n("GeometryNodeSetPosition", {"Geometry": x.outputs[0], "Offset": d})
    x = g.n("GeometryNodeMeshToCurve", {0: x.outputs[0]})
    lebar = g.h("MULTIPLY", g.h("MULTIPLY", g.halus(u, 0.0, .05, .15, 1.0), g.h("POWER", g.h("SUBTRACT", 1.0, u, jepit=True), .8)), g.atribut("lebar"))
    x = g.n("GeometryNodeSetCurveRadius", {"Curve": x.outputs[0], "Radius": lebar})
    pr = g.n("GeometryNodeCurvePrimitiveQuadrilateral")
    pr.inputs["Width"].default_value, pr.inputs["Height"].default_value = 1.0, .10
    c = g.n("GeometryNodeCurveToMesh", {0: x.outputs[0], 1: pr.outputs[0]})
    if c.inputs.get("Scale"):
        g.isi(c.inputs["Scale"], g.n("GeometryNodeInputRadius").outputs[0])
    m = bahan_pita("Kolosal | Pita emas", (1.0, .60, .18), (1.0, .24, .03), 3.6)
    x = g.n("GeometryNodeSetMaterial", {0: c.outputs[0]})
    x.inputs["Material"].default_value = m
    g.t.links.new(x.outputs[0], g.keluar.inputs[0])
    r = np.random.default_rng(BENIH)
    v, e, A = [], [], {k: [] for k in ("lahir", "panjang", "lebar", "geser")}
    n = L - int(F[0]) + 6
    for sisi in (0, 1):
        ti, X = rapatkan(U[:n, sisi], 4)
        for j in range(3):
            k = len(v)
            Y = X + lembut(r.normal(0, 1, X.shape), 34) * jari * (.08 + .26 * j)
            v += list(Y)
            e += [(k + i, k + i + 1) for i in range(len(Y) - 1)]
            A["lahir"] += list(ti + F[0])
            A["panjang"] += [(54, 38, 28)[j]] * len(Y)
            A["lebar"] += [jari * (.030, .014, .008)[j]] * len(Y)
            A["geser"] += [tuple(r.uniform(0, 1) * 3 * jari for _ in range(3))] * len(Y) if False else [(sisi * 37.0 + j * .35 * jari, 0, 0)] * len(Y)
    return benda("Pita emas", v, e, A, g.t, m)


def butiran(nama, v, lahir, hidup, arah, besar, bahan, tarik, S, jari):
    """Partikel tanpa simulasi: jumlah titiknya tetap, jadi motion blur dan render terpisah per frame tetap cocok."""
    g = G("Kolosal | " + nama)
    t = g.n("GeometryNodeInputSceneTime").outputs["Frame"]
    d = g.h("SUBTRACT", t, g.atribut("lahir"))
    u = g.h("DIVIDE", d, g.atribut("hidup"))
    ada = g.h("MULTIPLY", g.h("GREATER_THAN", u, 0.0), g.h("LESS_THAN", u, 1.0))
    geo = g.simpan(g.masuk.outputs[0], "umur", g.h("MINIMUM", g.h("MAXIMUM", u, 0.0), 1.0))
    # laju awal diredam udara, lalu tarikan bumi dan pusaran
    dt = g.h("MAXIMUM", d, 0.0)
    jauh = g.h("MULTIPLY", 14.0, g.h("SUBTRACT", 1.0, g.h("EXPONENT", g.h("DIVIDE", dt, -14.0))))
    pos = g.n("GeometryNodeInputPosition").outputs[0]
    acak = g.n("ShaderNodeTexNoise", {"Vector": g.vek("ADD", pos, g.skala(g.atribut("arah", "FLOAT_VECTOR"), 3.0)), "Scale": 2.0 / jari, "Detail": 2.0}).outputs[1]
    o = g.vek("ADD", g.skala(g.atribut("arah", "FLOAT_VECTOR"), jauh), g.skala(g.vek("SUBTRACT", acak, (.5, .5, .5)), g.h("MULTIPLY", dt, .022 * jari)))
    o = g.vek("ADD", o, g.n("ShaderNodeCombineXYZ", {2: g.h("MULTIPLY", g.h("MULTIPLY", dt, dt), tarik)}).outputs[0])
    x = g.n("GeometryNodeSetPosition", {"Geometry": geo, "Offset": o})
    b = g.n("GeometryNodeMeshIcoSphere", {0: 1.0, 1: 1})
    k = g.h("MULTIPLY", g.h("MULTIPLY", g.atribut("besar"), ada), g.h("MULTIPLY", g.halus(u, 0.0, .06), g.h("POWER", g.h("SUBTRACT", 1.0, u, jepit=True), .6)))
    sk = g.n("ShaderNodeCombineXYZ", {0: k, 1: g.h("MULTIPLY", k, .7), 2: g.h("MULTIPLY", k, 1.3)}).outputs[0]
    i = g.n("GeometryNodeInstanceOnPoints", {"Points": g.n("GeometryNodeMeshToPoints", {0: x.outputs[0]}).outputs[0], "Instance": b.outputs[0], "Rotation": g.skala(g.atribut("arah", "FLOAT_VECTOR"), 40.0), "Scale": sk})
    x = g.n("GeometryNodeSetMaterial", {0: g.n("GeometryNodeRealizeInstances", {0: i.outputs[0]}).outputs[0]})
    x.inputs["Material"].default_value = bahan
    g.t.links.new(x.outputs[0], g.keluar.inputs[0])
    return benda(nama, v, [], dict(lahir=lahir, hidup=hidup, arah=arah, besar=besar), g.t, bahan)


def bara(F, B, U, L, S, jari, pusat, zp):
    r = np.random.default_rng(BENIH + 1)
    v, lahir, hidup, arah, besar = [], [], [], [], []
    laju = np.gradient(U, axis=0)
    n = L - int(F[0])
    for i in range(n):                                               # dari ujung sayap kiri dan kanan
        for sisi in (0, 1):
            k = 7 + int(6 * min(1, np.linalg.norm(laju[i, sisi]) / (.12 * jari)))
            u = r.random((k, 1))
            q = U[i, sisi] * (1 - u) + U[min(n, i + 1), sisi] * u
            dalam = r.random((k, 1)) ** 2.2 * .45                    # sebagian lepas dari sepanjang tepi sayap
            q = q * (1 - dalam) + B[i] * dalam + r.normal(0, .018 * jari, (k, 3))
            v += list(q)
            arah += list(laju[i, sisi] * r.uniform(.10, .38, (k, 1)) + r.normal(0, .010 * jari, (k, 3)))
            lahir += list(F[i] + u[:, 0])
            hidup += list(r.uniform(22, 64, k))
            besar += list(S * r.uniform(.05, .20, k) * (1 + 1.4 * (r.random(k) > .93)))
    m = 1500                                                         # ledakan bara saat cakar menghantam atap
    a, e = r.uniform(0, 2 * math.pi, m), r.uniform(0, 1, m) ** 1.6
    u = np.stack([np.cos(a), np.sin(a), .10 + .75 * e], 1)
    d = r.uniform(.05, .35, m)
    v += list(np.array([pusat.x, pusat.y, zp + .25 * S]) + u * [1, 1, 0] * (d * jari)[:, None])
    arah += list(u * (jari * r.uniform(.035, .150, m))[:, None])
    lahir += list(L + r.uniform(-1, 4, m))
    hidup += list(r.uniform(26, 80, m))
    besar += list(S * r.uniform(.05, .22, m))
    return butiran("Bara", v, lahir, hidup, arah, besar, bahan_pita("Kolosal | Bara", (1.0, .52, .13), (1.0, .10, .012), 26.0), .00022 * jari / 10, S, jari)


def serpihan(L, S, jari, pusat, zp):
    r = np.random.default_rng(BENIH + 2)
    m = 900
    a = r.uniform(0, 2 * math.pi, m)
    u = np.stack([np.cos(a), np.sin(a), r.uniform(.12, .65, m)], 1)
    p = P("Kolosal | Serpihan")
    p.n("ShaderNodeOutputMaterial", {0: p.n("ShaderNodeBsdfPrincipled", {"Base Color": (.34, .31, .27, 1), "Roughness": .9}).outputs[0]})
    return butiran("Serpihan", list(np.array([pusat.x, pusat.y, zp + .3 * S]) + u * [1, 1, 0] * (jari * r.uniform(.05, .55, m))[:, None]), L + r.uniform(0, 5, m), r.uniform(20, 44, m), u * (jari * r.uniform(.03, .10, m))[:, None], S * r.uniform(.05, .17, m), p.m, -.0011 * jari / 10, S, jari)


def gelombang(s, F, L, S, jari, pusat, zp, zd):
    """Cincin debu yang merambat di permukaan atap, jatuh melewati tepinya, lalu menipis. Principled Volume, digerakkan nomor frame."""
    p = P("Kolosal | Gelombang debu")
    t = np.maximum(0, F - L).astype("f8")
    R = jari * (.12 + 2.35 * (1 - np.exp(-t / 17)))
    r_, tebal, tinggi, kuat = (p.nilai(k, F, x) for k, x in (("jari", R), ("tebal", jari * (.10 + .34 * (1 - np.exp(-t / 14)))), ("tinggi", jari * (.07 + .26 * (1 - np.exp(-t / 22)))), ("rapat", .30 / S * ss(F, L - 1, L + 2) * np.exp(-t / 21) * (1 - ss(t, 70, 95)))))
    putar = p.nilai("alir", F, t * .012)
    pos = p.vek("SUBTRACT", p.n("ShaderNodeNewGeometry").outputs["Position"], (pusat.x, pusat.y, zp))
    x = p.pisah(pos)
    r = p.h("SQRT", p.h("ADD", p.h("MULTIPLY", x[0], x[0]), p.h("MULTIPLY", x[1], x[1])))
    # permukaan yang diikuti debu: lengkung atap, lalu turun ke plaza
    lengkung = p.h("MULTIPLY", p.h("POWER", p.h("DIVIDE", r, jari), 2.0), -.13 * jari)
    turun = p.halus(r, jari * 1.02, jari * 1.75, 0.0, zp - zd - .13 * jari)
    dasar = p.h("SUBTRACT", p.h("MAXIMUM", lengkung, -.16 * jari), turun)
    h = p.h("SUBTRACT", x[2], dasar)
    arah = p.vek("NORMALIZE", p.vek("MULTIPLY", pos, (1, 1, 0)))
    kaki = p.vek("SUBTRACT", pos, p.skala(arah, p.h("MULTIPLY", r_, .8)))        # derau ikut terbawa keluar
    kaki = p.vek("ADD", kaki, p.skala(p.vek("SUBTRACT", p.derau(kaki, .9 / jari * 3, 2.0, .5, 1), (.5, .5, .5)), .5 * jari))
    n1 = p.halus(p.derau(p.vek("ADD", kaki, p.n("ShaderNodeCombineXYZ", {2: p.h("MULTIPLY", putar, -jari * 2)}).outputs[0]), 3.4 / jari, 8.0, .62), .40, .66)
    cincin = p.h("EXPONENT", p.h("MULTIPLY", p.h("POWER", p.h("DIVIDE", p.h("SUBTRACT", r, r_), tebal), 2.0), -1.0))
    ekor = p.h("MULTIPLY", p.halus(r, 0.0, r_), p.h("MULTIPLY", p.h("LESS_THAN", r, r_), .22))
    tegak = p.h("MULTIPLY", p.halus(h, -.03 * jari, .01 * jari), p.h("EXPONENT", p.h("DIVIDE", p.h("MAXIMUM", h, 0.0), p.h("MULTIPLY", tinggi, -1.0))))
    d = p.h("MULTIPLY", p.h("MULTIPLY", p.h("MULTIPLY", p.h("MAXIMUM", cincin, ekor), tegak), n1), kuat)
    d = p.h("MULTIPLY", d, p.halus(r, 2.35 * jari, 2.75 * jari, 1.0, 0.0))
    f = p.n("ShaderNodeVolumePrincipled", {"Color": (.80, .72, .60, 1), "Density": d, "Anisotropy": .35})
    o = p.n("ShaderNodeOutputMaterial")
    p.t.links.new(f.outputs[0], o.inputs["Volume"])
    k, z0, z1 = 2.8 * jari, zd - .02 * jari, zp + 1.5 * jari
    me = bpy.data.meshes.new("Gelombang debu")
    me.from_pydata([(pusat.x + a * k, pusat.y + b * k, z) for z in (z0, z1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.materials.append(p.m)
    o = bpy.data.objects.new("Gelombang debu", me)
    koleksi().objects.link(o)
    o.display_type = "WIRE"
    for prop in ("hide_render", "hide_viewport"):
        kunci(o, prop, np.array([F[0], L - 1, L + 96]), [1, 0, 1], "CONSTANT")
    return o


def awan(s, F, B, K, S, jari, a):
    """Awan tebal yang terkoyak: lorong terbuka di belakang burung, tepinya berpusar, dan garis pandang kamera ditipiskan."""
    L = [o for o in s.objects if o.type == "MESH" and o.name.startswith(AWAN)]
    if not L:
        return 0
    n = (F <= a + 30)
    f, b, c = F[n], B[n], K[n]
    p = P("Kolosal | Awan badai")
    pos = p.n("ShaderNodeNewGeometry").outputs["Position"]
    x = p.pisah(pos)
    burung, mata = p.titik("burung", f, b), p.titik("kamera", f, c)
    zb = p.pisah(burung)[2]
    # sumbu lorong: posisi burung saat berada di ketinggian ini
    urut = np.argsort(b[:, 2])
    zz = np.linspace(b[:, 2].min(), b[:, 2].max(), 12)
    def sumbu(i):
        q = p.n("ShaderNodeFloatCurve")
        X = np.interp(zz, b[urut, 2], b[urut, i])
        lo, hi = X.min() - 1e-3, X.max() + 1e-3
        cv = q.mapping.curves[0]
        while len(cv.points) < 12:
            cv.points.new(.5, .5)
        for pt, u, w in zip(cv.points, np.linspace(0, 1, 12), (X - lo) / (hi - lo)):
            pt.location = (u, w)
        q.mapping.update()
        p.isi(q.inputs["Value"], p.n("ShaderNodeMapRange", {"Value": x[2], "From Min": zz[0], "From Max": zz[-1]}).outputs[0])
        return p.h("MULTIPLY_ADD", q.outputs[0], hi - lo, lo)
    dx, dy = p.h("SUBTRACT", x[0], sumbu(0)), p.h("SUBTRACT", x[1], sumbu(1))
    r = p.h("SQRT", p.h("ADD", p.h("MULTIPLY", dx, dx), p.h("MULTIPLY", dy, dy)))
    lewat = p.halus(p.h("SUBTRACT", x[2], zb), -.35 * jari, 2.6 * jari)           # 0 di depan burung, 1 jauh di belakangnya
    putar = p.h("MULTIPLY", p.h("MULTIPLY", lewat, 2.7), p.h("EXPONENT", p.h("MULTIPLY", p.h("DIVIDE", r, 1.5 * jari), -1.0)))
    c_, s_ = p.h("COSINE", putar), p.h("SINE", putar)
    q = p.n("ShaderNodeCombineXYZ", {0: p.h("SUBTRACT", p.h("MULTIPLY", dx, c_), p.h("MULTIPLY", dy, s_)), 1: p.h("ADD", p.h("MULTIPLY", dx, s_), p.h("MULTIPLY", dy, c_)), 2: p.h("SUBTRACT", x[2], p.h("MULTIPLY", lewat, .4 * jari))}).outputs[0]
    besar = p.derau(q, .34 / jari, 3.0, .5)
    rinci = p.derau(q, 1.5 / jari, 9.0, .62)
    kotak = p.pisah(p.n("ShaderNodeTexCoord").outputs["Generated"])                # tepi kotak dibulatkan supaya tidak terlihat sebagai kotak
    tepi = p.h("ADD", p.h("ADD", p.h("POWER", p.h("ABSOLUTE", p.h("MULTIPLY_ADD", kotak[0], 2.0, -1.0)), 3.0), p.h("POWER", p.h("ABSOLUTE", p.h("MULTIPLY_ADD", kotak[1], 2.0, -1.0)), 3.0)), p.h("POWER", p.h("ABSOLUTE", p.h("MULTIPLY_ADD", kotak[2], 2.0, -1.0)), 2.0))
    bentuk = p.h("SUBTRACT", p.h("MULTIPLY_ADD", rinci, .55, p.h("MULTIPLY", besar, .85)), p.h("MULTIPLY_ADD", tepi, .30, .0))
    d = p.halus(bentuk, .50, .66)
    lorong = p.halus(p.h("ADD", r, p.h("MULTIPLY", p.h("SUBTRACT", rinci, .5), 1.3 * jari)), p.h("MULTIPLY", lewat, .55 * jari), p.h("MULTIPLY_ADD", lewat, .95 * jari, .02 * jari))
    bibir = p.h("MULTIPLY", p.h("MULTIPLY", lewat, 1.5), p.h("EXPONENT", p.h("MULTIPLY", p.h("POWER", p.h("DIVIDE", p.h("SUBTRACT", r, 1.05 * jari), .30 * jari), 2.0), -1.0)))
    d = p.h("MULTIPLY", p.h("MULTIPLY", d, p.h("ADD", 1.0, bibir)), lorong)
    # garis pandang: jarak titik ke ruas kamera-burung
    ab, ap = p.vek("SUBTRACT", burung, mata), p.vek("SUBTRACT", pos, mata)
    u = p.h("DIVIDE", p.vek("DOT_PRODUCT", ap, ab, "Value"), p.vek("DOT_PRODUCT", ab, ab, "Value"), jepit=True)
    jarak = p.vek("LENGTH", p.vek("SUBTRACT", ap, p.skala(ab, u)), hasil="Value")
    d = p.h("MULTIPLY", d, p.halus(jarak, .35 * jari, 1.35 * jari, .07, 1.0))
    v = p.n("ShaderNodeVolumePrincipled", {"Color": (.93, .94, .97, 1), "Anisotropy": .52, "Density": p.h("MULTIPLY", d, .055 / S)})
    o = p.n("ShaderNodeOutputMaterial")
    p.t.links.new(v.outputs[0], o.inputs["Volume"])
    for o in L:
        o.data.materials.clear()
        o.data.materials.append(p.m)
    return len(L)


# ================================================================ 4. bahan dan penyelesaian

def bulu(burung, S):
    """Emas metalik di ujung bulu, perunggu gelap di pangkal, roughness bervariasi, dan sedikit subsurface."""
    L = []
    for m in {m for o in keluarga(burung) for m in o.data.materials if m and m.use_nodes}:
        t = m.node_tree
        b = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
        nama = m.name.lower()
        if not b or any(k in nama for k in ("iris", "mata", "eye")):
            continue
        utama_ = any(k in nama for k in ("bulu", "feather", "sayap", "wing", "ekor"))
        if not utama_:
            if any(k in nama for k in ("emas", "gold", "perunggu", "bronze")):
                b.inputs["Roughness"].default_value = .30
            continue
        for n in [n for n in t.nodes if n.name.startswith("Kolosal")]:
            t.nodes.remove(n)

        def baru(jenis, k):
            n = t.nodes.new(jenis)
            n.name = "Kolosal " + k
            return n
        uv, xyz = baru("ShaderNodeTexCoord", "uv"), baru("ShaderNodeSeparateXYZ", "xyz")
        t.links.new(uv.outputs["UV"], xyz.inputs[0])
        ujung = baru("ShaderNodeMapRange", "ujung")                 # 0 di pangkal bulu, 1 di ujungnya
        ujung.interpolation_type = "SMOOTHSTEP"
        for k, v in (("From Min", .30), ("From Max", .95), ("To Min", .10), ("To Max", .46)):
            ujung.inputs[k].default_value = v
        t.links.new(xyz.outputs[1], ujung.inputs["Value"])
        t.links.new(ujung.outputs[0], b.inputs["Metallic"])
        d, r = baru("ShaderNodeTexNoise", "derau"), baru("ShaderNodeMapRange", "kasar")
        d.inputs["Scale"].default_value, d.inputs["Detail"].default_value = 9.0, 6.0
        o = baru("ShaderNodeTexCoord", "objek")
        t.links.new(o.outputs["Object"], d.inputs["Vector"])
        for k, v in (("From Min", .3), ("From Max", .7), ("To Min", .26), ("To Max", .56)):
            r.inputs[k].default_value = v
        t.links.new(d.outputs[0], r.inputs["Value"])
        t.links.new(r.outputs[0], b.inputs["Roughness"])
        b.inputs["Subsurface Weight"].default_value = .12
        b.inputs["Subsurface Radius"].default_value = (1.0, .42, .12)
        b.inputs["Subsurface Scale"].default_value = .25 * S
        b.inputs["Sheen Weight"].default_value = .22
        for n in t.nodes:                                            # warna: hitam-cokelat menjadi perunggu tua ke emas
            if n.type == "VALTORGB" and len(n.color_ramp.elements) == 4:
                for e, c in zip(n.color_ramp.elements, ((.020, .010, .005), (.115, .055, .021), (.46, .205, .050), (1.0, .60, .13))):
                    e.color = (*c, 1)
        L.append(m.name)
    return L


def akhir(s):
    s.render.engine = "CYCLES"
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, SHUTTER
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    if hasattr(s, "node_tree"):
        s.use_nodes = True
        t = s.node_tree
        t.nodes.clear()
        keluar = t.nodes.new("CompositorNodeComposite")
    else:                                                            # Blender 5: compositor berupa grup simpul
        t = bpy.data.node_groups.get("KIC | Compositor") or bpy.data.node_groups.new("KIC | Compositor", "CompositorNodeTree")
        t.nodes.clear()
        if not len(t.interface.items_tree):
            t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        s.compositing_node_group, keluar = t, t.nodes.new("NodeGroupOutput")
    r, g, d = (t.nodes.new(k) for k in ("CompositorNodeRLayers", "CompositorNodeGlare", "CompositorNodeLensdist"))
    if g.inputs.get("Threshold"):
        try:
            g.glare_type = "FOG_GLOW"
        except (AttributeError, TypeError):
            g.inputs["Type"].default_value = "Fog Glow"
        for k, v in (("Threshold", 1.4), ("Size", .6), ("Strength", .5)):
            if g.inputs.get(k):
                g.inputs[k].default_value = v
    else:
        g.glare_type, g.threshold, g.size, g.mix = "FOG_GLOW", 1.4, 8, -.55
    d.inputs["Distortion"].default_value, d.inputs["Dispersion"].default_value = .004, .008
    t.links.new(r.outputs["Image"], g.inputs["Image"])
    t.links.new(g.outputs[0], d.inputs["Image"])
    t.links.new(d.outputs[0], keluar.inputs[0])


# ================================================================ jalankan

def gerak():
    """Langkah 1: skala, waktu, rem, dan jalur. Mengembalikan semua ukuran yang dipakai langkah berikutnya."""
    s = bpy.context.scene
    burung, stadion = cari(BURUNG), cari(STADION)
    bpy.context.view_layer.update()                                  # objek yang baru dibuat belum punya matriks dunia
    k = bpy.data.collections.get(NAMA)
    if k:
        D_ = [o.data for o in k.objects if o.data]
        bpy.data.batch_remove(list(k.objects))
        bpy.data.batch_remove([d for d in D_ if d.users == 0])
    pusat, lebar, zp, zd, jari = atap(stadion)
    S = METER or lebar / 66
    if "kic_skala" not in burung:
        burung["kic_skala"] = tuple(burung.scale)
        f, b = s.frame_current, 0
        for x in np.linspace(s.frame_start, s.frame_end, 40):
            s.frame_set(int(x))
            b = max(b, float(np.ptp(ukur(burung, burung)[:, 0])) * burung.matrix_world.to_scale().x)
        burung["kic_bentang"] = b
        s.frame_set(f)
    kali = RASIO * lebar / burung["kic_bentang"]
    burung.scale = [x * kali for x in burung["kic_skala"]]
    simpan_asli(s, burung)
    perlambat(s, burung)
    F, L = rem(s, burung)
    B, U, R = rekam(s, burung, F, L, zp, pusat, jari)
    n = L - int(F[0])
    potong = POTONG or (int(F[0] + .20 * n), int(F[0] + .84 * n))
    print("SKALA", round(kali, 3), "bentang", round(RASIO * lebar, 2), "satuan =", round(RASIO * lebar / S), "m | mendarat frame", L, "| potong", potong, "| frame", int(F[0]), "-", int(F[-1]))
    return dict(s=s, burung=burung, F=F, L=L, B=B, U=U, R=R, pusat=pusat, zp=zp, zd=zd, jari=jari, S=S, potong=potong)


def sinema(D, awan_=True):
    """Langkah 2-3: kamera dan semua efek."""
    s, F, L, B, U, S, jari, pusat, zp, zd = (D[k] for k in ("s", "F", "L", "B", "U", "S", "jari", "pusat", "zp", "zd"))
    K = kamera(s, F, B, L, D["potong"], pusat, zp, zd, S, jari)
    pita(F, U, L, S, jari)
    bara(F, B, U, L, S, jari, pusat, zp)
    serpihan(L, S, jari, pusat, zp)
    gelombang(s, F, L, S, jari, pusat, zp, zd)
    print("AWAN", awan(s, F, B, K[0][1], S, jari, D["potong"][0]) if awan_ else "-")
    for a in bpy.data.actions:                                       # aksi efek tidak ikut diregangkan bila skrip diulang
        if a.name.startswith("Kolosal "):
            a["kic_efek"] = True
    return K


def utama():
    D = gerak()
    K = sinema(D)
    print("BULU", bulu(D["burung"], D["S"]))
    akhir(D["s"])
    D["s"].frame_set(int(D["F"][0]))
    print("GARUDA KOLOSAL selesai:", [o.name for o, *_ in K])


if __name__ == "__main__":
    utama()
