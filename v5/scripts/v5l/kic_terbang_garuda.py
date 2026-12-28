"""Animasi Garuda: terbang berat, menukik, mengerem, mendarat, lalu diam gagah. 240 frame, 24 fps. Blender 4.2 - 5.x.

CARA PAKAI: buka scene berisi rig, lalu Scripting > Open > berkas ini > Run Script. Tidak merender, aman dijalankan ulang.
Aksi lama tidak dihapus; ia tetap ada di Action Editor.

MENCOCOKKAN NAMA TULANG
  Isi TULANG di bawah. Kiri = peran, kanan = nama di rig Anda.
  - Huruf besar/kecil, titik, garis bawah, dan spasi diabaikan: "Wing_Shoulder.L" = "wing shoulder l".
  - Jangan tulis sisi kiri/kanan. L/R, Left/Right, Kiri/Kanan dikenali sendiri di awal atau akhir nama.
  - Tanda * berarti "apa saja": "Wing_Tips*" memakai Wing_Tips_01.L, Wing_Tips_02.L, dan seterusnya.
  Hasil pencocokan dicetak di konsol (baris "TULANG").

SYARAT RIG
  Pose istirahat: sayap terbentang ke samping, kaki lurus ke bawah. Arah sumbu tiap tulang bebas; semua putaran dihitung dari sumbu badan burung.
  Rantai sayap, leher, dan kaki harus benar-benar bertingkat (parent-child).
"""
import fnmatch
import math
import re

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector as V

RIG = "Garuda_Rig"
TULANG = {
    "pelvis": ["Root", "Pelvis", "Hips"],                  # tulang pertama yang ketemu dipakai
    "spine": ["Spine*", "Chest*"],
    "neck": ["Neck*"],
    "head": ["Head"],
    "tail": ["Tail*"],
    "shoulder": ["Wing_Shoulder", "Wing_Upper", "Shoulder"],
    "elbow": ["Wing_Elbow", "Wing_Lower", "Elbow"],
    "wrist": ["Wing_Wrist", "Wing_Hand", "Wrist"],
    "tips": ["Wing_Tips*", "Wing_Tip*"],
    "leg_upper": ["Leg_Upper", "Thigh"],
    "leg_lower": ["Leg_Lower", "Shin"],
    "talons": ["Talons*", "Foot"],
}

# ---- jalur
JALUR = "AUTO"               # "BUAT" = skrip membuat jalur sendiri; "TULANG" = hanya gerak tubuh; AUTO = "TULANG" bila rig sudah punya jalur
MENDARAT_DI = ("Tennis_Indoor_Senayan", "Tennis Indoor Senayan")      # objek yang atapnya jadi tempat mendarat
TITIK = None                 # atau koordinat dunia, misalnya (0, 0, 22)
ARAH_DATANG = 90.0           # arah terbang saat mendarat, derajat; 90 = menuju +Y
LAJU = 1.0                   # laju jelajah, bentang sayap per detik

# ---- kepakan
SIKLUS = 27.0                # frame per kepakan berat (24-30)
AYUN = 34.0                  # ayunan bahu, derajat
TUNDA = dict(shoulder=0.0, elbow=3.5, wrist=6.5, tips=9.5)      # keterlambatan tiap ruas, frame
LIPAT_NAIK = 1.0             # seberapa menekuk sayap saat terangkat; 0 = tetap lurus
SIKLUS_REM = 16.0            # frame per kepakan pengereman; keterlambatannya ikut dipendekkan
SENTUH = 200                 # frame cakar menyentuh atap
BOBOT = 1.0                  # kuat hentakan saat mendarat
ANGIN = 1.0                  # getaran ujung sayap saat menukik
LANGKAH = 2                  # jarak antar-keyframe
FRAME, FPS = 240, 24


# ================================================================ mengenali tulang

def bersih(n):
    return re.sub(r"[\s._\-]+", "", n).lower()


def sisi(n):
    """(nama tanpa sisi, 'L' / 'R' / '')."""
    for pola in (r"^(?P<a>.+?)[._\- ]?(?P<s>left|right|kiri|kanan)(?P<b>[._\- ]?\d*)$", r"^(?P<s>left|right|kiri|kanan)[._\- ]?(?P<a>.+)$",
                 r"^(?P<a>.+)[._\- ](?P<s>l|r)(?P<b>[._\- ]?\d*)$", r"^(?P<s>l|r)[._\- ](?P<a>.+)$"):
        m = re.match(pola, n, re.I)
        if m:
            d = m.groupdict()
            return d["a"] + (d.get("b") or ""), "R" if d["s"].lower() in ("r", "right", "kanan") else "L"
    m = re.match(r"^(.*[a-z0-9])(L|R)$", n)
    return (m.group(1), m.group(2)) if m else (n, "")


def kenali(rig):
    T = {}
    semua = [(b, *sisi(b.name)) for b in rig.data.bones]
    for peran, nama in TULANG.items():
        berpasangan = peran in ("shoulder", "elbow", "wrist", "tips", "leg_upper", "leg_lower", "talons")
        for S in ("L", "R") if berpasangan else ("",):
            for n in nama:
                pola = "*".join(bersih(x) for x in n.split("*"))
                L = [b.name for b, a, s in semua if fnmatch.fnmatchcase(bersih(a), pola) and (s == S or not berpasangan)]
                if L:
                    T[peran + S] = L if "*" in n else L[:1]
                    break
    wajib = ["pelvis", "head", *(p + S for p in ("shoulder", "elbow", "wrist") for S in "LR")]
    kurang = [k for k in wajib if k not in T]
    if kurang:
        raise RuntimeError(f"Tulang belum ketemu: {', '.join(kurang)}. Isi TULANG di atas skrip. Nama yang ada di rig: {', '.join(b.name for b in rig.data.bones[:60])}" if len(rig.data.bones) < 61
                           else f"Tulang belum ketemu: {', '.join(kurang)}. Isi TULANG di atas skrip.")
    B = rig.data.bones
    for S in "LR":
        for a, b in (("shoulder", "elbow"), ("elbow", "wrist"), ("wrist", "tips"), ("leg_upper", "leg_lower"), ("leg_lower", "talons")):
            for x in T.get(b + S, []) if a + S in T else []:
                if T[a + S][0] not in [p.name for p in B[x].parent_recursive]:
                    raise RuntimeError(f"Tulang '{x}' harus menjadi anak dari '{T[a + S][0]}'. Atur Parent-nya di Edit Mode.")
    print("TULANG", {k: v for k, v in T.items()}, "| tidak ada:", [k for k in ("spine", "neck", "tail", "tipsL", "leg_upperL", "leg_lowerL", "talonsL") if k not in T] or "-")
    return T


# ================================================================ alat gerak

def ss(x, a=0.0, b=1.0):
    x = np.clip((np.asarray(x, "f8") - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def lembut(X, sigma):
    X = np.asarray(X, "f8")
    r = int(3 * sigma) + 1
    w = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    Y = np.pad(X.reshape(len(X), -1), ((r, r), (0, 0)), mode="edge")
    return np.stack([np.convolve(Y[:, i], w / w.sum(), "valid") for i in range(Y.shape[1])], 1).reshape(X.shape)


def kepak(f, awal, siklus):
    """Tinggi sayap -1..1 dan laju naiknya -1..1. Mulai dari atas; turunnya sedikit lebih lama dan bertenaga daripada naiknya."""
    p = 2 * math.pi * (np.asarray(f, "f8") - awal) / siklus
    q = p - .22 * np.sin(p)
    return np.cos(q), -np.sin(q)


def kurva(blok, jalur, i):
    a = blok.animation_data.action
    if hasattr(a, "fcurve_ensure_for_datablock"):
        return a.fcurve_ensure_for_datablock(blok, jalur, index=i)
    return a.fcurves.find(jalur, index=i) or a.fcurves.new(jalur, index=i)


def kunci(blok, jalur, F, X):
    """Keyframe BEZIER dengan handle AUTO_CLAMPED."""
    X, L = np.asarray(X, "f8").reshape(len(F), -1), []
    for i in range(X.shape[1]):
        c = kurva(blok, jalur, i)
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


# ================================================================ gerak tubuh: semua sudut dalam derajat, terhadap sumbu badan

F_ = np.arange(1, FRAME + 1, dtype="f8")


def rancang():
    """Kurva tiap bagian tubuh. raise = sayap naik, sweep = sayap maju, twist = tepi depan naik, pitch = mendongak."""
    f = F_
    G = {}
    # bobot tiap fase
    tukik = ss(f, 88, 104) * (1 - ss(f, 145, 161))                    # sayap merapat
    buka = ss(f, 147, 163) * (1 - ss(f, 199, 214))                    # sayap mengembang untuk mengerem
    lipat = lambda a, b: ss(f, a, b)                                  # melipat ke samping badan setelah mendarat
    terbang = (1 - ss(f, 86, 98))
    luncur = ss(f, 53, 66) * (1 - ss(f, 92, 100))                     # sayap diam terbentang di antara kepakan
    kuat1, kuat2 = terbang * (1 - .90 * luncur), ss(f, 155, 163) * (1 - ss(f, 193, 203))
    naik = {}

    def ruas(nama, t1):
        """Gelombang kepakan di satu ruas: (tinggi, tekukan saat naik, laju)."""
        a, va = kepak(f - t1, 1, SIKLUS)
        t2 = t1 * SIKLUS_REM / SIKLUS
        b, vb = kepak(f - t2, 163, SIKLUS_REM)
        return a * kuat1, b * kuat2, (np.maximum(0, va) ** 1.4 * kuat1 + .8 * np.maximum(0, vb) ** 1.4 * kuat2) * LIPAT_NAIK, va * kuat1 + vb * kuat2
    # --- bahu
    a, b, n, v = ruas("shoulder", TUNDA["shoulder"])
    G["shoulder"] = dict(raise_=9 * terbang + 5 * luncur + AYUN * a - 7 * tukik + 22 * buka + 31 * b - 36 * lipat(210, 232),
                         sweep=3 * terbang - 9 * n - 50 * tukik + 19 * buka - 60 * lipat(209, 230),
                         twist=6 * v - 4 * tukik + 24 * buka)
    # --- siku: tertinggal, dan menekuk saat sayap terangkat
    a, b, n, v = ruas("elbow", TUNDA["elbow"])
    G["elbow"] = dict(raise_=.36 * AYUN * a - 5 * terbang + 9 * b - 9 * n + 2 * tukik, sweep=25 * n + 72 * tukik - 6 * buka + 97 * lipat(207, 228), twist=5 * v)
    # --- pergelangan
    a, b, n, v = ruas("wrist", TUNDA["wrist"])
    G["wrist"] = dict(raise_=.30 * AYUN * a - 3 * terbang + 8 * b - 7 * n, sweep=-34 * n - 66 * tukik + 4 * buka - 126 * lipat(206, 227), twist=6 * v)
    # --- ujung sayap: melentur melawan arah kepakan
    a, b, n, v = ruas("tips", TUNDA["tips"])
    G["tips"] = dict(raise_=.42 * AYUN * a + 6 * (1 - lipat(204, 224)) * (1 - tukik) + 12 * b, sweep=-10 * n - 14 * tukik + 5 * buka - 9 * lipat(205, 226), twist=4 * v,
                     kipas=np.clip(.55 + .45 * buka + .25 * luncur - .75 * tukik - .85 * lipat(206, 226), 0, 1.1))
    # --- badan: naik saat sayap turun, turun saat sayap terangkat (satuan: bentang sayap)
    a1, _ = kepak(f - 2.0, 1, SIKLUS)
    b1, _ = kepak(f - 1.2, 163, SIKLUS_REM)
    G["bob"] = -.022 * a1 * kuat1 - .016 * b1 * kuat2
    napas = ss(f, 212, 226)
    dongak = 46 * ss(f, 150, 172) * (1 - ss(f, 193, 211))
    hentak = BOBOT * np.where(f >= SENTUH, np.exp(-np.maximum(0, f - SENTUH) / 8.0) * np.sin(np.clip(f - SENTUH, 0, 40) * math.pi / 13.0), 0)      # menahan beban, sedikit membal, lalu tenang
    hentak = np.where(hentak < 0, .35 * hentak, hentak) * 1.75
    G["hentak"] = lembut(hentak, .7) * (f >= SENTUH - 1)
    G["pelvis"] = .62 * dongak - 1.6 * _laju(a1, kuat1) + 7 * G["hentak"] - 3 * tukik + 4 * ss(f, 205, 225)
    G["spine"] = .38 * dongak + 1.2 * _laju(a1, kuat1) + 5 * ss(f, 208, 228) + 9 * G["hentak"] + 1.3 * napas * np.sin(2 * math.pi * (f - 212) / 62)
    G["napas"] = .0035 * napas * np.sin(2 * math.pi * (f - 212) / 62)
    # --- ekor: menutup saat menukik, mengembang dan menekan ke bawah saat mengerem
    G["tail"] = dict(pitch=2.5 * a1 * kuat1 - 2 * tukik + 24 * ss(f, 156, 170) * (1 - ss(f, 176, 194)) - 16 * ss(f, 180, 196) * (1 - ss(f, 200, 216)) + 6 * ss(f, 206, 226), kipas=.35 * terbang + .15 * luncur - .45 * tukik + 1.0 * buka)
    # --- kaki, sudut terhadap dunia: terlipat saat terbang, menjulur ke depan sebelum mendarat, lalu menahan beban
    lp = 1 - ss(f, 160, 182)
    jul = ss(f, 166, 186) * (1 - ss(f, SENTUH - 5, SENTUH + 3))
    h = np.maximum(0, G["hentak"])
    G["leg_upper"] = 34 * lp + 46 * jul + 25 * h + 5 * ss(f, SENTUH, SENTUH + 14)
    G["leg_lower"] = -108 * lp + 6 * jul - 46 * h - 9 * ss(f, SENTUH, SENTUH + 14)
    G["talons"] = -38 * lp + 34 * jul + 21 * h + 4 * ss(f, SENTUH, SENTUH + 14)
    # --- kepala: menatap ke depan; menoleh cepat setelah bertengger
    G["toleh"] = 36 * ss(f, 213, 220) - 60 * ss(f, 228, 235)
    G["tunduk"] = -10 * ss(f, 150, 170) * (1 - ss(f, 196, 206)) - 6 * ss(f, 214, 220)
    G["tukik"] = tukik
    return G


def _laju(a, kuat):
    return np.gradient(a) * SIKLUS / (2 * math.pi) * kuat


def rancang_jalur(W):
    """Laju, sudut turun, dan arah terbang tiap frame; dijumlahkan menjadi posisi yang berakhir di titik mendarat."""
    f = F_
    v = LAJU * W / FPS * (1 - .10 * ss(f, 55, 88) + .75 * ss(f, 95, 135) - .55 * ss(f, 146, 168))
    v = v * (1 - ss(f, 158, SENTUH + 1))
    turun = -2 - 3 * ss(f, 55, 85) - 40 * ss(f, 90, 118) + 38 * ss(f, 138, 166) - 14 * ss(f, 172, 190)      # derajat; minus = turun
    belok = 34 * ss(f, 40, 92) - 34 * ss(f, 8, 46) * .55 - 34 * (1 - .55) * 1.0                                # S pelan, berakhir lurus ke arah datang
    belok = belok - belok[-1]
    h = np.radians(ARAH_DATANG + lembut(belok, 5))
    g = np.radians(lembut(turun, 3))
    D = np.stack([np.cos(h) * np.cos(g), np.sin(h) * np.cos(g), np.sin(g)], 1)
    P = np.cumsum(D * v[:, None], 0)
    P -= P[SENTUH - 1]
    P[SENTUH - 1:] = 0
    miring = np.clip(lembut(-np.degrees(np.gradient(h)) * FPS * .75, 6), -26, 26)                              # + = miring ke kanan saat berbelok ke kanan
    return P, h, g, miring


# ================================================================ menulis ke rig

def utama():
    s = bpy.context.scene
    rig = bpy.data.objects.get(RIG) or next((o for o in s.objects if o.type == "ARMATURE"), None)
    if not rig or rig.type != "ARMATURE":
        raise RuntimeError(f"Armature '{RIG}' tidak ditemukan. Ganti RIG di atas skrip.")
    bpy.context.view_layer.update()
    T = kenali(rig)
    B = rig.data.bones
    s.render.fps, s.render.fps_base, s.frame_start, s.frame_end = FPS, 1, 1, FRAME
    # sumbu badan pada pose istirahat (ruang armature)
    pusat = lambda L: sum((B[n].head_local for n in L), V()) / len(L)
    kanan = pusat(T["wristR"]) - pusat(T["wristL"])
    depan = pusat(T["head"]) - pusat(T["pelvis"])
    atas = V((0, 0, 1))
    r0 = (kanan - atas * kanan.dot(atas)).normalized()
    f0 = atas.cross(r0).normalized()
    if f0.dot(depan) < 0:
        raise RuntimeError("Sayap kiri dan kanan tampaknya tertukar: kepala berada di belakang. Periksa akhiran L/R pada nama tulang.")
    for S, sg in (("R", 1), ("L", -1)):
        d = pusat(T["wrist" + S]) - pusat(T["shoulder" + S])
        if d.normalized().dot(r0 * sg) < .55:
            print("PERIKSA: pada pose istirahat sayap", S, "tidak terbentang ke samping. Hasil lipatan bisa salah.")
    ujung = [B[n].tail_local for S in "LR" for n in T.get("tips" + S, T["wrist" + S])]
    W0 = max(p.dot(r0) for p in ujung) - min(p.dot(r0) for p in ujung)
    ske = rig.matrix_world.to_scale().x
    W = W0 * ske
    Ru = lambda k, d: Matrix.Rotation(math.radians(d), 3, k)
    # aksi baru; aksi lama disimpan
    ad = rig.animation_data_create() if not rig.animation_data else rig.animation_data
    berjalur = any(c.type == "FOLLOW_PATH" for o in (rig, rig.parent) if o for c in o.constraints) or bool(rig.parent and rig.parent.animation_data and rig.parent.animation_data.action)
    buat = JALUR == "BUAT" or (JALUR == "AUTO" and not berjalur)
    if ad.action and not ad.action.name.startswith("Garuda_Terbang"):
        ad.action.use_fake_user = True
    lama = bpy.data.actions.get("Garuda_Terbang")
    if lama:
        bpy.data.actions.remove(lama)
    ad.action = bpy.data.actions.new("Garuda_Terbang")
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
        pb.rotation_mode = "QUATERNION"
    G = rancang()
    P, h, g, miring = rancang_jalur(W)
    # putaran badan di dunia untuk tiap frame
    dasar = Matrix((r0, f0, atas)).transposed()
    badan = []
    for i in range(FRAME):
        a = g[i] * (1 - float(ss(F_[i], 150, 176)))
        fw = V((math.cos(h[i]) * math.cos(a), math.sin(h[i]) * math.cos(a), math.sin(a)))
        r = fw.cross(V((0, 0, 1))).normalized()
        r = Matrix.Rotation(math.radians(miring[i]), 3, fw) @ r
        badan.append(Matrix((r, fw, r.cross(fw))).transposed() @ dasar.transposed())
    if not buat:
        badan = [Matrix.Identity(3)] * FRAME
    # --- putaran tiap tulang
    Q = {n: [] for L in T.values() for n in L}
    lat = lambda n: B[n].tail_local.dot(r0)
    diam = [q.to_quaternion() for q in badan]
    halus = lembut(np.array([[*q] for q in _searah(diam)]), 7)                                                   # arah pandang kepala: badan yang sudah diredam
    for i in range(FRAME):
        k = lambda nama, x: float(G[nama][x][i])
        Mp, Ms = Ru(r0, float(G["pelvis"][i])), Ru(r0, float(G["spine"][i]) / max(1, len(T.get("spine", []))))
        Q[T["pelvis"][0]].append(Mp)
        W_ = Mp
        for n in T.get("spine", []):
            Q[n].append(Ms)
            W_ = W_ @ Ms
        # leher dan kepala: membatalkan gerak badan supaya pandangan tetap tenang
        qh = Quaternion(halus[i]).normalized().to_matrix()
        tuju = badan[i].transposed() @ qh @ Ru(atas, -float(G["toleh"][i])) @ Ru(r0, float(G["tunduk"][i]))
        C = (W_.transposed() @ tuju).to_quaternion()
        leher = T.get("neck", [])
        redam = -float(G["bob"][i]) * 260                                                                       # leher menekuk melawan naik-turun badan
        sisa = C.to_matrix()
        for j, n in enumerate(leher):
            m = Quaternion().slerp(C, .62 / len(leher)).to_matrix() @ Ru(r0, redam if j == 0 else 0)
            Q[n].append(m)
            sisa = m.transposed() @ sisa
        Q[T["head"][0]].append(sisa)
        for S, sg in (("R", 1), ("L", -1)):
            for nama in ("shoulder", "elbow", "wrist", "tips"):
                L = sorted(T.get(nama + S, []), key=lat, reverse=sg < 0)
                for j, n in enumerate(L):
                    kp = 0
                    if nama == "tips" and len(L) > 1:                                                          # bulu ujung membuka dan menutup seperti jari
                        kp = (j / (len(L) - 1) - .5) * 34 * (k("tips", "kipas") - .55)
                    Q[n].append(Ru(f0, -sg * k(nama, "raise_")) @ Ru(atas, sg * (k(nama, "sweep") + kp)) @ Ru(r0, k(nama, "twist")))
            dg = -float(G["pelvis"][i])
            for nama, x in (("leg_upper", float(G["leg_upper"][i]) + dg * float(ss(F_[i], 160, 180))), ("leg_lower", float(G["leg_lower"][i])), ("talons", float(G["talons"][i]))):
                for n in T.get(nama + S, []):
                    Q[n].append(Ru(r0, x))
    # ekor: beberapa tulang sejajar mengembang seperti kipas; satu rantai cukup menekuk
    ekor = T.get("tail", [])
    kipas = len(ekor) > 1 and max(map(lat, ekor)) - min(map(lat, ekor)) > .02 * W0
    akar = [n for n in ekor if not any(p.name in ekor for p in B[n].parent_recursive)]
    for n in ekor:
        u = (lat(n) - min(map(lat, ekor))) / max(1e-6, max(map(lat, ekor)) - min(map(lat, ekor))) * 2 - 1 if kipas else 0
        for i in range(FRAME):
            Q[n].append(Ru(atas, u * 24 * float(G["tail"]["kipas"][i]) if n in akar else 0) @ Ru(r0, float(G["tail"]["pitch"][i]) / (1 if kipas else len(ekor))) @ Ru(f0, .35 * float(miring[i]) if n in akar and buat else 0))
    K = np.unique(np.r_[np.arange(0, FRAME, LANGKAH), SENTUH - 1, FRAME - 1])
    for n, L in Q.items():
        A = B[n].matrix_local.to_3x3().normalized()
        q = _searah([(A.transposed() @ m @ A).to_quaternion() for m in L])
        kunci(rig, f'pose.bones["{n}"].rotation_quaternion', F_[K], np.array([[*x] for x in q])[K])
    n = T["pelvis"][0]
    A = B[n].matrix_local.to_3x3().normalized()
    naik = (G["bob"] + G["napas"]) * W0
    kunci(rig, f'pose.bones["{n}"].location', F_[K], np.array([tuple(A.transposed() @ (atas * float(z))) for z in naik])[K])
    if len(ekor) == 1:                                                                                          # satu tulang ekor: dilebarkan
        A = B[ekor[0]].matrix_local.to_3x3().normalized()
        x = max(range(3), key=lambda c: abs(A.col[c].dot(r0)))
        X = np.ones((FRAME, 3))
        X[:, x] += .55 * np.maximum(-.4, G["tail"]["kipas"])
        kunci(rig, f'pose.bones["{ekor[0]}"].scale', F_[K], X[K])
    # --- angin kencang di ujung sayap selama menukik
    for S in "LR":
        for j, n in enumerate(T.get("tips" + S, [])):
            for c in range(1, 4):
                m = kurva(rig, f'pose.bones["{n}"].rotation_quaternion', c).modifiers.new("NOISE")
                m.scale, m.strength, m.phase, m.depth = 2.6 + .3 * c, .050 * ANGIN, 17.3 * c + 5.1 * j + (40 if S == "R" else 0), 1
                m.use_restricted_range, m.frame_start, m.frame_end, m.blend_in, m.blend_out = True, 94, 160, 14, 16
    # --- jalur dan cakar yang terkunci di atap
    if buat:
        jalur(s, rig, T, badan, P, K, r0)
    s.frame_set(1)
    print(f"TERBANG selesai: bentang {W:.1f} satuan, {len(Q)} tulang, {len(K)} keyframe per kurva, jalur", "dibuat skrip" if buat else "memakai yang sudah ada")


def _searah(L):
    out = []
    for q in L:
        q = q.copy()
        if out and out[-1].dot(q) < 0:
            q.negate()
        out.append(q)
    return out


def jalur(s, rig, T, badan, P, K, r0):
    """Tulis letak dan putaran rig, lalu kunci cakar di titik mendarat sejak frame SENTUH."""
    t = V(TITIK) if TITIK else None
    if not t:
        o = next((bpy.data.objects.get(n) for n in MENDARAT_DI if bpy.data.objects.get(n)), None)
        L = [x for x in (o, *o.children_recursive) if x.type == "MESH"] if o else []
        if L:
            A = [x for x in L if any(k in x.name.lower() for k in ("atap", "roof"))] or L
            W = [x.matrix_world @ V(b) for x in A for b in x.bound_box]
            c = sum(W, V()) / len(W)
            a = V((c.x, c.y, max(w.z for w in W) + 1))
            ok, p, *_ = s.ray_cast(bpy.context.evaluated_depsgraph_get(), a, V((0, 0, -1)))
            t = p if ok else a
        else:
            t = V((0, 0, 0))
    ind = rig.parent.matrix_world.inverted() if rig.parent else Matrix.Identity(4)
    rig.rotation_mode = "QUATERNION"
    q = _searah([(ind.to_quaternion().to_matrix() @ m).to_quaternion() for m in badan])
    X = np.array([tuple(ind @ (t + V(p))) for p in P])
    kunci(rig, "location", F_[K], X[K])
    kunci(rig, "rotation_quaternion", F_[K], np.array([[*x] for x in q])[K])
    kaki = [n for S in "LR" for n in T.get("talons" + S, T.get("leg_lower" + S, []))]
    if not kaki:
        return
    # telapak terendah diukur dari mesh bila ada, kalau tidak dari ujung tulang
    s.frame_set(FRAME)
    dg = bpy.context.evaluated_depsgraph_get()
    pos = lambda: sum(((rig.matrix_world @ rig.pose.bones[n].head) for n in kaki), V()) / len(kaki)
    c, rendah = pos(), min((rig.matrix_world @ rig.pose.bones[n].tail).z for n in kaki)
    W = (rig.data.bones[T["wristR"][0]].head_local - rig.data.bones[T["wristL"][0]].head_local).length * rig.matrix_world.to_scale().x
    for o in [o for o in s.objects if o.type == "MESH" and (o.parent == rig or any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers))]:
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        v = np.empty(len(m.vertices) * 3, "f4")
        m.vertices.foreach_get("co", v)
        M = np.array(e.matrix_world)
        v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        e.to_mesh_clear()
        d = v[np.hypot(v[:, 0] - c.x, v[:, 1] - c.y) < .14 * W]
        if len(d):
            rendah = min(rendah, float(d[:, 2].min()))
    sol = c.z - rendah
    geser = np.zeros((FRAME, 3))
    for i in range(SENTUH - 1, FRAME):
        s.frame_set(i + 1)
        geser[i] = np.array(t + V((0, 0, sol)) - pos())
    geser[:SENTUH - 1] = geser[SENTUH - 1]                            # seluruh jalur masuk ikut terangkat setinggi kaki
    G = ind.to_3x3()
    kunci(rig, "location", F_[K], (X + geser @ np.array(G).T)[K])
    print("MENDARAT di", [round(x, 2) for x in t], "frame", SENTUH, "| tinggi badan di atas cakar", round(float(geser[SENTUH - 1][2]), 2))


if __name__ == "__main__":
    utama()
