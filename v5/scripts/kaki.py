"""Luruskan gerak kaki hero: telapak rata saat menapak, lutut searah ujung kaki, dan jarak pijakan seperti orang berjalan.

Pose asli model berdiri dengan kaki terbuka (kiri 39 derajat, kanan 25 derajat). Rekaman gerak menganggap kaki lurus,
sehingga telapak ikut miring ke samping. Di sini arah telapak dibangun ulang dari mesh sepatunya; bentuk model tidak diubah.
Irama langkah, jungkitan tumit, dan laju tetap dari rekaman.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector as V

SISI = (("Left", 1), ("Right", -1))
KELUAR = 6.0                   # derajat ujung kaki ke luar saat berjalan
LEBAR = .060                   # jarak bola kaki dari garis tengah saat berjalan (meter)
BERDIRI = (11.0, .095)         # hal yang sama untuk tapakan lama (berdiri diam)
LUTUT = 8.0                    # tekukan lutut paling lurus; lutut manusia tidak terkunci saat berjalan
ANGKAT = .045                  # celah telapak ke lantai di tengah ayunan


def ss(x, a=0., b=1.):
    x = np.clip((np.asarray(x, "f8") - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def halus(a, s):
    a = np.asarray(a, "f8")
    r = int(3 * s) + 1
    w = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    return np.convolve(np.pad(a, r, mode="edge"), w / w.sum(), "valid")


def B(yaw, pitch):
    """Putaran dari menghadap -Y ke arah yaw (derajat, + = ke +X) dengan ujung naik pitch derajat."""
    return Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(-pitch), 3, "X")


def bingkai(u, f):
    u = u.normalized()
    y = (f - u * u.dot(f)).normalized()
    return Matrix((y.cross(u), y, u)).transposed()


def sepatu(o):
    """Titik telapak tiap sepatu pada pose diam, bobot jari kakinya, dan arah sepatunya."""
    nama = {g.index: g.name for g in o.vertex_groups}
    out = {}
    for S, _ in SISI:
        L = []
        for v in o.data.vertices:
            w = {nama[g.group]: g.weight for g in v.groups}
            if w.get(S + "Foot", 0) + w.get(S + "ToeBase", 0) > .9:
                L.append((*v.co, w.get(S + "ToeBase", 0)))
        L = np.array(L)
        L = L[L[:, 2] < L[:, 2].min() + .035]
        q = L[L[:, 2] < L[:, 2].min() + .012][:, :2]
        d = np.linalg.eigh(np.cov((q - q.mean(0)).T))[1][:, 1]
        d *= np.sign(-d[1])
        out[S] = L[:, :3], L[:, 3], math.degrees(math.atan2(d[0], -d[1]))
    return out


def tapakan(T, batas=.021):
    """Rentang frame saat bola kaki diam di tanah."""
    n = len(T)
    v = np.r_[np.linalg.norm(np.diff(T[:, :2], axis=0), axis=1), 0]
    v = np.maximum(v, np.r_[0, v[:-1]])
    on = (T[:, 2] < np.percentile(T[:, 2], 2) + .024) & (v < batas)
    for i in range(1, n - 1):
        on[i] |= on[i - 1] and on[i + 1]
    L, i = [], 0
    while i < n:
        if on[i]:
            j = i
            while j + 1 < n and on[j + 1]:
                j += 1
            if j - i >= 2:
                L.append([i, j])
            i = j + 1
        else:
            i += 1
    # tapakan yang terputus sesaat di tempat yang sama digabung
    M = []
    for a, b in L:
        if M and np.linalg.norm(T[M[-1][0]:M[-1][1] + 1, :2].mean(0) - T[a:b + 1, :2].mean(0)) < .10:
            M[-1][1] = b
        else:
            M.append([a, b])
    return M


def rapatkan(L, n):
    """Panjangkan tapakan di celah saat kedua kaki sama-sama lepas, supaya langkahnya jalan, bukan lompat. Mengembalikan rentang baru."""
    E = {S: [list(q) for q in L[S]] for S in L}
    ada = np.zeros(n, bool)
    for S in E:
        for a, b in E[S]:
            ada[a:b + 1] = True
    f = 0
    while f < n:
        if ada[f]:
            f += 1
            continue
        g = f
        while g + 1 < n and not ada[g + 1]:
            g += 1
        akhir = [q for S in E for q in E[S] if q[1] == f - 1]
        awal = [q for S in E for q in E[S] if q[0] == g + 1]
        if akhir and awal and g - f < 9:
            t = f + int(round((g - f) * .6))                    # kaki belakang bertumpu lebih lama di ujungnya, lalu kaki depan mendarat
            akhir[0][1], awal[0][0] = t, t + 1                  # bergantian tepat, tanpa memaksa kedua kaki menjangkau sekaligus
        f = g + 1
    return E


def lurus(sk, P, lantai=0., rentang=None, naik=lambda f: 1., nama="Part3"):
    """Ubah tulang kaki di P. rentang = {sisi: [[awal, akhir], ...]} bila tapakan sudah diketahui."""
    n = len(P)
    X = sepatu(bpy.data.objects[nama])
    WH = [sk.fk(p) for p in P]
    pinggul = np.array([h["Hips"][:] for _, h in WH])
    tengah = halus(pinggul[:, 0], 12)
    R = {}
    asli = {S: [list(q) for q in (rentang or {}).get(S) or tapakan(np.array([h[S + "ToeBase"][:] for _, h in WH]))] for S, _ in SISI}
    panjang = rapatkan(asli, n)
    for S, sx in SISI:
        T = np.array([h[S + "ToeBase"][:] for _, h in WH])
        L = asli[S]
        sol, wt, yaw0 = X[S]
        d0 = V((math.sin(math.radians(yaw0)), -math.cos(math.radians(yaw0)), 0))
        q0 = sk.rest[S + "Foot"].inverted()
        ujung = np.array([math.degrees(math.asin(max(-1, min(1, (w[S + "Foot"] @ q0 @ d0).z)))) for w, _ in WH])
        datar = np.concatenate([ujung[a + (b - a) // 4: b - (b - a) // 3 + 1] for a, b in L]) if L else ujung
        ujung = ujung - np.median(datar)
        ujung = np.clip(np.sign(ujung) * np.maximum(0, np.abs(ujung) - 3), -52, 24)
        tempat, menapak = [], np.zeros(n)
        for (a, b), (a1, b1) in zip(L, panjang[S]):
            lama = float(ss(b - a, 26, 44))                         # tapakan panjang = berdiri
            x = tengah[a:min(b, a + 12) + 1].mean() + sx * (LEBAR + (BERDIRI[1] - LEBAR) * lama)
            tempat.append((a1, b1, np.array([x, np.median(T[a:b + 1, 1])]), KELUAR + (BERDIRI[0] - KELUAR) * lama))
            menapak[a1:b1 + 1] = 1
            for f in range(a, b + 1):                                # berdiri diam: seluruh telapak di lantai
                ujung[f] *= 1 - lama * float(ss(f, a + 8, a + 18))
        ujung = halus(ujung, .8)
        bola, celah, yaw = np.zeros((n, 2)), np.zeros(n), np.full(n, KELUAR)
        if not tempat:
            raise RuntimeError("Tidak ada tapakan " + S)
        for a, b, c, y in tempat:
            bola[a:b + 1], yaw[a:b + 1] = c, y
        a, b, c, y = tempat[0]
        bola[:a], yaw[:a] = T[:a, :2] + (c - T[a, :2]), y
        bola[:a, 0] = c[0]
        celah[:a] = np.maximum(0, T[:a, 2] - T[a, 2])
        a, b, c, y = tempat[-1]
        bola[b + 1:], yaw[b + 1:] = T[b + 1:, :2] + (c - T[b, :2]), y
        bola[b + 1:, 0] = c[0]
        celah[b + 1:] = np.maximum(0, T[b + 1:, 2] - T[b, 2])
        for (_, b, c0, y0), (a, _, c1, y1) in zip(tempat, tempat[1:]):      # ayunan antara dua tapakan
            f = np.arange(b, a + 1)
            t = (f - b) / (a - b)
            maju = T[a, 1] - T[b, 1]
            u = np.clip((T[f, 1] - T[b, 1]) / maju, 0, 1) if abs(maju) > .04 else ss(t)
            u = np.maximum.accumulate(u)
            u = u * (1 - ss(t, .8, 1)) + ss(t, .8, 1) * np.maximum(u, t)
            u[0], u[-1] = 0, 1
            bola[f] = c0 + (c1 - c0) * u[:, None]
            bola[f, 0] += sx * .012 * np.sin(math.pi * t)            # kaki yang diayun lewat sedikit di luar kaki tumpuan
            yaw[f] = y0 + (y1 - y0) * t + 3 * np.sin(math.pi * t)
            jauh = float(np.linalg.norm(c1 - c0))
            celah[f] = ANGKAT * float(ss(jauh, .04, .40)) * np.sin(math.pi * t) ** .9
        kontak = np.clip(halus(menapak, 1.6) * 1.6, 0, 1)
        jari = halus(np.where(ujung < 0, ujung * (1 - .92 * kontak), ujung), 1.4)      # tumit terangkat: jari kaki tetap rata di lantai
        R[S] = dict(sol=sol, wt=wt, yaw0=yaw0, ujung=ujung, jari=jari, bola=bola, celah=celah, yaw=yaw, tempat=tempat)
    # letak pergelangan yang membuat titik telapak terendah berada tepat di lantai (atau setinggi celahnya)
    A = {}
    for S, sx in SISI:
        r = R[S]
        j0, a0 = np.array(sk.head[S + "ToeBase"]), np.array(sk.head[S + "Foot"])
        L = []
        for f in range(n):
            b0 = np.array(B(r["yaw0"], 0)).T
            Mk = np.array(B(sx * r["yaw"][f], r["ujung"][f])) @ b0
            Mj = np.array(B(sx * r["yaw"][f], r["jari"][f])) @ b0
            q = r["sol"] - j0
            z = ((q @ Mk.T) * (1 - r["wt"][:, None]) + (q @ Mj.T) * r["wt"][:, None])[:, 2].min()
            c = np.array([*r["bola"][f], lantai + r["celah"][f] - z])
            L.append((c + Mk @ (a0 - j0), Mk, Mj))
        A[S] = L
    la = {S: (sk.head[S + "Leg"] - sk.head[S + "UpLeg"]).length for S, _ in SISI}
    lb = {S: (sk.head[S + "Foot"] - sk.head[S + "Leg"]).length for S, _ in SISI}
    pangkal = {S: np.array([h[S + "UpLeg"][:] for _, h in WH]) for S, _ in SISI}

    def tinggi(S, f, tekuk):
        """Tinggi pangkal paha supaya lutut menekuk sebesar `tekuk` derajat."""
        d2 = la[S] ** 2 + lb[S] ** 2 + 2 * la[S] * lb[S] * math.cos(math.radians(tekuk))
        g = A[S][f][0][:2] - pangkal[S][f][:2]
        return A[S][f][0][2] + math.sqrt(max(.01, d2 - g @ g)) - pangkal[S][f][2]
    tumpu = [tinggi(S, f, 11) for S, _ in SISI for a, b, *_ in R[S]["tempat"] for f in range(a + (b - a) // 3, b - (b - a) // 3 + 1) if b - a < 30]
    angkat = max(-.03, min(.05, float(np.median(tumpu)))) if tumpu else 0
    dz = angkat * np.array([naik(f) for f in range(n)])
    batas = np.array([min(tinggi(S, f, LUTUT) for S, _ in SISI) for f in range(n)])
    for _ in range(8):                                               # turunkan pinggul dengan halus bila kaki tidak sampai
        lebih = np.maximum(0, dz - batas)
        if lebih.max() < .0008:
            break
        dz = dz - halus(np.array([lebih[max(0, f - 2):f + 3].max() for f in range(n)]), 1.5) * 1.05
    dz = np.minimum(halus(dz, 1.2), batas + .001)
    RI = sk.rest["Hips"].inverted()
    # tekukan lutut dihaluskan di dekat posisi lurus: di sana selisih beberapa milimeter saja sudah membuat lutut tersentak
    jangkau, geser = {}, 0
    for S, _ in SISI:
        d = np.array([np.linalg.norm(A[S][f][0] - pangkal[S][f] - [0, 0, dz[f]]) for f in range(n)])
        d = np.minimum(d, (la[S] + lb[S]) * .9996)
        k = np.degrees(np.arccos(np.clip((d * d - la[S] ** 2 - lb[S] ** 2) / (2 * la[S] * lb[S]), -1, 1)))
        w = 1 - ss(k, 20, 34)
        k = k * (1 - w) + halus(k, 1.3) * w
        baru = np.sqrt(la[S] ** 2 + lb[S] ** 2 + 2 * la[S] * lb[S] * np.cos(np.radians(k)))
        geser = max(geser, float(np.abs(baru - d).max()))
        jangkau[S] = baru
    for f, p in enumerate(P):
        q, l = p
        P[f] = p = (q, l + RI @ V((0, 0, dz[f])))
        for S, sx in SISI:
            W, H = sk.fk(p)
            pa, lu, mk = (S + k for k in ("UpLeg", "Leg", "Foot"))
            hip, (ank, Mk, Mj) = H[pa], A[S][f]
            v = V(ank) - hip
            d = float(jangkau[S][f])
            v.normalize()
            y, y0 = math.radians(R[S]["yaw"][f] * .75) * sx, math.radians(R[S]["yaw0"])
            depan, depan0 = V((math.sin(y), -math.cos(y), 0)), V((math.sin(y0), -math.cos(y0), 0))
            ca = (la[S] ** 2 + d * d - lb[S] ** 2) / (2 * la[S] * d)
            arah = (depan - v * depan.dot(v)).normalized()
            lutut = hip + v * la[S] * ca + arah * la[S] * math.sqrt(max(0, 1 - ca * ca))
            for b, u, k in ((pa, lutut - hip, (S + "UpLeg", S + "Leg")), (lu, hip + v * d - lutut, (S + "Leg", S + "Foot"))):
                u0 = sk.head[k[1]] - sk.head[k[0]]
                sk.set(p, W, b, bingkai(u, depan) @ bingkai(u0, depan0).transposed() @ sk.rest[b])
            sk.set(p, W, mk, Matrix(Mk.tolist()) @ sk.rest[mk])
            sk.set(p, W, S + "ToeBase", Matrix(Mj.tolist()) @ sk.rest[S + "ToeBase"])
    print("KAKI lurus:", {S: len(R[S]["tempat"]) for S, _ in SISI}, "tapakan | pinggul digeser cm", round(100 * float(dz.min()), 1), "-", round(100 * float(dz.max()), 1), "| telapak bergeser maks mm", round(1000 * geser, 1))
    return R
