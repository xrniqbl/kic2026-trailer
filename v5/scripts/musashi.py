"""Hero Musashi: pedang di tangan dihapus, lalu dipasangi rangka bernama sama dengan rekaman gerak CMU.

Bobot dihitung dari letak tiap bagian model, jadi titik kembar di sambungan tekstur tetap menyatu.
Uji: blender -b --disable-autoexec v5/model/musashi_isi/Musashi.blend --python v5/scripts/musashi.py -- <folder_proyek> <awalan_keluaran>
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "v3", "scripts")]
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
from mathutils.kdtree import KDTree

# sendi diukur dari model pada pose aslinya; kanan tokoh = -x
J = dict(hips=(-.02, .02, .93), back=(-.01, .02, 1.02), spine=(-.01, .02, 1.14), chest=(-.01, .035, 1.27), neck=(-.01, .035, 1.45), neck1=(-.005, .02, 1.50), head=(0, .0, 1.545), top=(0, .075, 1.69),
         Lsh=(.03, .05, 1.41), Larm=(.165, .085, 1.40), Lelb=(.216, .126, 1.105), Lwri=(.280, .107, .955), Lpalm=(.288, .102, .905), Lknu=(.297, .103, .865), Lend=(.295, .098, .825), Lthu=(.275, .070, .87),
         Rsh=(-.05, .04, 1.41), Rarm=(-.195, .045, 1.40), Relb=(-.285, -.022, 1.110), Rwri=(-.350, -.075, .965), Rpalm=(-.364, -.100, .925), Rknu=(-.374, -.120, .885), Rend=(-.370, -.122, .848), Rthu=(-.355, -.155, .90),
         Lhip=(.075, .035, .905), Lkne=(.115, .110, .480), Lank=(.140, .183, .110), Lball=(.215, .085, .030), Ltoe=(.255, .035, .025),
         Rhip=(-.115, .010, .905), Rkne=(-.170, -.045, .480), Rank=(-.253, -.060, .110), Rball=(-.305, -.165, .030), Rtoe=(-.330, -.225, .025))
J = {k: V(v) for k, v in J.items()}
J["obi"], J["obi1"] = V((-.10, -.12, 1.03)), V((-.10, -.12, 1.13))
BONES = [("Hips", None, "hips", "back"), ("LowerBack", "Hips", "back", "spine"), ("Sarung", "LowerBack", "obi", "obi1"), ("Spine", "LowerBack", "spine", "chest"), ("Spine1", "Spine", "chest", "neck"),
         ("Neck", "Spine1", "neck", "neck1"), ("Neck1", "Neck", "neck1", "head"), ("Head", "Neck1", "head", "top")]
for S, s in (("Left", "L"), ("Right", "R")):
    BONES += [(S + "Kain", "Hips", s + "hip", s + "ank"), (s + "HipJoint", "Hips", "hips", s + "hip"), (S + "UpLeg", s + "HipJoint", s + "hip", s + "kne"), (S + "Leg", S + "UpLeg", s + "kne", s + "ank"),
              (S + "Foot", S + "Leg", s + "ank", s + "ball"), (S + "ToeBase", S + "Foot", s + "ball", s + "toe"),
              (S + "Shoulder", "Spine1", s + "sh", s + "arm"), (S + "Arm", S + "Shoulder", s + "arm", s + "elb"), (S + "ForeArm", S + "Arm", s + "elb", s + "wri"),
              (S + "Hand", S + "ForeArm", s + "wri", s + "palm"), (s + "Thumb", S + "Hand", s + "palm", s + "thu"),
              (S + "FingerBase", S + "Hand", s + "palm", s + "knu"), (S + "HandFinger1", S + "FingerBase", s + "knu", s + "end")]


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def seg(p, a, b):
    """Jarak titik ke ruas garis."""
    d = b - a
    t = min(1, max(0, (p - a).dot(d) / d.length_squared))
    return (p - a - d * t).length


def ladder(z, steps):
    """Bobot sepanjang tinggi: steps = [(tulang, batas atas)], berpindah halus di tiap batas."""
    w, left = {}, 1.
    for i, (n, top) in enumerate(steps):
        k = 1. if i == len(steps) - 1 else 1 - ss(z, top - .05, top + .05)
        w[n] = w.get(n, 0) + left * k
        left *= 1 - k
    return w


def mix(a, b, k):
    out = {n: v * (1 - k) for n, v in a.items()}
    for n, v in b.items():
        out[n] = out.get(n, 0) + v * k
    return out


LIPAT = 1.15          # tinggi lipatan lengan baju; di atasnya lengan tertutup kain
TRUNK = [("Hips", .98), ("LowerBack", 1.10), ("Spine", 1.24), ("Spine1", 1.46), ("Neck", 1.51), ("Neck1", 1.55), ("Head", 9)]


def w_arm(p, S, s):
    """Lengan telanjang: siku dan pergelangan menekuk halus di sepanjang ruasnya."""
    a, e, w = J[s + "arm"], J[s + "elb"], J[s + "wri"]
    up, low = (e - a).normalized(), (w - e).normalized()
    k = ss((p - e).dot((up + low).normalized()), -.045, .045)
    h = ss((p - w).dot(low), -.020, .022)
    return mix({S + "Arm": 1 - k, S + "ForeArm": k}, {S + "Hand": 1}, h)


def w_leg(p, S, s):
    k = 1 - ss(p.z, J[s + "kne"].z - .05, J[s + "kne"].z + .05)
    w = {S + "UpLeg": 1 - k, S + "Leg": k}
    w = mix(w, w_body(p), ss(p.z, .17, .27))              # betis di dalam celana bergerak bersama kainnya
    w = mix(w, {S + "Foot": 1}, 1 - ss(p.z, .10, .17))
    toe = (J[s + "toe"] - J[s + "ank"]).to_2d().normalized()
    return mix(w, {S + "ToeBase": 1}, ss((p - J[s + "ball"]).to_2d().dot(toe), -.015, .03) if p.z < .11 else 0)


def w_body(p):
    """Kimono dan celana lebar: badan menurut tinggi, lengan baju ikut lengan, kain bawah dibagi ke dua kaki."""
    w = ladder(p.z, TRUNK)
    if p.z > 1.02:
        for S, s in (("Left", "L"), ("Right", "R")):
            sx = 1 if s == "L" else -1
            a, e = J[s + "arm"], J[s + "elb"]
            out = (p.x - a.x) * sx
            k = ss(out, -.045, .035) * ss(p.z, 1.05, 1.10)
            if k > 0:
                low = ss((p - e).dot((e - a).normalized()), -.045, .045)
                w = mix(w, {S + "Shoulder": .6, "Spine1": .4}, ss(out, -.10, -.03) * ss(p.z, 1.30, 1.38) * (1 - k))
                w = mix(w, {S + "Arm": 1 - low, S + "ForeArm": low}, k)
        return w
    t = 1 - ss(p.z, .58, .90)                         # pinggul ikut badan, supaya kain tidak naik melewati sabuk saat kaki maju
    zl = min(1., max(0., (.93 - p.z) / .82))
    a = J["Lhip"].lerp(J["Lank"], zl)
    b = J["Rhip"].lerp(J["Rank"], zl)
    d = (a - b).to_2d()
    side = ((p - (a + b) / 2).to_2d()).dot(d) / d.length_squared      # -.5 kanan .. +.5 kiri
    left = ss(side, -.42, .42)
    legs = {}
    for S, s, k in (("Left", "L", left), ("Right", "R", 1 - left)):
        legs[S + "Kain"] = k
    return mix(w, legs, t * .92)


def w_head(p):
    """Rahang dan dagu ikut kepala, bukan leher; batasnya garis miring dari bawah dagu ke tengkuk. Tanpa ini wajah tertarik memanjang saat kepala diputar."""
    k = ss(p.z - (1.458 + .75 * (p.y + .055)), -.010, .006)
    return mix(ladder(p.z, [("Neck", 1.47), ("Neck1", 9)]), {"Head": 1}, k)


def w_coat(p):
    """Mantel tersampir di bahu: atas ikut dada dan bahu, bawah ikut punggung."""
    w = ladder(p.z, [("LowerBack", 1.02), ("Spine", 1.18), ("Spine1", 9)])
    for S, s in (("Left", "L"), ("Right", "R")):
        sx = 1 if s == "L" else -1
        k = ss((p.x - J[s + "arm"].x) * sx, -.09, .03) * ss(p.z, 1.18, 1.34)
        near = 1 - ss(seg(p, J[s + "arm"], J[s + "elb"]), .10, .22)
        w = mix(w, {S + "Shoulder": .65, S + "Arm": .35}, k * near)
    return w


def islands(o):
    """Bagian terpisah: titik berimpit dianggap satu. Mengembalikan daftar nomor titik per bagian, terbesar dulu menurut muka."""
    key, p, ids = {}, [], []
    for v in o.data.vertices:
        k = tuple(round(x, 4) for x in o.matrix_world @ v.co)
        if k not in key:
            key[k] = len(p)
            p.append(len(p))
        ids.append(key[k])

    def root(i):
        while p[i] != i:
            p[i] = p[p[i]]
            i = p[i]
        return i
    for f in o.data.polygons:
        a = root(ids[f.vertices[0]])
        for i in f.vertices[1:]:
            b = root(ids[i])
            if a != b:
                p[b] = a
    n, g = {}, {}
    for f in o.data.polygons:
        r = root(ids[f.vertices[0]])
        n[r] = n.get(r, 0) + 1
    for i, k in enumerate(ids):
        g.setdefault(root(k), []).append(i)
    return [g[r] for r in sorted(g, key=lambda r: -n.get(r, 0))]


def w_baju(o, ids, ketiak=1.28):
    """Bobot baju dan celana per titik. Di bawah ketiak, badan baju dan lengan baju adalah potongan terpisah: hanya lengan baju yang ikut lengan."""
    P, satu, key = [v.co for v in o.data.vertices], {}, {}
    for i in ids:
        satu[i] = key.setdefault(tuple(round(x, 4) for x in P[i]), i)
    muka = [[satu[i] for i in f.vertices] for f in o.data.polygons if f.vertices[0] in satu]
    induk, dekat = {}, {}

    def root(i):
        while induk.setdefault(i, i) != i:
            i = induk[i]
        return i
    for f in muka:
        for a, b in zip(f, f[1:] + f[:1]):
            dekat.setdefault(a, set()).add(b)
            dekat.setdefault(b, set()).add(a)
        if all(P[i].z < ketiak for i in f):
            for i in f[1:]:
                induk[root(i)] = root(f[0])
    n = {}
    for i in list(induk):
        n[root(i)] = n.get(root(i), 0) + 1
    utama = max(n, key=n.get)
    torso = {i for i in induk if root(i) == utama}
    W = {}
    for i in set(satu.values()):
        w = w_body(P[i])
        if i in torso and P[i].z > 1.02:
            w = {k: x for k, x in w.items() if "Arm" not in k and "Shoulder" not in k}
            w = w if sum(w.values()) > .05 else ladder(P[i].z, TRUNK)
            t = sum(w.values())
            w = {k: x / t for k, x in w.items()}
        W[i] = w
    for _ in range(6):                                    # peralihan halus di sekitar ketiak saja
        N = {}
        for i, w in W.items():
            k = .5 * ss(P[i].z, 1.20, 1.28) * (1 - ss(P[i].z, 1.36, 1.42))
            if k > 0 and i in dekat:
                r = {}
                for j in dekat[i]:
                    for m, x in W[j].items():
                        r[m] = r.get(m, 0) + x / len(dekat[i])
                w = mix(w, r, k)
            N[i] = w
        W = N
    return {i: W[a] for i, a in satu.items()}, {i for i, a in satu.items() if a in torso}


def build():
    """Rakit hero di berkas yang sedang terbuka. Mengembalikan rangka dan daftar mesh-nya."""
    keep = [bpy.data.objects[n] for n in ("Part1", "Part1_1", "Part2", "Part3")]
    for o in keep:
        m = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = m
    for o in list(bpy.data.objects):            # termasuk Part3_1, yaitu dua pedang yang dipegang
        if o not in keep:
            bpy.data.objects.remove(o)
    ad = bpy.data.armatures.new("musashi")
    rig = bpy.data.objects.new("musashi", ad)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n, up, a, b in BONES:
        e = ad.edit_bones.new(n)
        e.head, e.tail = J[a], J[b]
        if up:
            e.parent = ad.edit_bones[up]
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in keep:
        o.data.transform(o.matrix_world)
        o.matrix_world.identity()
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        G = {n: o.vertex_groups.new(name=n) for n, *_ in BONES}
        rule = {}
        if o.name == "Part3":
            isl = islands(o)
            badan = set(isl[0])
            muka = [tuple(f.vertices) for f in o.data.polygons if f.vertices[0] in badan]
            asal, torso = w_baju(o, isl[0])
            tepi = [f for f in muka if not all(i in torso for i in f)]
            titik = [v.co for v in o.data.vertices]
            semua = BVHTree.FromPolygons(titik, muka), muka
            selain_badan = BVHTree.FromPolygons(titik, tepi), tepi

            def kain(p, lapis=semua):
                """Bobot permukaan baju atau celana terdekat, dan jaraknya: yang tertutup kain bergerak persis bersama kain itu."""
                c, _, i, d = lapis[0].find_nearest(p)
                q = [titik[k] for k in lapis[1][i]]
                w = {}
                for x, k in zip(lapis[1][i], poly_3d_calc(q, c)):
                    for n, t in asal[x].items():
                        w[n] = w.get(n, 0) + t * k
                return w, d

            def lengan(p, S, s):
                """Lengan di dalam lengan baju ikut kainnya, supaya kulit tidak menembus."""
                return mix(w_arm(p, S, s), kain(p, selain_badan)[0], ss(p.z, LIPAT, LIPAT + .04))

            def betis(p, S, s):
                return mix(w_leg(p, S, s), kain(p)[0], ss(p.z, .17, .27))

            def coat(p):
                """Mantel yang menempel di badan bergerak bersama baju di bawahnya, supaya baju tidak menembus."""
                w, d = kain(p)
                return mix(w_coat(p), w, (1 - ss(d, .07, .16)) * ss(p.z, 1.06, 1.16))
            luar = set(isl[1])
            lapis = [tuple(f.vertices) for f in o.data.polygons if f.vertices[0] in luar]
            mantel = BVHTree.FromPolygons([v.co for v in o.data.vertices], lapis)
            bobot = {i: coat(o.data.vertices[i].co) for i in luar}

            def baju(p, w):
                """Baju yang menempel tepat di balik mantel bergerak bersama muka mantel itu, supaya tidak menyembul."""
                c, _, i, d = mantel.find_nearest(p)
                k = (1 - ss(d, .010, .028)) * ss(p.z, 1.16, 1.22)
                if k <= 0:
                    return w
                m = {}
                for t, j in zip(poly_3d_calc([o.data.vertices[j].co for j in lapis[i]], c), lapis[i]):
                    for n, x in bobot[j].items():
                        m[n] = m.get(n, 0) + x * t
                return mix(w, m, k)
            for k, ids in enumerate(isl):
                q = [o.data.vertices[i].co for i in ids]
                c = sum(q, V()) / len(q)
                if k == 0:
                    f = baju
                elif k == 1:
                    f = coat
                elif len(ids) > 500 and len(ids) < 600 and abs(c.x) > .18 and .8 < min(p.z for p in q) < .9:      # dua lengan
                    f = (lambda p: lengan(p, "Left", "L")) if c.x > 0 else (lambda p: lengan(p, "Right", "R"))
                elif max(p.z for p in q) < .5:                      # betis dan sepatu
                    f = (lambda p: betis(p, "Left", "L")) if c.x > 0 else (lambda p: betis(p, "Right", "R"))
                elif c.z > 1.6:
                    f = lambda p: {"Head": 1}                       # pita kuncir
                elif c.z > 1.15:
                    f = lambda p: {"Spine1": 1}                     # simpul di dada
                else:
                    f = (lambda p: {"Sarung": 1}) if c.x < -.04 else (lambda p: {"Hips": .5, "LowerBack": .5})     # sarung pedang dan jimatnya; ikatan sabuk
                for i in ids:
                    rule[i] = f
        for v in o.data.vertices:
            w = (rule[v.index](v.co, asal[v.index]) if rule[v.index] is baju else rule[v.index](v.co)) if rule else w_head(v.co) if o.name == "Part2" else {"Head": 1}
            t = sum(w.values())
            for n, k in w.items():
                if k / t > .003:
                    G[n].add([v.index], k / t, "REPLACE")
        o.parent = rig
        o.modifiers.new("rangka", "ARMATURE").object = rig
    return rig, keep


def axes():
    """Arah jari dan telapak pada pose diam, dipakai hands.orient."""
    import hands
    import tangan
    for S, s, sx in (("Left", "L", 1), ("Right", "R", -1)):
        if S in tangan.HAND:
            hands.AXES[S] = tuple(x.copy() for x in tangan.HAND[S]["axes"][:2])
            continue
        a = (J[s + "knu"] - J[s + "wri"]).normalized()
        q = V((-sx, 0, 0))
        hands.AXES[S] = a, (q - a * q.dot(a)).normalized()


def arms(sk, p, power=.95, wide=.10):
    """Lengan menggantung santai, mengayun berlawanan dengan kaki, telapak menghadap paha."""
    import hands
    h = sk.fk(p)[1]
    for S, O, sx in (("Left", "Right", 1), ("Right", "Left", -1)):
        reach = (sk.head[S + "ForeArm"] - sk.head[S + "Arm"]).length + (sk.head[S + "Hand"] - sk.head[S + "ForeArm"]).length
        a = max(-.45, min(.60, (h["Hips"].y - h[O + "Foot"].y) * power + .06))
        k = reach * (.965 - .06 * max(0, a))
        tip = V((-sx * .06, -math.sin(a + .22), -math.cos(a + .22)))
        m = hands.orient(S, sk.rest[S + "Hand"], tip, V((-sx, .18, 0)))
        sk.arm(p, S, h[S + "Arm"] + V((sx * wide, -k * math.sin(a), -k * math.cos(a))), m, V((sx * .30, 1, -.1)))


BUKA = dict(Left=14.5, Right=8.5)         # derajat lengan atas dari badan; secukupnya supaya tangan tidak menyentuh celana lebar


def ayun_lengan(sk, P, bobot=None):
    """Lengan tergantung dari bahu dan mengayun berlawanan dengan kaki, seperti orang berjalan biasa.

    Siku lebih menekuk saat tangan di depan, lengan bawah menyusul lengan atas, dan tangan masuk sedikit ke depan paha.
    bobot(S, f) -> 0..1: seberapa kuat menggantikan gerak lengan yang sudah ada."""
    import hands
    import numpy as np
    n = len(P)
    if not n:
        return P
    H = [sk.fk(p)[1] for p in P]
    r = np.arange(-6, 7)
    w = np.exp(-.5 * (r / 2.) ** 2)
    halus = lambda a: np.convolve(np.pad(a, 6, mode="edge"), w / w.sum(), "valid")
    for S, O, sx in (("Left", "Right", 1), ("Right", "Left", -1)):
        A = halus(np.array([h["Hips"].y - h[O + "Foot"].y for h in H]))
        A = np.where(A > 0, A * .95, A * (.80 if S == "Left" else .42)) + .05      # sarung pedang ada di belakang tangan kanan
        A = np.clip(halus(A), -.34, .46)
        L1, L2 = (sk.head[S + "ForeArm"] - sk.head[S + "Arm"]).length, (sk.head[S + "Hand"] - sk.head[S + "ForeArm"]).length
        for f, p in enumerate(P):
            k = bobot(S, f) if bobot else 1.
            if k <= 0:
                continue
            a, lag = A[f], A[max(0, f - 2)]
            maju = max(0., lag)
            b, c = math.radians(BUKA[S]), math.radians(21) + .55 * maju
            b2 = b - .42 * maju
            q = p[0][S + "Shoulder"]
            q0 = q.copy()
            q0.identity()
            p[0][S + "Shoulder"] = q.slerp(q0 if q.dot(q0) >= 0 else -q0, .75 * k)     # bahu turun, tidak terangkat
            h = sk.fk(p)[1]
            u = V((sx * math.sin(b), -math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b)))
            d = V((sx * math.sin(b2), -math.sin(lag + c) * math.cos(b2), -math.cos(lag + c) * math.cos(b2)))
            siku = h[S + "Arm"] + u * L1
            tangan = siku + d * L2
            lurus = (tangan - h[S + "Arm"]).normalized()
            pole = siku - h[S + "Arm"]
            pole = pole - lurus * pole.dot(lurus)
            tip = d + V((-sx * .10, .02, -.34)) + V((0, .45 * (a - lag), 0))           # pergelangan lemas, jatuh oleh beratnya
            m = hands.orient(S, sk.rest[S + "Hand"], tip, V((-sx, .30, 0)))
            sk.arm(p, S, tangan, m, pole, k)
    return P


def lift(sk, P, height=.045):
    """Angkat kaki yang sedang melangkah supaya tidak terseret; kaki yang menapak tidak disentuh."""
    n = len(P)
    H = [sk.fk(p)[1] for p in P]
    for S in ("Left", "Right"):
        T = [h[S + "ToeBase"] for h in H]
        v = [(T[min(n - 1, i + 1)] - T[max(0, i - 1)]).to_2d().length / 2 for i in range(n)]
        i = 0
        while i < n:
            if v[i] < .014:
                i += 1
                continue
            j = i
            while j + 1 < n and v[j + 1] >= .014:
                j += 1
            far = (T[j] - T[i]).to_2d().length
            top = height * ss(far, .05, .40)          # langkah kecil diangkat sedikit saja
            for f in range(i, j + 1):
                k = math.sin(math.pi * (f - i + 1) / (j - i + 2)) ** .85
                sk.leg(P[f], S, H[f][S + "Foot"] + V((0, 0, top * k)))
            i = j + 1


def stroll(rig, root, total, clip="07_01", look=None, lantai=.005):
    """Jalan berulang dari rekaman, dengan ayunan lengan, pandangan lurus, dan tapakan yang terkunci di tanah."""
    import hero_base as HB
    import motion as MO
    axes()
    n = HB.retarget(rig, f"{root}/v3/dl/mocap/{clip}.bvh", first=5)
    sk = MO.Skel(rig)
    pose, L, D = MO.cycle(sk, MO.grab(rig, n))
    P = []
    for f in range(total):
        p = pose(f * (1 + .03 * MO.noise(f, 3)))
        for m in ("Neck", "Neck1", "Head"):      # leher rekaman tidak cocok dengan proporsi model; mulai dari lurus, lalu diarahkan
            p[0][m].identity()
        yaw, nod = look(f) if look else (0, 4)
        if look:                                 # bahu ikut sedikit berputar saat menoleh
            sk.fk(p, {"Spine1": MO.rot("Z", yaw * .16)})
        MO.gaze(sk, p, yaw + 5 * MO.noise(f, 2), nod + 1.5 * MO.noise(f, 1), .9)
        P.append(p)
    ayun_lengan(sk, P)
    P = MO.smooth(P, lambda m: 1.4 if "Arm" in m or "Shoulder" in m else .8)
    k = MO.lock_feet(sk, P)
    import kaki
    kaki.lurus(sk, P, lantai)
    MO.write(rig, P)
    print("JALAN siklus", L, "tapakan terkunci", k, "telapak", round(MO.ball_low(sk, P), 3))
    return sk, P


def studio(w=600, h=800):
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 24
    s.view_settings.view_transform = "Standard"
    s.render.resolution_x, s.render.resolution_y = w, h
    s.world = s.world or bpy.data.worlds.new("w")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.40, .42, .46, 1)
    d = bpy.data.lights.new("l", "SUN")
    d.energy = 2.2
    L = bpy.data.objects.new("l", d)
    s.collection.objects.link(L)
    L.rotation_euler = (.8, .1, -.5)
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(c)
    s.camera = c
    c.data.lens = 60
    return c


if __name__ == "__main__":
    root, out = sys.argv[sys.argv.index("--") + 1:][:2]
    rig, parts = build()
    print("MUSASHI", len(rig.data.bones), "tulang", sum(len(o.data.vertices) for o in parts), "titik")
    s = bpy.context.scene
    s.render.fps = 24
    stroll(rig, root, 96)
    c = studio()
    for i, (f, a) in enumerate(((30, 0), (36, 0), (42, 45), (48, 90), (54, 180), (60, 270))):
        s.frame_set(f)
        h = (rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation
        a = math.radians(a)
        t = h + V((0, 0, .02))
        c.location = t + V((math.sin(a) * 4.6, -math.cos(a) * 4.6, .25))
        c.rotation_euler = (t - c.location).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = f"{out}_{i}.png"
        bpy.ops.render.render(write_still=True)
    print("DONE")
