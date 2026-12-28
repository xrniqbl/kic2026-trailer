"""Garuda bercahaya: model bulu demi bulu, rangka, dan gerak terbangnya. Dipakai oleh panggung.py.

Burung ini rancangan sendiri: garuda berjambul dan berekor juntai, bukan Lambang Negara (tanpa perisai dan pita).
Sumbu burung: X kanan, Y depan, Z punggung. Semua tulang tanpa induk; tiap tulang menyimpan perpindahan dari pose diam.
Uji sendiri: blender -b --python v5/scripts/garuda.py -- <gambar.jpg> <detik,detik,...> [dekat]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector as V

DURASI, TIBA = 13.5, 9.0                # panjang adegan; saat burung berhenti di atas stage
LAHIR, GRAV, IRAMA = True, 9.8, 1.      # muncul dari piala; tarikan untuk kemiringan saat belok; pengali laju kepak
LUNCUR = ((2.3, 4.5), (5.7, 7.2))       # rentang detik saat burung melayang tanpa mengepak
FPS = 24
rnd = random.Random(45)
# bahu, siku, pergelangan, ujung tangan (sisi kanan)
BAHU, SIKU, PERGELANGAN, UJUNG = V((.24, .36, .14)), V((1.02, .06, .20)), V((1.84, .52, .20)), V((2.46, .34, .18))
PINGGUL_EKOR = V((0, -.98, .02))
CERMIN = Matrix.Diagonal((-1, 1, 1, 1))


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * x * (x * (6 * x - 15) + 10)


def campur(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------ bentuk

class Jaring:
    """Kumpulan titik, bidang, UV, sifat, dan bobot tulang yang akhirnya menjadi satu mesh."""

    def __init__(self):
        self.v, self.f, self.uv, self.sifat, self.bobot, self.mat = [], [], [], [], [], []

    def tambah(self, v, f, uv, sifat, bobot, mat=0):
        k = len(self.v)
        self.v += [tuple(p) for p in v]
        self.f += [tuple(i + k for i in q) for q in f]
        self.uv += uv
        self.sifat += sifat
        self.bobot += bobot
        self.mat += [mat] * len(f)


def bulu(J, pangkal, arah, muka, L, W, tulang, rentang=(0., 0.), nada=.5, lengkung=.10, asim=0., celah=0., nx=3, ny=10, ujung=.35, meruncing=1., mat=0):
    """Satu bulu. arah = ke ujung, muka = sisi atas. tulang = fungsi(v 0..1) -> [(nama, bobot)]. rentang = jarak dari badan di pangkal dan ujung (0..1), untuk kilau berjalan."""
    y = V(arah).normalized()
    z = V(muka)
    z = (z - y * z.dot(y)).normalized()
    q = Matrix.Rotation(rnd.gauss(0, .055 if L > .6 else .17), 3, y)      # tiap helai sedikit terpuntir
    z = q @ z
    x = y.cross(z)
    acak, serong = rnd.random(), rnd.gauss(0, .020 if L > .6 else .075)
    L *= 1 + rnd.gauss(0, .015 if L > .6 else .08)
    v, uv, sf, bb = [], [], [], []
    for j in range(ny + 1):
        t = j / ny
        w = min(1, (t / .16) ** .6) * (1 - max(0, (t - (1 - ujung)) / ujung) ** 2.2) ** .5 if t < 1 else .02
        w *= campur(1, meruncing, t)
        if celah and t > .52:                                # bulu terbang luar menyempit ke ujung, seperti elang
            w *= 1 - celah * ss(t, .50, .64)
        for i in range(-nx, nx + 1):
            u = i / nx
            sisi = W * (1 + asim * (1 if u > 0 else -1)) * w * u
            p = V(pangkal) + y * (L * t) + x * (sisi + serong * L * t * t) + z * (lengkung * L * (math.sin(t * math.pi * .62) * .55 - .55 * t * t) - W * .22 * u * u * w)
            v.append(p)
            uv.append((.5 + u / 2, t))
            sf.append((nada, acak, campur(rentang[0], rentang[1], t), min(1, L / 2.)))
            bb.append(tulang(t))
    m = 2 * nx + 1
    f = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(ny) for i in range(2 * nx)]
    J.tambah(v, f, uv, sf, bb, mat)
    # Serabut tepi mengikuti arah dan bobot helai induk. Tambahkan hanya di sekitar wajah.
    if V(pangkal).y > 1.05 and nx >= 2 and W > .007:
        rng = random.Random(acak)
        for sign in (-1, 1):
            for j in range(3,ny):
                if rng.random() < .25:
                    continue
                i = j*m + nx + sign*(nx-1)
                a = v[i].lerp(v[i+sign],rng.uniform(.3,.8))
                b = v[i+sign] + y*(L*rng.uniform(.06,.21)) + z*(W*rng.uniform(.04,.18))
                uj = b + x*(sign*W*rng.uniform(.05,.23)) + y*(L*.08)
                lebar = x*(W*rng.uniform(.014,.042))
                J.tambah([a-lebar,a+lebar,b+lebar*.6,b-lebar*.6,uj], [(0,1,2,3),(3,2,4)],
                         [(.60,.57),(.72,.57),(.78,.81),(.66,.81),(.77,.95)],
                         [sf[i]]*5,[bb[i]]*2+[bb[i+m]]*3,mat)


def tabung(J, titik, jari, tulang, nada=.4, seg=16, mat=1, tutup=True):
    """Permukaan melingkar sepanjang titik; jari = (lebar, tinggi) tiap titik."""
    v, uv, sf, bb = [], [], [], []
    n = len(titik)
    for k, (p, (a, b)) in enumerate(zip(titik, jari)):
        d = (V(titik[min(n - 1, k + 1)]) - V(titik[max(0, k - 1)])).normalized()
        x = V((1, 0, 0)) - d * d.x
        x.normalize()
        z = x.cross(d)
        for i in range(seg):
            q = 2 * math.pi * i / seg
            v.append(V(p) + x * a * math.cos(q) + z * b * math.sin(q))
            uv.append((i / seg, k / (n - 1)))
            sf.append((nada, .5, 0., .3))
            bb.append(tulang(k / (n - 1), V(p)))
    f = [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for k in range(n - 1) for i in range(seg)]
    if tutup:
        f += [tuple(range(seg - 1, -1, -1)), tuple(range((n - 1) * seg, n * seg))]
    J.tambah(v, f, uv, sf, bb, mat)


# potongan badan: y, z, setengah lebar, setengah tinggi
BADAN = [(-1.00, .02, .07, .055), (-.80, .01, .15, .12), (-.52, -.02, .27, .24), (-.18, -.06, .385, .355), (.16, -.06, .450, .420), (.44, -.03, .456, .432), (.66, .055, .355, .352),
         (.84, .135, .300, .292), (1.00, .227, .265, .255), (1.15, .35, .190, .195), (1.29, .40, .184, .182), (1.42, .41, .160, .152), (1.49, .394, .121, .118), (1.536, .383, .065, .064)]


def kulit(y):
    """Pusat dan jari-jari badan di y, dihaluskan."""
    k = next((i for i in range(len(BADAN) - 1) if y <= BADAN[i + 1][0]), len(BADAN) - 2)
    t = min(1, max(0, (y - BADAN[k][0]) / (BADAN[k + 1][0] - BADAN[k][0])))
    t = campur(t, t * t * (3 - 2 * t), .5)
    return tuple(campur(a, b, t) for a, b in zip(BADAN[k][1:], BADAN[k + 1][1:]))


def permukaan(y, q):
    """Titik di kulit badan pada y dan sudut q, sama persis dengan bentuk tabung badan."""
    z, a, b = kulit(y)
    d = V((0, .08, kulit(min(1.6, y + .04))[0] - kulit(max(-1., y - .04))[0])).normalized()
    return V((0, y, z)) + V((a * math.cos(q), 0, 0)) + V((1, 0, 0)).cross(d) * b * math.sin(q)


def rapat(titik, jari, n=5):
    """Haluskan potongan tabung dengan kurva Catmull-Rom."""
    P = [tuple(p) + tuple(r) for p, r in zip(titik, jari)]
    out = []
    for k in range(len(P) - 1):
        a, b, c, d = P[max(0, k - 1)], P[k], P[k + 1], P[min(len(P) - 1, k + 2)]
        for i in range(n):
            t = i / n
            out.append(tuple(.5 * (2 * q + (r - p_) * t + (2 * p_ - 5 * q + 4 * r - s_) * t * t + (3 * q - p_ - 3 * r + s_) * t ** 3) for p_, q, r, s_ in zip(a, b, c, d)))
    out.append(P[-1])
    return [o[:3] for o in out], [(max(.0008, o[3]), max(.0008, o[4])) for o in out]


def bobot_badan(y):
    """Badan, dua ruas leher, dan kepala, berpindah halus sepanjang y."""
    a, b, c = ss(y, .48, .80), ss(y, .78, 1.05), ss(y, 1.02, 1.26)
    return [("badan", 1 - a), ("leher1", a * (1 - b)), ("leher2", a * b * (1 - c)), ("kepala", a * b * c)]


def bobot_sayap(p, s):
    """Bobot tulang sayap untuk titik di sisi kanan; s = akhiran sisi."""
    x = abs(p[0])
    b, a, h = ss(x, .10, .42), ss(x, SIKU.x - .22, SIKU.x + .22), ss(x, PERGELANGAN.x - .16, PERGELANGAN.x + .16)
    return [("badan", 1 - b), ("atas" + s, b * (1 - a)), ("bawah" + s, b * a * (1 - h)), ("tangan" + s, b * a * h)]


def garis_sayap(u):
    """Titik pada garis tulang sayap kanan, u = 0 bahu .. 3 ujung tangan."""
    P = (BAHU, SIKU, PERGELANGAN, UJUNG)
    k = min(2, int(u))
    return P[k].lerp(P[k + 1], u - k)


def susun_terbang():
    """Bulu terbang sisi kanan: (nama, titik pangkal, arah, panjang, lebar, campuran tangan 0..1, ruas, urutan 0..1)."""
    F = []
    for i in range(6):                                       # tersier di lengan atas
        t = i / 5
        F.append((f"t{i}", BAHU.lerp(SIKU, .22 + .70 * t) + V((0, -.05, .0)), V((campur(-.02, .06, t), -1, -.02)), campur(.74, .92, t), .105, 0., 1, .12 + .16 * t))
    for i in range(13):                                      # sekunder di lengan bawah
        t = i / 12
        F.append((f"s{i}", SIKU.lerp(PERGELANGAN, .02 + .94 * t) + V((0, -.05, 0)), V((campur(.07, .34, t), -1, -.02)), campur(.96, 1.20, t), .108, ss(t, .55, 1.3) * .5, 2, .30 + .26 * t))
    for i in range(11):                                      # primer di tangan, terbuka seperti jari
        t = i / 10
        a = math.radians(campur(-66, 9, t ** .92))
        F.append((f"p{i}", PERGELANGAN.lerp(UJUNG, .04 + .94 * t) + V((0, -.03 * (1 - t), 0)), V((math.cos(a), math.sin(a), 0)), campur(1.30, 1.42, math.sin(math.pi * (.25 + .60 * t))) + .28 * math.sin(math.pi * min(1, t * 1.02)), campur(.152, .113, t), campur(.5, 1, ss(t, 0, .35)), 3, .58 + .42 * t))
    return F


def wajah(J):
    """Bentuk dalam ruang kepala sebelum pembesaran. Pertahankan indeks material ekspor GPU."""
    kep = lambda t, p=None: [("kepala", 1.)]

    def bidang(baris, mat, balik=False, lingkar=False):
        # Tiap baris berisi (titik, uv, nada). Penampang melingkar tanpa duplikasi sambungan.
        n = len(baris[0])
        titik, uv, sifat = zip(*(v for b in baris for v in b))
        muka = []
        for j in range(len(baris) - 1):
            for i in range(n if lingkar else n - 1):
                a, b = j*n + i, j*n + (i+1) % n
                f = (a, b, b+n, a+n)
                muka.append(f[::-1] if balik else f)
        J.tambah(list(titik), muka, list(uv), [(x, .5, 0., .3) for x in sifat],
                 [kep(0)] * len(titik), mat)

    def rahang(profil, bawah=False):
        # Lebar maksimum dekat bibir. Punggung cembung, sisi dalam hampir rata.
        P, R = rapat([(0, y, z) for y, z, a, b in profil], [(a,b) for y,z,a,b in profil], 6)
        baris = []
        for j, ((_,y,z), (a,b)) in enumerate(zip(P, R)):
            t = j/(len(P)-1)
            row = []
            for i in range(48):
                q = math.tau*i/48
                h = math.sin(q)
                x = a*math.cos(q)*(1-.21*max(0,h))
                tinggi = b*h*(1 if h > 0 else .085)
                # Di ujung, punggung menjorok ke depan agar kait tidak melipat ke dalam.
                maju = 0. if bawah else max(0,h)*ss(t,.56,.84)*min(.044,1.27*b)
                row.append(((x,y+maju,z + (-tinggi if bawah else tinggi)), (i/48,t), .76 if bawah else .95))
            baris.append(row)
        bidang(baris, 2, balik=not bawah, lingkar=True)

    rahang([(1.424,.364,.115,.052), (1.488,.349,.117,.113), (1.542,.353,.101,.136),
            (1.599,.354,.079,.127), (1.662,.342,.058,.096), (1.675,.309,.035,.067),
            (1.678,.284,.019,.036), (1.683,.251,.001,.001)])
    rahang([(1.424,.351,.110,.045), (1.488,.334,.113,.053), (1.542,.338,.095,.053),
            (1.599,.340,.073,.043), (1.641,.334,.050,.029), (1.676,.312,.002,.002)], True)
    for sx in (-1, 1):
        # Garis gelap di antara kedua rahang.
        jalur = [(sx*x,y,z) for x,y,z in ((.144,1.416,.364),(.121,1.474,.344),(.102,1.542,.345),
                                            (.079,1.599,.347),(.055,1.643,.338),(.031,1.675,.316))]
        tabung(J, *rapat(jalur, [(.002,.003),(.006,.006),(.004,.007),(.003,.006),(.003,.004),(.001,.001)]), kep, .02, 12)
        # Cekungan lubang hidung dan bibir tanduk yang mengelilinginya.
        pusat = V((sx*.085,1.554,.412))
        luar = V((sx*.86,.39,.33)).normalized()
        depan = V((-sx*.43,.89,.19)).normalized()
        atas = luar.cross(depan)*sx
        cincin = []
        for r,h in ((.025,.000),(.65,.001),(1.,.004),(1.18,.005),(1.55,-.004)):
            row = []
            for i in range(36):
                q = math.tau*i/36
                p = pusat + luar*h + depan*(r*.019*math.cos(q)) + atas*(r*.009*math.sin(q))
                row.append((p,(i/36,.34),.65))
            cincin.append(row)
        bidang(cincin[:3],1,sx>0,True)
        bidang(cincin[2:],2,sx>0,True)

        # Kornea cembung dengan koordinat radial. Pupil dan iris berbagi satu permukaan.
        c = V((sx*.133,1.448,.441))
        n = V((sx*.744,.668,0)).normalized()
        h = V((-n.y*sx,abs(n.x),0))
        z = V((0,0,1))
        kornea = []
        for j in range(17):
            r = max(.0001,j/16)
            row = []
            for i in range(64):
                q = math.tau*i/64
                u,v = r*math.cos(q),r*math.sin(q)
                p = c + h*(u*.040) + z*(v*.040) + n*(.010+.020*math.sqrt(1-.94*r*r))
                row.append((p,(.5+u*.5,.5+v*.5),r))
            kornea.append(row)
        bidang(kornea,3,sx>0,True)

        # Kelopak membentuk bukaan miring dan menyatu dengan pelipis.
        for tanda in (1,-1):
            lipatan = []
            for j,(lebar,tinggi,tebal,rona) in enumerate(((.041,.022,.001,.025),(.044,.026,.006,.17),
                                                           (.049,.032,.005,.40),(.062,.046,-.003,.21),
                                                           (.079,.067,-.028,.09))):
                row = []
                for i in range(49):
                    u = i/24-1
                    a = math.sqrt(max(0,1-u*u))
                    x = lebar*u
                    y = -.010*u + tanda*(.0002+a*tinggi*(1 if tanda>0 else 1.28))
                    d = .010 + .020*math.sqrt(max(.04,1-.94*((x/.040)**2+(y/.040)**2)))
                    p = c + h*x + z*y + n*(d+tebal)
                    row.append((p,(i/48,j/4),rona))
                lipatan.append(row)
            bidang(lipatan,1,sx*tanda<0)
        # Tulang alis, alur dari pangkal paruh ke pelipis.
        alis = [(sx*x,y,z0) for x,y,z0 in ((.053,1.535,.472),(.101,1.505,.467),(.145,1.468,.480),
                                           (.167,1.421,.495),(.167,1.369,.502),(.143,1.311,.507))]
        tabung(J,*rapat(alis,[(.011,.012),(.019,.016),(.020,.015),(.017,.013),(.015,.014),(.007,.006)]),kep,.42,20)
        # Bulu pendek sepanjang tepi pelipis menutup peralihan kulit ke bulu kepala.
        for k in range(24):
            t = k/23
            p = V((sx*(.094+.090*t),1.525-.12*t,.475+.030*t))
            for j in range(3):
                q = p + V((sx*j*.004, .002*j, -.006*j))
                bulu(J,q,V((sx*(.81-.77*t),-1,.23-.09*t)),V((sx,.62,.46)),
                     .045+.030*t,.008,kep,(0,.05),.94-.17*j,.048,nx=2,ny=6,meruncing=.55)
        for k in range(22):
            t = k/21
            p = c + h*(.050-.093*t) - z*(.041+.005*math.sin(math.pi*t)-.012*t) + n*.016
            bulu(J,p,V((sx*(.73-.59*t),-1,-.36+.39*t)),n,.052+.034*t,.009,kep,(0,.05),
                 .69-.20*t,.09,nx=2,ny=6,meruncing=.48)
        for k in range(7):
            for j in range(4):
                p = V((sx*(.072+.019*j+.009*k),1.526-.014*k-.013*j,.467+.009*k+.004*j))
                d = V((sx*(.60-.08*k),-1,.22+.026*k))
                bulu(J,p,d,V((sx*.65,.45,1)),.072+.006*k,.012,kep,(0,.05),
                     .98-.06*j,.07,nx=2,ny=7,ujung=.65,meruncing=.53)


def bangun(geometri=False):
    """Bangun mesh dan rangka. Mengembalikan (rig, objek, data untuk gerak)."""
    rnd.seed(45)
    J, T = Jaring(), {}                                      # T: nama tulang -> titik kepala di pose diam
    for n, p in (("badan", (0, 0, 0)), ("leher1", (0, .62, .06)), ("leher2", (0, .90, .21)), ("kepala", (0, 1.13, .34)), ("jambul", (0, 1.24, .52))):
        T[n] = V(p)
    # badan dasar
    Y = [campur(-1.0, BADAN[-1][0], i / 80) for i in range(81)]
    tabung(J, [(0, y, kulit(y)[0]) for y in Y], [kulit(y)[1:] for y in Y], lambda t, p: bobot_badan(p.y), .25, 28)
    # sisik bulu badan, dari ekor ke kepala, makin kecil dan rapat ke kepala; menempel tepat di permukaan badan
    y, baris = -.92, 0
    while y < 1.527:
        z0, a, b = kulit(y)
        kecil = ss(y, .30, 1.10)
        muka = ss(y, 1.14, 1.51)
        L, W = campur(.34, .125, kecil) - .062*muka, campur(.058, .020, kecil) - .010*muka
        n = max(12, int(2 * math.pi * (a + b) / 2 / (W * 1.22)))
        for i in range(n):
            q = 2 * math.pi * (i + .5 * (baris % 2)) / n + rnd.uniform(-.03, .03)
            yy = y + rnd.uniform(-.075, .075) * L
            p, p1 = permukaan(yy, q), permukaan(yy - .03, q + rnd.gauss(0,.006))
            d = (p1 - p).normalized()
            nrm = (permukaan(y, q + .05) - permukaan(y, q - .05)).cross(d)
            nrm = (nrm if nrm.dot(p - V((0, y, z0))) > 0 else -nrm).normalized()
            if yy > 1.474 and p.z < .475 and p.z > .288:
                continue
            if ((yy-1.451)/.055)**2 + ((p.z-.441)/.048)**2 < 1 and abs(p.x) > .090:
                continue
            bulu(J, p + nrm * .003, d + nrm * (campur(.085, .052, kecil) + rnd.uniform(0, .034)), nrm,
                 L * rnd.uniform(.78, 1.24), W * rnd.uniform(.84,1.21), lambda t, w=bobot_badan(y): w,
                 (0, .06), campur(.31, .76, kecil) + rnd.uniform(-.13, .14), .035, nx=2, ny=7, ujung=.65, meruncing=.66)
        y += L * .235
        baris += 1
    wajah(J)
    # jambul
    for i in range(31):
        t = i / 30 * 2 - 1
        k = 1 - abs(t)
        bulu(J, V((t * .119, 1.34 - .10 * abs(t) - .05 * (i % 2), .565 - .02 * abs(t))), V((t * .42, -1, .18 + .50 * k)), V((t * .3, .6, 1)), .23 + .45 * k + .08 * (i % 3), .031,
             lambda t_, : [("kepala", 1 - ss(t_, .05, .55)), ("jambul", ss(t_, .05, .55))], (0, .5), .81 + .16 * (i % 2), .37, nx=3, ny=16, ujung=.5, meruncing=.8)
    terbang = susun_terbang()
    for s, sx in (("R", 1), ("L", -1)):
        M = (lambda p: V(p)) if sx > 0 else (lambda p: V((-p[0], p[1], p[2])))
        for n, p in (("atas", BAHU), ("bawah", SIKU), ("tangan", PERGELANGAN)):
            T[n + s] = M(p)
        # daging sayap: penampang pipih di bawah bulu penutup
        U = [i / 24 * 3 for i in range(25)]
        P = [garis_sayap(u) for u in U]
        tebal = [campur(.10, .030, u / 3) for u in U]
        v, uv, sf, bb = [], [], [], []
        for p, h, u in zip(P, tebal, U):
            for k in range(10):
                q = 2 * math.pi * k / 10
                pp = p + V((0, campur(.13, .06, u / 3) * math.cos(q) - .05, h * math.sin(q)))
                v.append(M(pp))
                uv.append((k / 10, u / 3))
                sf.append((.35, .5, u / 3 * .6, .3))
                bb.append(bobot_sayap(pp, s))
        J.tambah(v, [(a * 10 + k, a * 10 + (k + 1) % 10, a * 10 + 10 + (k + 1) % 10, a * 10 + 10 + k) for a in range(24) for k in range(10)], uv, sf, bb, 1)
        # bulu terbang: dua tulang masing-masing supaya ujungnya melentur
        for i, (n, p, d, L, W, _, _, r) in enumerate(terbang):
            T[n + s], T[n + s + "u"] = M(p), M(p + d.normalized() * L * .42)
            bulu(J, M(p + V((0, 0, .004 * (i % 3)))), M(d), V((0, 0, 1)), L, W, lambda t, a=n + s: [(a, 1 - ss(t, .22, .80)), (a + "u", ss(t, .22, .80))], (r * .55, min(1, r * .62 + .42)),
                 .55 + .25 * r, .045, asim=(-.38 if n[0] == "p" else -.16) * sx, celah=.34 if n[0] == "p" and i > 21 else 0, nx=5, ny=32, ujung=.22)
        # penutup: beberapa lapis di punggung dan perut sayap
        for sisi in (1, -1):
            for lapis, (jumlah, mundur, pj, lb, angkat) in enumerate(((40, .10, .52, .072, .030), (44, .045, .36, .060, .052), (48, .00, .25, .050, .070), (50, -.045, .17, .042, .078))):
                for i in range(jumlah):
                    u = 3 * (i + .5 * (lapis % 2) + .3) / jumlah
                    if u >= 2.98:
                        continue
                    p = garis_sayap(u)
                    j = min(range(len(terbang)), key=lambda k: (terbang[k][1] - p).length)
                    a, b = terbang[max(0, j - 1)][2].normalized(), terbang[min(len(terbang) - 1, j + 1)][2].normalized()
                    d = (a + b).normalized().lerp(V((.25, -1, 0)), .15)
                    k = campur(1, .74, u / 3)
                    pp = p + V((0, -mundur - .02, sisi * angkat * campur(1.25, .62, u / 3)))
                    bulu(J, M(pp), M(d + V((0, 0, sisi * -.045))), V((0, 0, sisi)), pj * k * rnd.uniform(.93, 1.07), lb * campur(1.1, .85, u / 3), lambda t, w=bobot_sayap(pp, s): w,
                         (.08 + u / 3 * .42, .16 + u / 3 * .46), .46 + .12 * lapis + rnd.uniform(-.05, .05), .05 * 1, nx=2, ny=7, ujung=.45)
        for q in (-62, -36, -12, 12, 36, 62):
            q = math.radians(q)
            for i in range(58):
                u = 3 * (i + .5 * (int(abs(q) * 10) % 2) + .25) / 58
                if u >= 2.97:
                    continue
                h, w = campur(.10, .030, u / 3), campur(.13, .06, u / 3)
                p = garis_sayap(u) + V((0, w * math.cos(q) - .048, h * math.sin(q)))
                nr = V((0, math.cos(q), math.sin(q) * 1.3)).normalized()
                bulu(J, M(p), M(V((.74, -.78 * abs(math.sin(q)) - .10, .51 * math.copysign(1, q) * math.cos(q)))) + M(nr) * .045, M(nr), campur(.125, .085, u / 3) * rnd.uniform(.9, 1.1), campur(.036, .025, u / 3),
                     lambda t, w_=bobot_sayap(p, s): w_, (.05 + u / 3 * .4, .12 + u / 3 * .4), .80 + rnd.uniform(-.06, .06), .05, nx=2, ny=5, ujung=.5)
        # bulu alula di pergelangan
        for i in range(4):
            bulu(J, M(PERGELANGAN + V((.02 + .05 * i, .04, .05))), M(V((1, -.10 - .10 * i, .05))), V((0, 0, 1)), .50 - .07 * i, .045, lambda t, s=s: [("tangan" + s, 1.)], (.5, .7), .9, .05, nx=2, ny=8)
        # kaki dan cakar
        K = "kaki" + s
        T[K] = V((sx * .17, -.30, -.26))
        satu = lambda t, p=None, K=K: [(K, 1.)]
        tabung(J, [T[K] + V((sx * a, b, c)) for a, b, c in ((0, 0, .10), (.02, -.02, -.06), (.025, -.05, -.22), (.025, -.06, -.34))], [(.11, .13), (.105, .12), (.060, .065), (.028, .028)], satu, .4, 12)
        for i in range(26):                                  # bulu paha
            q, t = i * 2.4, (i % 13) / 13
            r = campur(.105, .05, t)
            bulu(J, T[K] + V((r * math.cos(q) + sx * .02, r * math.sin(q) - .05 * t, .02 - .24 * t)), V((.18 * math.cos(q), .18 * math.sin(q), -1)), V((math.cos(q), math.sin(q), .1)), .17, .040, satu, (0, .1), .55, .08, nx=2, ny=5)
        dasar = T[K] + V((sx * .025, -.06, -.34))
        tabung(J, [dasar, dasar + V((0, .02, -.12)), dasar + V((0, .03, -.20))], [(.028, .028), (.023, .023), (.032, .030)], satu, .85, 10, 2)
        for a, pj in ((-.45, .20), (0, .23), (.45, .20), (math.pi, .15)):
            d = V((math.sin(a), math.cos(a), 0))
            o = dasar + V((0, .03, -.205))
            tabung(J, [o, o + d * pj * .45 + V((0, 0, .022)), o + d * pj * .80 + V((0, 0, .004)), o + d * pj * 1.02 + V((0, 0, -.035)), o + d * pj * 1.10 + V((0, 0, -.095))],
                   [(.024, .024), (.021, .021), (.018, .019), (.012, .014), (.001, .001)], satu, .9, 8, 2)
    # ekor kipas
    for i in range(14):
        t = i / 13 * 2 - 1
        n = f"ekor{i}"
        d = V((.30 * t, -1, 0))
        p = PINGGUL_EKOR + V((t * .075, .10, .02 - .012 * abs(t) + .004 * (i % 2)))
        L = 1.12 + .20 * (1 - t * t)
        T[n], T[n + "u"] = p, p + d.normalized() * L * .45
        bulu(J, p, d, V((0, 0, 1)), L, .098, lambda t_, a=n: [(a, 1 - ss(t_, .25, .85)), (a + "u", ss(t_, .25, .85))], (.10, .62), .62, .03, nx=4, ny=18, ujung=.20)
    for i in range(18):                                      # penutup pangkal ekor
        t = i / 17 * 2 - 1
        for sisi in (1, -1):
            bulu(J, PINGGUL_EKOR + V((t * .11, .16, .055 * sisi + .02)), V((.34 * t, -1, sisi * .02)), V((t * .3, 0, sisi)), .46 - .10 * abs(t), .056, lambda t_: [("badan", 1.)], (.05, .25), .68, .05, nx=2, ny=8)
    # lima bulu juntai panjang dengan hiasan mata bulu di ujungnya
    juntai = []
    for i in range(5):
        t = i - 2
        pj, ruas = 2.05 - .20 * abs(t), 9
        p = PINGGUL_EKOR + V((t * .035, .05, .035))
        d = V((.17 * t, -1, 0)).normalized()
        N = [p + d * pj * k / ruas for k in range(ruas + 1)]
        nama = [f"juntai{i}_{k}" for k in range(ruas)]
        for n, q in zip(nama, N):
            T[n] = q
        juntai.append((nama, N, pj / ruas))

        def bob(y, nama=nama, ruas=ruas):
            x = min(ruas - 1e-6, max(0, y * ruas))
            k, w = int(x), x % 1
            B = {nama[k]: 1.}
            if w > .5 and k + 1 < ruas:
                B = {nama[k]: 1.5 - w, nama[k + 1]: w - .5}
            elif w < .5 and k > 0:
                B = {nama[k]: .5 + w, nama[k - 1]: .5 - w}
            return list(B.items())
        bulu(J, p, d, V((0, 0, 1)), pj, .030, bob, (.15, 1.), .9, .0, nx=2, ny=54, ujung=.06)      # batang berumbai
        for k in range(120):                                 # rumbai kecil di kedua sisi batang
            y = .16 + .70 * k / 120
            for sx in (-1, 1):
                bulu(J, p + d * pj * y, d + V((sx * .62, 0, .05)), V((0, 0, 1)), (.10 + .13 * math.sin(math.pi * (y - .16) / .74)) * rnd.uniform(.9, 1.1), .010, lambda t_, y=y, bob=bob: bob(y), (.2 + .6 * y, .3 + .6 * y), .85, .05, nx=1, ny=5)
        for k in range(17):                                  # kipas ujung
            a = (k / 16 * 2 - 1) * 1.15
            bulu(J, p + d * pj * .86, V((math.sin(a) + d.x, -math.cos(a), 0)), V((0, 0, 1)), .52 - .10 * abs(a), .036, lambda t_, bob=bob: bob(.955), (.85, 1.), 1., .04, nx=2, ny=9, mat=4)
    pusat, turun = T["kepala"].copy(), V((0, -.18, -.083))      # kepala elang: lebih besar, leher lebih pendek
    for i, w in enumerate(J.bobot):
        k = sum(b for n, b in w if n in ("kepala", "jambul"))
        l2 = sum(b for n, b in w if n == "leher2")
        if k or l2:
            J.v[i] = tuple(pusat + (V(J.v[i]) - pusat) * (1 + .34 * k + .10 * l2) + turun * (k + .55 * l2))
    T["jambul"] = pusat + (T["jambul"] - pusat) * 1.34 + turun
    T["kepala"], T["leher2"] = pusat + turun, T["leher2"] + turun * .4
    if geometri:
        return J, dict(tulang=T, terbang=terbang, juntai=juntai)
    me = bpy.data.meshes.new("garuda")
    me.from_pydata(J.v, [], J.f)
    me.polygons.foreach_set("use_smooth", [True] * len(J.f))
    me.polygons.foreach_set("material_index", J.mat)
    lay = me.uv_layers.new(name="uv")
    idx = np.empty(len(me.loops), "i4")
    me.loops.foreach_get("vertex_index", idx)
    lay.data.foreach_set("uv", np.array(J.uv, "f4")[idx].ravel())
    me.attributes.new("sifat", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.array(J.sifat, "f4").ravel())
    o = bpy.data.objects.new("garuda", me)
    bpy.context.collection.objects.link(o)
    rig_d = bpy.data.armatures.new("rangka garuda")
    rig = bpy.data.objects.new("rangka garuda", rig_d)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n, p in T.items():
        b = rig_d.edit_bones.new(n)
        b.head, b.tail = p, p + V((0, .1, 0))
    bpy.ops.object.mode_set(mode="OBJECT")
    G = {n: o.vertex_groups.new(name=n) for n in T}
    for i, w in enumerate(J.bobot):
        for n, k in w:
            if k > .002:
                G[n].add([i], k, "REPLACE")
    o.parent = rig
    m = o.modifiers.new("rangka", "ARMATURE")
    m.object = rig
    print("GARUDA titik", len(J.v), "bidang", len(J.f), "tulang", len(T), flush=True)
    return rig, o, dict(tulang=T, terbang=terbang, juntai=juntai)


# ------------------------------------------------------------------ bahan

def bahan(o):
    """Bulu perunggu-emas yang bereaksi pada cahaya: serat halus, tepi terbelah, rona berbeda tiap helai, dan bara di batang serta ujungnya."""
    from jakarta import Simpul
    out = []

    def buat(nama, bulu_=True, dasar=((.004, .008, .017), (.088, .040, .017), (.78, .435, .106)), nyala=1., dingin=0., kasar=.40):
        s = Simpul(nama)
        s.m.use_backface_culling = False
        uv = s.buat("SeparateXYZ", s.buat("UVMap", uv_map="uv").outputs[0])
        at = s.buat("Attribute", attribute_name="sifat")
        c = s.buat("SeparateColor", at.outputs["Color"])
        nada, acak, rentang, panjang = c.outputs[0], c.outputs[1], c.outputs[2], at.outputs["Alpha"]
        u, vv = uv.outputs[0], uv.outputs[1]
        w = s.h("ABSOLUTE", s.h("MULTIPLY_ADD", u, 2., -1.))
        waktu, kuat = s.buat("Value"), s.buat("Value")
        waktu.name, kuat.name = "waktu", "kuat"
        kuat.outputs[0].default_value = 1.
        lw = s.buat("LayerWeight")
        lw.inputs["Blend"].default_value = .30
        siluet = s.h("POWER", lw.outputs["Facing"], 3.)
        gb = s.h("FRACT", s.h("SUBTRACT", rentang, s.h("MULTIPLY", waktu.outputs[0], .42)))      # denyut cahaya dari badan ke ujung sayap
        denyut = s.h("POWER", s.h("SUBTRACT", 1., s.h("MULTIPLY", s.h("ABSOLUTE", s.h("SUBTRACT", gb, .5)), 2.)), 5.)
        if bulu_:
            miring = s.h("SUBTRACT", vv, s.h("MULTIPLY", w, s.h("DIVIDE", .045, s.h("ADD", panjang, .11))))      # sepanjang serat, bukan melintang
            serat = s.h("SINE", s.h("MULTIPLY", miring, s.h("MULTIPLY_ADD", panjang, 1070., 238.)))
            sisi = s.h("GREATER_THAN", u, .5)
            n = s.buat("TexNoise")
            kx = s.buat("CombineXYZ", s.h("MULTIPLY", miring, s.h("MULTIPLY_ADD", panjang, 26., 7.)), s.h("MULTIPLY", acak, 173.), s.h("MULTIPLY", sisi, 9.))
            s.l.new(kx.outputs[0], n.inputs["Vector"])
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1., 3
            belah = s.halus(n.outputs[0], .60, .73, 0., .35)
            tepi_ = s.h("SUBTRACT", .985, s.h("MULTIPLY", belah, s.halus(vv, .12, .45)))
            s.isi(s.p.inputs["Alpha"], s.h("LESS_THAN", w, tepi_))
            batang = s.h("SUBTRACT", 1., s.halus(w, .012, .060))
            lereng = s.h("MULTIPLY", s.halus(vv, .25, .95), s.halus(w, .10, .85))
            pangkal = s.halus(vv, .0, .42)
            jauh = s.halus(s.jarak(), 3., 16., 1., .15)
            rona = s.h("ADD", s.h("MULTIPLY", nada, .49), s.h("ADD", s.h("MULTIPLY", acak, .21), s.h("MULTIPLY", lereng, .32)))
            rona = s.h("ADD", s.h("MULTIPLY", rona, s.h("MULTIPLY_ADD", pangkal, .80, .20)), s.h("MULTIPLY", serat, s.h("MULTIPLY", jauh, .115)))
            b = s.buat("Bump")
            b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .24, .00046
            s.isi(b.inputs["Height"], s.h("ADD", s.h("MULTIPLY", serat, s.h("MULTIPLY", jauh, .30)), s.h("MULTIPLY", batang, 1.4)))
            s.isi(s.p.inputs["Normal"], b.outputs[0])
            ujung = s.h("POWER", s.halus(vv, .55, 1.), 2.)
            isi = s.h("ADD", s.h("MULTIPLY", batang, s.h("MULTIPLY_ADD", vv, .75, .30)), s.h("ADD", s.h("MULTIPLY", ujung, .17), s.h("MULTIPLY", lereng, .10)))
            isi = s.h("MULTIPLY", isi, s.h("MULTIPLY_ADD", acak, .8, .5))
            isi = s.h("ADD", s.h("MULTIPLY", isi, s.h("MULTIPLY_ADD", denyut, 1.85, .35)), s.h("MULTIPLY", siluet, .058))
        else:
            rona = s.h("MULTIPLY_ADD", nada, .75, .12)
            isi = s.h("ADD", s.h("MULTIPLY", nada, .05), s.h("MULTIPLY", siluet, .22))
        r = s.buat("ValToRGB")
        e = r.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = .05, (*dasar[0], 1), .95, (*dasar[2], 1)
        e.new(.48).color = (*dasar[1], 1)
        s.isi(r.inputs[0], rona)
        warna = r.outputs[0]
        bara = s.campur(vv if bulu_ else .5, (1., .20, .010), (1., .56, .10))
        if dingin:
            bara = s.campur(s.h("MULTIPLY", s.halus(vv, .35, 1.), dingin) if bulu_ else dingin, bara, (.10, .80, 1.))
        # Detail mengikuti UV dan atribut mesh sehingga tidak bergeser saat rig berputar.
        if nama == "mata garuda":
            # Serat iris radial, pupil, cincin limbal dan pantulan dari lampu asli.
            h = s.h
            sudut = h("ARCTAN2", h("SUBTRACT",vv,.5), h("SUBTRACT",u,.5))
            arah = s.buat("CombineXYZ", h("COSINE",sudut), h("SINE",sudut), h("MULTIPLY",nada,.12))
            noise = s.buat("TexNoise", arah.outputs[0])
            noise.inputs["Scale"].default_value = 21
            noise.inputs["Detail"].default_value = 3
            iris = s.campur(s.halus(noise.outputs[0],.30,.72),(.15,.037,.003), (1.,.59,.075))
            iris = s.campur(s.halus(nada,.56,.88),iris,(.018,.24,.27))
            iris = s.campur(s.halus(nada,.70,.92),iris,(.002,.009,.011))
            warna = s.campur(s.halus(nada,.377,.418),(.0005,.001,.002),iris)
            bara, isi = warna, .54
            s.p.inputs["Coat Weight"].default_value = .46
            s.p.inputs["Coat Roughness"].default_value = .055
            s.p.inputs["IOR"].default_value = 1.38
        elif not bulu_:
            bintik = s.buat("TexNoise", s.buat("TexCoord").outputs["Generated"])
            bintik.inputs["Scale"].default_value = 760
            bintik.inputs["Detail"].default_value = 3
            tinggi = bintik.outputs[0]
            if nama == "paruh garuda":
                dasar = s.campur(s.halus(vv,.12,.53),(.44,.158,.017),(.91,.55,.155))
                transisi = s.h("ADD",vv,s.h("MULTIPLY_ADD",tinggi,.082,-.041))
                warna = s.campur(s.halus(transisi,.47,.88),dasar,(.013,.011,.015))
                warna = s.campur(s.halus(nada,.79,.94),s.campur(.36,warna,(.025,.009,.003)),warna)
                s.p.inputs["Coat Weight"].default_value = .16
                s.p.inputs["Coat Roughness"].default_value = .24
            b = s.buat("Bump")
            b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .26, .00068
            s.isi(b.inputs["Height"],tinggi)
            s.isi(s.p.inputs["Normal"],b.outputs[0])
        s.isi(s.p.inputs["Base Color"], warna)
        s.isi(s.p.inputs["Emission Color"], bara)
        s.isi(s.p.inputs["Emission Strength"], s.h("MULTIPLY", s.h("MULTIPLY", isi, kuat.outputs[0]), nyala))
        s.p.inputs["Metallic"].default_value, s.p.inputs["Roughness"].default_value = .11 if bulu_ else 0., kasar
        s.p.inputs["Sheen Weight"].default_value = .16 if bulu_ else 0.
        o.data.materials.append(s.m)
        out.append((waktu, kuat))
    buat("bulu garuda", nyala=.155, kasar=.43)
    buat("kulit garuda", False, ((.010, .004, .002), (.040, .016, .005), (.09, .04, .012)), .008, kasar=.57)
    buat("paruh garuda", False, ((.10, .045, .010), (.36, .19, .045), (.78, .52, .16)), 0., kasar=.34)
    buat("mata garuda", False, ((.02, .05, .06), (.02, .08, .10), (.05, .20, .25)), 1., 0., .115)
    buat("mata bulu", True, nyala=.52, dingin=.75)
    return out


# ------------------------------------------------------------------ jalur terbang

JALUR = [(0., .0, 2.10), (.35, -1.10, 2.95), (1.90, -1.70, 3.75), (3.40, -.20, 4.05), (2.40, 2.00, 4.05), (-1.60, 3.05, 3.80), (-5.30, 2.25, 4.05), (-7.40, -.40, 4.15), (-6.30, -3.80, 4.05), (-2.90, -5.70, 3.95),
         (1.70, -5.80, 3.95), (5.70, -4.10, 4.00), (7.30, -1.10, 4.05), (6.00, 1.20, 4.10), (3.40, 1.95, 4.20), (1.35, 1.20, 4.70), (.35, .35, 5.80), (.0, .05, 7.25), (.0, .0, 8.40)]
DIAM = V(JALUR[-1])
SKALA = 1.06


def atur(**kw):
    """Sesuaikan jalur, ukuran, dan irama untuk adegan lain sebelum pasang()."""
    globals().update(kw)
    globals()["DIAM"] = V(JALUR[-1])


def kurva(P):
    """Spline kubik alami melalui P menurut panjang tali; hasilnya titik rapat dan panjang busurnya."""
    P = np.array(P, "f8")
    h = np.linalg.norm(np.diff(P, axis=0), axis=1) ** .75
    t = np.r_[0, np.cumsum(h)]
    n = len(P)
    A, B = np.eye(n), np.zeros((n, 3))
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        B[i] = 6 * ((P[i + 1] - P[i]) / h[i] - (P[i] - P[i - 1]) / h[i - 1])
    M = np.linalg.solve(A, B)
    x = np.linspace(0, t[-1], 6000)
    k = np.clip(np.searchsorted(t, x, "right") - 1, 0, n - 2)
    a, b, H = (t[k + 1] - x)[:, None], (x - t[k])[:, None], h[k][:, None]
    Q = (M[k] * a ** 3 + M[k + 1] * b ** 3) / (6 * H) + (P[k] / H - M[k] * H / 6) * a + (P[k + 1] / H - M[k + 1] * H / 6) * b
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    return Q, s


def lembut(X, sigma):
    """Haluskan deret waktu (baris = waktu) dengan jendela Gauss; ujungnya diteruskan lurus."""
    r = int(3 * sigma) + 1
    w = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    w /= w.sum()
    X = np.asarray(X, "f8")
    a = 2 * X[:1] - X[1:r + 1][::-1]
    b = 2 * X[-1:] - X[-r - 1:-1][::-1]
    Y = np.concatenate([a, X, b])
    return np.stack([np.convolve(Y[:, i], w, "valid") for i in range(X.shape[1])], 1)


HZ = 120                                                     # langkah hitung per detik
AWAL = -1.                                                   # mulai dihitung sebelum adegan, supaya juntai sudah hidup


def lintasan():
    """Letak dan putaran burung tiap 1/120 detik dari AWAL sampai akhir."""
    n = int((DURASI + .5 - AWAL) * HZ) + 1
    t = AWAL + np.arange(n) / HZ
    Q, s = kurva(JALUR)
    laju = np.array([.42 + .58 * ss(x, 0, 1.5) if LAHIR else 1. for x in t]) * np.array([1 - ss(x, TIBA - 2.7, TIBA + .25) for x in t])
    if LAHIR:
        laju[t < 0] = 0
    d = np.cumsum(laju) / HZ
    d *= s[-1] / d[-1]
    P = np.stack([np.interp(d, s, Q[:, i]) for i in range(3)], 1)
    P = lembut(P, 9)
    vel = np.gradient(P, 1 / HZ, axis=0)
    acc = lembut(np.gradient(vel, 1 / HZ, axis=0), 14)
    diam = np.array([ss(x, TIBA - 1.9, TIBA + .15) for x in t])
    R = []
    lama = None
    for i in range(n):
        v = V(vel[i])
        f = v.normalized() if v.length > .25 else (lama or V((.6, -.8, .1)).normalized())
        lama = f
        naik = V((0, 0, GRAV)) + V(acc[i]) * .95
        x = f.cross(naik).normalized()
        z = x.cross(f)
        q = Matrix((x, f, z)).transposed().to_quaternion()
        a = math.radians(57)                                 # berhenti: badan tegak, dada menghadap penonton
        fh = V((0, -math.cos(a), math.sin(a)))
        xh = V((-1, 0, 0))
        qh = Matrix((xh, fh, xh.cross(fh))).transposed().to_quaternion()
        if q.dot(qh) < 0:
            qh.negate()
        q = q.slerp(qh, float(diam[i]))
        if R and V(R[-1][1:]).dot(V(q[1:])) + R[-1][0] * q[0] < 0:
            q.negate()
        R.append(tuple(q))
    R = lembut(np.array(R), 13)
    R /= np.linalg.norm(R, axis=1)[:, None]
    ayun = diam * np.array([ss(x, TIBA - .4, TIBA + 1.) for x in t])
    P[:, 2] += ayun * .10 * SKALA * np.sin(2 * math.pi * (t - TIBA) / 1.5 - .9)
    P[:, 0] += ayun * .05 * np.sin(2 * math.pi * (t - TIBA) / 4.5)
    besar = np.array([.05 + .95 * ss(x, 0., 1.9) if LAHIR else 1. for x in t]) * SKALA
    if LAHIR:
        # Saat memutari piala beri ruang pada ujung primer. Geser halus di depan rangka lampu saat menanjak.
        sisi = np.array([ss(x, .65, 1.47)*(1-ss(x, 1.86, 2.66)) for x in t])
        maju = np.array([ss(x, 6.80, 7.8)*(1-ss(x, 8.27, 9.2)) for x in t])
        P[:,0] += .97*sisi
        P[:,1] -= .97*maju
        P[:,2] -= .33*np.exp(-((t-1.56)/.32)**2) + .38*np.exp(-((t-7.28)/.29)**2)
        vel = np.gradient(P, 1/HZ, axis=0)
    return t, P, R, vel, diam, besar


def rot(sumbu, derajat):
    return Matrix.Rotation(math.radians(derajat), 4, sumbu)


def di(p, R):
    """Putar R terhadap titik p."""
    return Matrix.Translation(p) @ R @ Matrix.Translation(-V(p))


def kepakan(t, diam):
    """Fase, ayunan, dan bukaan sayap tiap waktu. Fase dihitung dari laju kepak yang berubah halus, jadi tidak pernah meloncat."""
    f = np.array([campur(IRAMA * (1.02 + (.30 * (1 - ss(x, .3, 2.)) if LAHIR else 0) + .07 * math.sin(x * 1.3)), 1 / 1.5, ss(x, TIBA - .7, TIBA + .8)) for x in t])
    fase = 2 * math.pi * np.cumsum(f) / HZ
    fase -= np.interp(TIBA, t, fase)
    luncur = np.array([sum(ss(x, a - .4, a + .5) * (1 - ss(x, b - .5, b + .5)) for a, b in LUNCUR) for x in t])      # melayang di dua lengkung
    amp = np.array([35 + 3 * math.sin(x * .9) + 11 * ss(x, TIBA - 1.7, TIBA - .8) * (1 - ss(x, TIBA - .3, TIBA + .9)) for x in t]) * (1 - .88 * luncur)
    amp = amp * (1 - diam) + diam * np.minimum(amp, 46) * np.array([campur(1, .63, ss(x, TIBA - .2, TIBA + 1.)) for x in t])
    if LAHIR:
        amp *= np.array([1-.53*ss(x,1.19,1.54)*(1-ss(x,1.84,2.21)) for x in t])
    return fase, amp


def pose(d, i, G, sim):
    """Perpindahan tiap tulang (ruang burung) pada langkah i."""
    t, P, R, vel, diam, besar, fase, amp = G
    H, A, F = diam[i], amp[i], fase[i]
    D = {}
    lekuk = lambda x: x + .42 * math.sin(x + 1.1)             # turun lebih lama dan bertenaga, naik lebih ringan
    ayun = lambda tunda: math.sin(lekuk(F - tunda))
    laju = lambda tunda: math.cos(lekuk(F - tunda)) * (1 + .42 * math.cos(F - tunda + 1.1))      # positif = sayap naik
    naik = lambda tunda: max(0, laju(tunda)) ** 1.5
    # sayap kanan
    lipat = (1 - H) * .85 + .24                              # sayap menekuk saat naik
    buka = campur(0, 1, H)
    m = A / 46
    sudut = [campur(7, 15, H) + A * ayun(0), campur(2, 5, H) + A * .36 * ayun(.54), campur(-4, -5, H) + A * .47 * ayun(1.22)]
    sapu = [campur(-3, 5, H) - 13 * m * naik(.2) * lipat * 1.6 + H * 7 * ayun(-.6), 24 * m * naik(.35) * lipat * 1.5 + campur(1, 6, H), -34 * m * naik(.55) * lipat * 1.5 + campur(0, 4, H) + H * 3 * ayun(.8)]
    puntir = [campur(4, 10, H) - 9 * m * laju(.3), -5 * m * laju(.7), -9 * m * laju(1.0)]
    y1 = sudut[0]
    y2, y3 = y1 + sudut[1], y1 + sudut[1] + sudut[2]
    z1 = sapu[0]
    z2, z3 = z1 + sapu[1], z1 + sapu[1] + sapu[2]
    x1 = puntir[0]
    x2, x3 = x1 + puntir[1], x1 + puntir[1] + puntir[2]
    seg = lambda y, x, z: rot("Y", -y) @ rot("X", x) @ rot("Z", z)
    R1, R2, R3 = seg(y1, x1, z1), seg(y2, x2, z2), seg(y3, x3, z3)
    E = BAHU + R1 @ (SIKU - BAHU)
    W = E + R2 @ (PERGELANGAN - SIKU)
    pindah = lambda R_, a, b: Matrix.Translation(b) @ R_ @ Matrix.Translation(-V(a))
    S = {"atas": pindah(R1, BAHU, BAHU), "bawah": pindah(R2, SIKU, E), "tangan": pindah(R3, PERGELANGAN, W)}
    ruas = (None, S["atas"], S["bawah"], S["tangan"])
    q1, q2, q3 = (r.to_quaternion() for r in (R1, R2, R3))
    for n, p, arah, L, _, c, r, u in d["terbang"]:
        q = (q1.slerp(q2, .35 * u / .28) if r == 1 else q2.slerp(q3, c)) if r < 3 else q2.slerp(q3, c)
        a = ruas[r] @ p
        kipas = rot("Z", (campur(-2, 5, H) + 5 * m * max(0, -laju(.6)) - 7 * m * naik(.5)) * (u - .55) * 2)
        Dn = Matrix.Translation(a) @ q.to_matrix().to_4x4() @ kipas @ Matrix.Translation(-p)
        x = arah.normalized().cross(V((0, 0, 1)))
        lentur = (-laju(1.35 + .5 * u) * A * .40 - campur(5, 1, H)) * (.25 + .75 * u) - 1.2 * math.sin(t[i] * 9 + u * 21) * (1 - H) * u
        S[n] = Dn
        S[n + "§"] = Dn @ di(p + arah.normalized() * L * .42, Matrix.Rotation(math.radians(-lentur), 4, x))
    for n, M in S.items():
        akhir = "u" if n.endswith("§") else ""
        n = n.rstrip("§")
        # Koreksi kiri/kanan mengikuti tikungan dan hembusan angin.
        trim = 1.9 * math.sin(t[i]*3.1+.36*F) + .11 * sim["belok"][i]
        D[n + "R" + akhir] = di(BAHU,rot("Y",trim)) @ M
        D[n + "L" + akhir] = di(CERMIN @ BAHU,rot("Y",trim)) @ CERMIN @ M @ CERMIN
    # badan sedikit naik turun melawan kepakan; kepala tetap tenang
    angguk = 3.4 * m * laju(.5)
    D["badan"] = Matrix.Translation(V((0, 0, -.075 * m * ayun(.35)))) @ rot("X", angguk)
    T = d["tulang"]
    belok = sim["belok"][i]
    tunduk = campur(-7, -52, H) - angguk * 1.6 + H * 2.5 * math.sin(t[i] * 1.3)
    toleh = belok * campur(1, 0, H) + ss(t[i], TIBA - .5, TIBA + .9) * (-37 + 20 * math.sin((t[i] - TIBA) * 1.36))
    C = D["badan"]
    for n, a in (("leher1", .34), ("leher2", .36), ("kepala", .30)):
        C = C @ di(T[n], rot("X", tunduk * a) @ rot("Z", toleh * a))
        D[n] = C
    D["jambul"] = C @ di(T["jambul"], rot("X", campur(14, -7, H) + 6 * math.sin(t[i] * 3.1) + 5 * m * laju(1.2)) @ rot("Y", 3 * math.sin(t[i] * 2.3)))
    # ekor
    lebar, angkat = campur(.55, 2.05, ss(H)) + .10 * m * laju(.8), campur(-3, 13, H) + 6 * m * laju(1.1)
    dasar = D["badan"] @ di(PINGGUL_EKOR, rot("X", -angkat) @ rot("Z", -belok * .35 * (1 - H)))
    for k in range(14):
        u = k / 13 * 2 - 1
        n = f"ekor{k}"
        p, d0 = T[n], V((.30 * u, -1, 0)).normalized()
        a = math.degrees(math.atan2(d0.x, -d0.y))
        D[n] = dasar @ di(p, rot("Z", a * (lebar - 1)) @ rot("Y", -9 * u * H))
        x = d0.cross(V((0, 0, 1)))
        D[n + "u"] = D[n] @ di(T[n + "u"], Matrix.Rotation(math.radians(5 * m * laju(1.7) + 3 * H + 1.5 * math.sin(t[i] * 2.7 + k)), 4, x))
    # kaki: terlipat saat terbang, turun saat berhenti
    for s, sx in (("R", 1), ("L", -1)):
        D["kaki" + s] = D["badan"] @ di(T["kaki" + s], rot("X", campur(-104, -34, H) + H * 3 * math.sin(t[i] * 1.9 + sx)) @ rot("Y", sx * campur(0, -7, H)))
    # juntai: tiap ruas menyusul putaran badan dengan jeda yang membesar ke ujung, ditambah gelombang angin
    qb, kini = dasar.to_quaternion(), Quaternion(R[i])
    for j, (nama, N, _) in enumerate(d["juntai"]):
        sendi, gz, gx = dasar @ V(N[0]), 0., 0.
        for k, n in enumerate(nama):
            u = (k + 1) / len(nama)
            x = max(0., i - .31 * u * HZ)
            x0 = int(x)
            dulu = Quaternion(R[x0]).slerp(Quaternion(R[min(len(t) - 1, x0 + 1)]), x - x0)
            susul = Quaternion().slerp(kini.inverted() @ dulu, .55)
            kuat = campur(1., .62, H) * (.35 + u)
            gz += 1.8 * kuat * math.sin(4.2 * t[i] - k * .66 + j * 1.3)
            gx += 1.8 * kuat * math.sin(4.9 * t[i] - k * .60 + j * .8) + 2.2 * m * laju(1.6 + 1.1 * u) * (1 - H)
            Rk = susul @ qb @ rot("Z", gz).to_quaternion() @ rot("X", gx).to_quaternion()
            D[n] = Matrix.Translation(sendi) @ Rk.to_matrix().to_4x4() @ Matrix.Translation(-V(N[k]))
            sendi = D[n] @ V(N[k + 1])
    return D


def simulasi(d, G):
    """Bulu juntai digantung sebagai rantai: tertarik badan, tertahan udara, turun pelan saat burung berhenti."""
    t, P, R, vel, diam, besar, fase, amp = G
    n = len(t)
    B = d["juntai"]
    K = len(B[0][1])
    X = np.zeros((n, len(B), K, 3))
    dt = 1 / HZ
    M = [np.array(Matrix.LocRotScale(V(P[i]), Quaternion(R[i]), V((besar[i],) * 3))) for i in range(n)]
    N = np.array([[tuple(p) for p in b[1]] for b in B])
    ke = lambda i: N @ M[i][:3, :3].T + M[i][:3, 3]
    x = ke(0)
    lama = x.copy()
    for i in range(n):
        akar = ke(i)
        ruas = np.array([b[2] for b in B])[:, None] * besar[i]
        for _ in range(2):
            v = (x - lama) / dt * 2
            k = np.arange(K)[None, :, None] / (K - 1)
            H = diam[i]
            angin = np.stack([.9 * np.sin(t[i] * 1.7 + np.arange(len(B))[:, None] * 1.3 - k[..., 0] * 3.2), .55 * np.sin(t[i] * 1.25 + np.arange(len(B))[:, None] * .9 - k[..., 0] * 2.6), .25 * np.sin(t[i] * 2.1 + np.arange(len(B))[:, None] * .4 - k[..., 0] * 4)], 2)
            sebar = np.zeros((len(B), K, 3))
            sebar[..., 0] = (np.arange(len(B))[:, None] - 2) * campur(.4, -1.6, H)
            a = -v * 3.6 + np.array([0, 0, campur(-3.2, -7.5, H)]) + sebar + angin * campur(.6, 1.3, H) + (akar - x) * campur(9., 2.6, H) * (1 - k) ** 1.5
            baru = x + (x - lama) * .985 + a * (dt / 2) ** 2 * 1.
            lama, x = x, baru
            x[:, 0] = akar[:, 0]
            for _ in range(14):
                e = x[:, 1:] - x[:, :-1]
                q = np.linalg.norm(e, axis=2) + 1e-9
                g = ((q - ruas) / q * .5)[..., None] * e
                x[:, :-1] += g
                x[:, 1:] -= g
                x[:, 0] = akar[:, 0]
        # dua titik pertama mengikuti ekor, supaya pangkalnya tidak patah
        x[:, 1] = akar[:, 1] * .75 + x[:, 1] * .25
        X[i] = x
    S = lembut(X.reshape(n, -1), 5).reshape(X.shape)
    # arah belok untuk tolehan kepala
    h = np.unwrap(np.arctan2(vel[:, 1], vel[:, 0]))
    b = np.clip(np.degrees(np.gradient(h, dt)) * .16, -22, 22) * (np.linalg.norm(vel, axis=1) > 1)
    return dict(titik=S, belok=lembut(b[:, None], 30)[:, 0])


def kunci(blok, jalur, waktu, nilai):
    """Tulis keyframe rapat dengan cepat. nilai = (waktu, komponen)."""
    if not blok.animation_data:
        blok.animation_data_create()
    if not blok.animation_data.action:
        blok.animation_data.action = bpy.data.actions.new("gerak " + getattr(blok, "name", "garuda"))
    act = blok.animation_data.action
    nilai = np.asarray(nilai, "f8")
    nilai = nilai[:, None] if nilai.ndim == 1 else nilai
    for i in range(nilai.shape[1]):
        if hasattr(act, "fcurve_ensure_for_datablock"):
            c = act.fcurve_ensure_for_datablock(blok, jalur, index=i)
        else:  # Blender 4.3
            c = act.fcurves.new(jalur, index=i)
        c.keyframe_points.add(len(waktu))
        c.keyframe_points.foreach_set("co", np.stack([waktu, nilai[:, i]], 1).ravel())
        for k in c.keyframe_points:
            k.interpolation = "LINEAR"
        c.update()


def gerakkan(rig, d, geser=1, langkah=.4):
    """Tulis seluruh gerak ke rangka. geser = frame Blender untuk detik 0. Mengembalikan data untuk cahaya dan jejak."""
    t, P, R, vel, diam, besar = lintasan()
    fase, amp = kepakan(t, diam)
    G = (t, P, R, vel, diam, besar, fase, amp)
    sim = simulasi(d, G)
    F = np.arange(-1, DURASI * FPS + 2, langkah)
    I = [min(len(t) - 1, max(0, round((f / FPS - AWAL) * HZ))) for f in F]
    nama = list(d["tulang"])
    rest = {n: rig.data.bones[n].matrix_local.copy() for n in nama}
    inv = {n: m.inverted() for n, m in rest.items()}
    loc, qua = {n: [] for n in nama}, {n: [] for n in nama}
    ujung = []
    for i in I:
        D = pose(d, i, G, sim)
        W = Matrix.LocRotScale(V(P[i]), Quaternion(R[i]), V((besar[i],) * 3))
        for n in nama:
            b = inv[n] @ D[n] @ rest[n]
            q = b.to_quaternion()
            if qua[n] and sum(a * c for a, c in zip(qua[n][-1], q)) < 0:
                q.negate()
            loc[n].append(tuple(b.translation))
            qua[n].append(tuple(q))
        tb = {n: (p, a, L) for n, p, a, L, *_ in d["terbang"]}
        baris = []
        for s, sx in (("R", 1), ("L", -1)):
            for n in ("p9", "p5", "p1"):
                p, a, L = tb[n]
                q = p + a.normalized() * L * .97
                baris.append(tuple(W @ (D[n + s + "u"] @ V((sx * q.x, q.y, q.z)))))
        baris.append(tuple(W @ (D["badan"] @ V((0, 0, 0)))))
        ujung.append(baris)
    waktu = F + geser
    for n in nama:
        pb = rig.pose.bones[n]
        pb.rotation_mode = "QUATERNION"
        kunci(rig, f'pose.bones["{n}"].location', waktu, loc[n])
        kunci(rig, f'pose.bones["{n}"].rotation_quaternion', waktu, qua[n])
    rig.rotation_mode = "QUATERNION"
    kunci(rig, "location", waktu, P[I])
    kunci(rig, "rotation_quaternion", waktu, R[I])
    kunci(rig, "scale", waktu, np.repeat(besar[I][:, None], 3, 1))
    return dict(F=F, ujung=np.array(ujung), P=P[I], besar=besar[I], diam=diam[I], amp=amp[I], fase=fase[I], geser=geser)


# ------------------------------------------------------------------ cahaya, jejak, percikan

def cahaya_kosong(nama, warna, kuat):
    """Bahan cahaya tambah: tembus pandang, tidak menutup apa pun."""
    m = bpy.data.materials.new(nama)
    m.use_nodes, m.surface_render_method = True, "BLENDED"
    m.use_backface_culling = False
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    e, t, a, o = (n.new("ShaderNode" + k) for k in ("Emission", "BsdfTransparent", "AddShader", "OutputMaterial"))
    e.inputs[0].default_value, e.inputs[1].default_value = (*warna, 1), kuat
    l.new(e.outputs[0], a.inputs[0])
    l.new(t.outputs[0], a.inputs[1])
    l.new(a.outputs[0], o.inputs[0])
    return m, n, l, e


def efek(rig, d, g, simpul):
    """Jejak cahaya ujung sayap, percikan, lingkar cahaya, dan lampu yang mengikuti burung."""
    F, geser = g["F"], g["geser"]
    detik = F / FPS
    for w, k in simpul:                                      # kilau berjalan dan kuat cahaya
        nt = w.id_data
        kunci(nt, f'nodes["{w.name}"].outputs[0].default_value', F + geser, detik + 3)
        nyala = np.array([(campur(4.2, 1.35, ss(x, .1, 1.7)) if LAHIR else 1.35) * (1 + .75 * math.exp(-((x - TIBA) / .30) ** 2)) * (1 + .07 * math.sin(x * 4.19)) for x in detik])
        kunci(nt, f'nodes["{k.name}"].outputs[0].default_value', F + geser, nyala)
    # pita jejak: bentuknya tetap, bagian yang terlihat berjalan mengikuti waktu
    for j, (lebar, umur, kuat, warna) in enumerate(((.34, 1.5, .26, (1, .28, .03)), (.26, 1.2, .14, (1, .18, .015)), (.20, .9, .09, (1, .12, .008))) * 2 + ((.60, 1.35, .20, (1, .22, .02)),)):
        T = g["ujung"][:, j]
        n = len(T)
        T = lembut(T, 9)
        cepat = np.linalg.norm(np.gradient(g["P"], 1 / 60, axis=0), axis=1)
        tebal = np.clip(cepat / 4 - .25, 0, 1) * np.clip(1.3 - g["amp"] / 24, 0 if j < 6 else .7, 1)
        tebal = lembut(tebal[:, None], 10)[:, 0]
        arah = np.gradient(T, axis=0)
        arah /= np.linalg.norm(arah, axis=1)[:, None] + 1e-6
        sisi = np.cross(arah, np.array([0, 0, 1.]))
        sisi /= np.linalg.norm(sisi, axis=1)[:, None] + 1e-6
        tegak = np.cross(sisi, arah)
        me = bpy.data.meshes.new("jejak")
        v = []
        for q in (sisi, tegak):                              # dua pita bersilang: terlihat dari segala arah
            v += [tuple(p + s * lebar * (.25 + .75 * k) * w) for p, w, k in zip(T, q, tebal) for s in (-1, 1)]
        me.from_pydata(v, [], [(o + 2 * i, o + 2 * i + 1, o + 2 * i + 3, o + 2 * i + 2) for o in (0, 2 * n) for i in range(n - 1)])
        uv = me.uv_layers.new(name="uv")
        idx = np.array([l.vertex_index for l in me.loops])
        uv.data.foreach_set("uv", np.stack([idx % 2, (idx % (2 * n)) // 2 / (n - 1)], 1).astype("f4").ravel())
        me.attributes.new("tebal", "FLOAT", "POINT").data.foreach_set("value", np.tile(np.repeat(tebal, 2), 2).astype("f4"))
        m, N, l, e = cahaya_kosong("jejak", warna, 0)
        tb = N.new("ShaderNodeAttribute")
        tb.attribute_name = "tebal"
        u, s = N.new("ShaderNodeUVMap"), N.new("ShaderNodeSeparateXYZ")
        u.uv_map = "uv"
        l.new(u.outputs[0], s.inputs[0])
        kini = N.new("ShaderNodeValue")
        kini.name = "kini"

        def h(op, a, b, c=None, jepit=False):
            x = N.new("ShaderNodeMath")
            x.operation, x.use_clamp = op, jepit
            for i, q in enumerate((a, b, c)):
                if q is not None:
                    if isinstance(q, (int, float)):
                        x.inputs[i].default_value = q
                    else:
                        l.new(q, x.inputs[i])
            return x.outputs[0]
        usia = h("DIVIDE", h("SUBTRACT", kini.outputs[0], h("MULTIPLY_ADD", s.outputs[1], float(F[-1] - F[0]) / FPS, float(F[0]) / FPS)), umur)      # 0 baru .. 1 habis
        ada = h("MULTIPLY", h("GREATER_THAN", usia, 0.), h("POWER", h("SUBTRACT", 1., usia, None, True), 2.2))
        lintang = h("POWER", h("SUBTRACT", 1., h("ABSOLUTE", h("MULTIPLY_ADD", s.outputs[0], 2., -1.), None), None, True), 1.8)
        laju = N.new("ShaderNodeValue")
        laju.name = "laju"
        l.new(h("MULTIPLY", h("MULTIPLY", h("MULTIPLY", ada, lintang), laju.outputs[0]), tb.outputs["Fac"]), e.inputs[1])
        kunci(m.node_tree, 'nodes["kini"].outputs[0].default_value', F + geser, detik)
        kunci(m.node_tree, 'nodes["laju"].outputs[0].default_value', F + geser, np.array([kuat for x in detik]))
        me.materials.append(m)
        o = bpy.data.objects.new("jejak", me)
        bpy.context.collection.objects.link(o)
        o.visible_shadow = False
    # percikan emas yang lepas dari sayap dan badan, melayang turun lalu padam
    m, _, _, e = cahaya_kosong("percik", (1, .56, .16), 5.)
    me = bpy.data.meshes.new("percik")
    a = 1.
    me.from_pydata([(a, 0, 0), (-a, 0, 0), (0, a, 0), (0, -a, 0), (0, 0, a), (0, 0, -a)], [], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
    me.materials.append(m)
    q = random.Random(7)
    for i in range(420):
        lahir = q.uniform(.05, DURASI - .2) if i > 90 else TIBA + q.uniform(-.12, .25)
        k = min(len(F) - 1, max(0, int(np.searchsorted(detik, lahir))))
        T = V(g["ujung"][k][q.randrange(7)]).lerp(V(g["P"][k]), q.uniform(0, .55))
        hid = q.uniform(1.3, 3.0)
        vv = V((q.gauss(0, .5), q.gauss(0, .5), q.uniform(-.15, .5))) if i > 90 else V((q.gauss(0, 1.8), q.gauss(0, .9), q.gauss(.2, 1.4)))
        r = q.uniform(.006, .020) * (1 if q.random() < .85 else 1.7)
        o = bpy.data.objects.new("percik", me)
        bpy.context.collection.objects.link(o)
        o.visible_shadow = False
        ph, W, L, S = q.uniform(0, 6), [], [], []
        for x in np.arange(0, hid + .13, .125):
            u = min(1, x / hid)
            rem = (1 - math.exp(-1.5 * x)) / 1.5
            W.append((lahir + x) * FPS + geser)
            L.append(tuple(T + vv * rem + V((.10 * math.sin(x * 2.2 + ph), .10 * math.cos(x * 1.8 + ph), -.20 * x * x * .5))))
            S.append((r * min(1, x / .12) * (1 - u) ** .8 * (.75 + .25 * math.sin(x * 17 + ph)),) * 3)
        S[-1] = (0.,) * 3
        W, L, S = [W[0] - .5] + W, [L[0]] + L, [(0.,) * 3] + S
        kunci(o, "location", np.array(W), L)
        kunci(o, "scale", np.array(W), S)
    # lampu keemasan yang ikut terbang dan menerangi lantai, piala, dan penonton
    kecuali = bpy.data.collections.new("bukan garuda")
    for x in rig.children:
        kecuali.objects.link(x)
    for c in kecuali.collection_objects:
        c.light_linking.link_state = "EXCLUDE"
    for n, off, kuat in (("cahaya garuda", (0, 0, -.35), 520.), ("cahaya garuda", (0, .7, .5), 170.)):
        L = bpy.data.lights.new(n, "POINT")
        L.color, L.shadow_soft_size, L.use_shadow, L.volume_factor = (1, .50, .14), .9, False, .16
        o = bpy.data.objects.new(n, L)
        bpy.context.collection.objects.link(o)
        kunci(o, "location", F + geser, g["P"] + np.array(off))
        E = np.array([kuat * campur(.35, 1, ss(x, 0, 1.2)) * (1 + 1.1 * math.exp(-((x - TIBA) / .28) ** 2)) for x in detik])
        kunci(L, "energy", F + geser, E)
        o.light_linking.receiver_collection = kecuali
    # lampu khusus burung: tepi hangat dari belakang, tepi dingin dari samping, dan isi lembut dari depan bawah
    hanya = bpy.data.collections.new("hanya garuda")
    for x in rig.children:
        hanya.objects.link(x)
    for off, warna, daya, lebar in (((2.2, 5.2, 3.8), (1, .66, .30), 1500., 2.6), ((-5.0, 2.6, 2.2), (.40, .64, 1), 820., 2.4), ((1.2, -5.0, -1.6), (1, .80, .60), 330., 3.4), ((-2.4, -3.6, 4.4), (.86, .90, 1), 420., 2.6)):
        L = bpy.data.lights.new("rias garuda", "AREA")
        L.energy, L.color, L.size, L.volume_factor = daya * SKALA ** 2, warna, lebar * SKALA, 0
        o = bpy.data.objects.new("rias garuda", L)
        bpy.context.collection.objects.link(o)
        kunci(o, "location", F + geser, g["P"] + np.array(off) * SKALA)
        o.rotation_euler = (-V(off)).to_track_quat("-Z", "Y").to_euler()
        o.light_linking.receiver_collection = hanya
    # pendar lembut di belakang burung dan gelombang cahaya saat berhenti; keduanya menghadap kamera
    papan = []
    for n, warna in (("pendar garuda", (1, .40, .08)),):      # gelombang cahaya dibuang: di layar tampak seperti cincin kusam yang besar
        m, N, l, e = cahaya_kosong(n, warna, 0)
        c, x, r = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeValToRGB")
        x.operation = "LENGTH"
        l.new(c.outputs["Object"], x.inputs[0])
        l.new(x.outputs["Value"], r.inputs[0])
        E = r.color_ramp.elements
        if n[0] == "p":
            E[0].color, E[1].color, E[1].position = (1, 1, 1, 1), (0, 0, 0, 1), 1.
            E.new(.22).color = (.34, .34, .34, 1)
            E.new(.55).color = (.055, .055, .055, 1)
        else:
            E[0].color, E[0].position, E[1].color, E[1].position = (0, 0, 0, 1), .70, (0, 0, 0, 1), 1.
            E.new(.95).color = (1, 1, 1, 1)
            E.new(.90).color = (.16, .16, .16, 1)
        k, z = N.new("ShaderNodeMath"), N.new("ShaderNodeValue")
        k.operation, z.name = "MULTIPLY", "kuat"
        l.new(r.outputs[0], k.inputs[0])
        l.new(z.outputs[0], k.inputs[1])
        l.new(k.outputs[0], e.inputs[1])
        me = bpy.data.meshes.new(n)
        me.from_pydata([(math.cos(q * math.pi / 32), math.sin(q * math.pi / 32), 0) for q in range(64)], [], [tuple(range(64))])
        me.materials.append(m)
        o = bpy.data.objects.new(n, me)
        bpy.context.collection.objects.link(o)
        o.visible_shadow = False
        if n[0] == "p":
            kunci(o, "location", F + geser, g["P"] + np.array([0, .8, 0]))
            kunci(o, "scale", F + geser, np.repeat((g["besar"] * 4.6)[:, None], 3, 1))
            kunci(m.node_tree, 'nodes["kuat"].outputs[0].default_value', F + geser, np.array([(campur(.70, .20, ss(x, .2, 1.8)) if LAHIR else .16) + .24 * math.exp(-((x - TIBA) / .35) ** 2) for x in detik]))
        else:
            o.location = DIAM + V((0, .9, 0))
            u = np.clip((detik - TIBA) / 1.7, 0, 1)
            kunci(o, "scale", F + geser, np.repeat((.5 + 9.5 * (1 - (1 - u) ** 2.6))[:, None], 3, 1))
            kunci(m.node_tree, 'nodes["kuat"].outputs[0].default_value', F + geser, np.where((u > 0) & (u < 1), .85 * (1 - u) ** 1.6, 0))
        papan.append(o)
    return papan


def hadap(papan, cam):
    """Pendar dan gelombang cahaya selalu menghadap kamera."""
    for o in papan:
        c = o.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = cam, "TRACK_Z", "UP_Y"


def pasang(geser=1):
    """Burung lengkap di adegan sekarang. Mengembalikan (rig, objek, data gerak, papan cahaya yang harus menghadap kamera)."""
    rig, o, d = bangun()
    s = bahan(o)
    g = gerakkan(rig, d, geser)
    return rig, o, g, efek(rig, d, g, s)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    import kertas as K
    for x in list(bpy.data.objects):
        bpy.data.objects.remove(x)
    s = K.setup(1280, 16)
    s.world = s.world or bpy.data.worlds.new("w")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.004, .007, .022, 1)
    rig, o, g, papan = pasang()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    s.camera = cam
    dekat = "dekat" in a
    hadap(papan, cam)
    for x, c in (((-5, -7, 9), (.5, .7, 1)), ((6, -5, 3), (1, .6, .8))):
        L = bpy.data.lights.new("l", "AREA")
        L.energy, L.color, L.size = 500, c, 4
        q = bpy.data.objects.new("l", L)
        q.location, q.rotation_euler = x, (V((0, 0, 5)) - V(x)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(q)
    for t in a[1].split(","):
        f = float(t) * FPS + 1
        s.frame_set(int(f), subframe=f % 1)
        p = rig.matrix_world.translation.copy()
        cam.location = p + V((.6, -2.6, .5)) if dekat else p + V((1.0, -8.2, -1.6))
        t_ = p + V((0, -.4, .72)) if dekat else p
        cam.rotation_euler, cam.data.lens = (t_ - cam.location).to_track_quat("-Z", "Y").to_euler(), 34 if dekat else 30
        s.render.filepath = a[0].replace(".jpg", f"_{t}.jpg")
        bpy.ops.render.render(write_still=True)
