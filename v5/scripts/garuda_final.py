"""Perbaikan akhir rangkaian Garuda (Langit, Kota, Senayan) di atas master 10_Garuda_Ultra_Cinema. Berkas asal tidak diubah, tidak merender.

blender -b Garuda-KIC-Ultra-Cinema.blend --python garuda_final.py -- <keluaran.blend>
Gerak dibaca per frame, dihaluskan, diberi kehidupan sesudah mendarat, lalu dikunci lagi per frame supaya aman dirender 60 fps.
"""
import math
import random
import sys

import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Matrix, Quaternion, Vector as V

keluar = sys.argv[sys.argv.index("--") + 1]
s = bpy.context.scene
A, Z = 1, 506                                   # film memakai frame 1 .. 504,6
F = np.arange(A, Z + 1)
POTONG = (83, 347)                              # kamera berganti di sini
hero, rig = bpy.data.objects["Hero_Bird"], bpy.data.objects["Garuda_Rig"]
s.frame_end = Z


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * x * (x * (6 * x - 15) + 10)


def kurva(x):
    a = x.animation_data
    if not a or not a.action:
        return []
    b = anim_utils.action_get_channelbag_for_slot(a.action, a.action_slot)
    return list(b.fcurves) if b else []


def buang(x, *jalur):
    a = x.animation_data
    b = anim_utils.action_get_channelbag_for_slot(a.action, a.action_slot) if a and a.action else None
    for f in list(b.fcurves) if b else []:
        if f.data_path in jalur:
            b.fcurves.remove(f)


def kunci(x, jalur, nilai, grup=None):
    """Satu kunci per frame dengan lengkung otomatis."""
    a = x.animation_data or x.animation_data_create()
    if a.action is None:
        a.action = bpy.data.actions.new(x.name)
    b = anim_utils.action_ensure_channelbag_for_slot(a.action, a.action_slot)
    for i, y in enumerate(np.atleast_2d(np.asarray(nilai, "f8").T)):
        f = b.fcurves.new(jalur, index=i)
        f.keyframe_points.add(len(F))
        f.keyframe_points.foreach_set("co", np.stack([F, y], 1).astype("f4").ravel())
        n = len(F)
        E = bpy.types.Keyframe.bl_rna.properties
        f.keyframe_points.foreach_set("interpolation", np.full(n, E["interpolation"].enum_items["BEZIER"].value, "i4"))
        for h in ("handle_left_type", "handle_right_type"):
            f.keyframe_points.foreach_set(h, np.full(n, E[h].enum_items["AUTO"].value, "i4"))
        for q in (f.keyframe_points[0], f.keyframe_points[n - 1]):
            q.handle_left_type = q.handle_right_type = "VECTOR"
        f.update()


def searah(Q):
    """Tanda quaternion dibuat bersambung sepanjang waktu."""
    Q = Q.copy()
    for i in range(1, len(Q)):
        t = (Q[i] * Q[i - 1]).sum(-1, keepdims=True) < 0
        Q[i] = np.where(t, -Q[i], Q[i])
    return Q


def halus(X, sigma):
    """Gauss sepanjang waktu; sigma boleh berbeda tiap frame. Ujung data diteruskan lurus."""
    n = len(X)
    sigma = np.broadcast_to(np.asarray(sigma, "f8"), (n,))
    k = np.arange(-24, 25)
    P = np.concatenate([X[:1] * 2 - X[1:25][::-1], X, X[-1:] * 2 - X[-25:-1][::-1]])
    out = np.empty_like(X)
    for i in range(n):
        w = np.exp(-.5 * (k / max(1e-3, sigma[i])) ** 2)
        out[i] = np.tensordot(w / w.sum(), P[i:i + 49], 1)
    return out


def satuan(Q):
    return Q / np.linalg.norm(Q, axis=-1, keepdims=True)


# ---------------------------------------------------------------- baca gerak asli
B = [b.name for b in rig.pose.bones]
I = {n: i for i, n in enumerate(B)}
KEP = np.array([rig.data.bones[n].head_local[:] for n in B])                 # semua tulang tanpa induk dan sejajar sumbu
N = len(F)
Hp, Hq, Hs, Bp, Bq = np.empty((N, 3)), np.empty((N, 4)), np.empty((N, 3)), np.empty((N, len(B), 3)), np.empty((N, len(B), 4))
RIG = []
KAM = [bpy.data.objects[n] for n in ("Shot Awan", "Shot Kota", "Shot Stadion")]
for i, f in enumerate(F):
    s.frame_set(int(f))
    m = hero.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world
    RIG.append(m.inverted() @ rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)
    p, q, sk = m.decompose()
    Hp[i], Hq[i], Hs[i] = p, q, sk
    for j, b in enumerate(rig.pose.bones):
        Bp[i, j], q = b.location, (b.rotation_quaternion if b.rotation_mode == "QUATERNION" else b.rotation_euler.to_quaternion())
        Bq[i, j] = q
Hq, Bq = searah(Hq), searah(Bq)
Hq_asal, Hp_asal = Hq.copy(), Hp.copy()

# ---------------------------------------------------------------- jalur dan putaran badan
sig = np.array([1.6 + 5.4 * ss(f, 6, 18) * (1 - ss(f, 42, 58)) for f in F])     # putaran 130 derajat dalam 10 frame dibagi menjadi gulungan panjang
diam = np.array([1 - ss(f, 398, 410) for f in F])                              # menjelang atap jalur asli dipakai apa adanya, supaya cakar tetap menapak
Hq = satuan(Hq * (1 - diam[:, None]) + satuan(halus(Hq, sig)) * diam[:, None])
Hp = Hp * (1 - diam[:, None]) + halus(Hp, 1.8) * diam[:, None]

# ---------------------------------------------------------------- tulang
Bq = searah(Bq)
ekor = np.array([n.startswith(("juntai", "ekor")) for n in B])
Bq[:, ~ekor], Bp[:, ~ekor] = satuan(halus(Bq[:, ~ekor], .8)), halus(Bp[:, ~ekor], .8)
Bq[:, ekor], Bp[:, ekor] = satuan(halus(Bq[:, ekor], 1.7)), halus(Bp[:, ekor], 1.7)


# ---------------------------------------------------------------- burung tetap hidup sesudah mendarat, dan bulu kena angin
def rot(sumbu, derajat):
    return Matrix.Rotation(math.radians(derajat), 4, sumbu)


def poros(p, R):
    return Matrix.Translation(p) @ R @ Matrix.Translation(-p)


def lengkung(f, T):
    """Pandangan berpindah cepat lalu bertahan, seperti burung pemangsa."""
    y = T[0][1]
    for (a, b, v) in T[1:]:
        y += (v - y) * ss(f, a, b)
    return y


TOLEH = [(0, 0.), (446, 455, 15.), (474, 482, -11.), (497, 506, 4.)]          # derajat ke kiri/kanan
TUNDUK = [(0, 0.), (444, 455, -5.), (473, 484, 4.), (496, 506, -2.)]
MIRING = [(0, 0.), (447, 457, 6.), (475, 484, -5.), (497, 506, 1.)]
BADAN, DASAR = Bq[:, I["badan"]].copy(), []
RUAS = [sorted((n for n in B if n.startswith(f"juntai{k}_")), key=lambda n: int(n.split("_")[1])) for k in range(5)]
FASE = np.cumsum([(6.1 * (1 - ss(f, 418, 446)) + 2.3 * ss(f, 418, 446)) / 24 for f in F])      # laju gelombang angin berubah halus saat mendarat
KELUARGA = {"leher1": ("leher1", "leher2", "kepala", "jambul"), "leher2": ("leher2", "kepala", "jambul"), "kepala": ("kepala", "jambul")}
sayap = {q: [n for n in B if n.endswith((q, q + "u")) and not n.startswith("kaki")] for q in "RL"}
belakang = [n for n in B if n.startswith(("ekor", "juntai"))]
for i, f in enumerate(F):
    w = ss(f, 418, 446)                                                        # 0 terbang .. 1 bertengger
    D = {n: Matrix.Translation(V(KEP[j]) + V(Bp[i, j])) @ Quaternion(Bq[i, j]).to_matrix().to_4x4() @ Matrix.Translation(-V(KEP[j])) for n, j in I.items()}
    titik = lambda n: D[n] @ V(KEP[I[n]])
    t = f / 24
    napas = math.sin(2 * math.pi * t / 2.6) + .25 * math.sin(2 * math.pi * t / 1.3 + .6)
    X = Matrix.Translation(V((0, 0, .011 * napas * w))) @ poros(titik("badan"), rot("X", .55 * napas * w))
    for n in B:
        if not n.startswith("kaki"):
            D[n] = X @ D[n]
    yaw, naik, gulung = lengkung(f, TOLEH), lengkung(f, TUNDUK), lengkung(f, MIRING)
    naik += (.9 * math.sin(t * 1.7) + .5 * math.sin(t * 3.1 + 1)) * w
    yaw += (.8 * math.sin(t * 1.3 + 2)) * w
    for n, k in (("leher1", .24), ("leher2", .34), ("kepala", .42)):
        R = poros(titik(n), rot("Z", yaw * k) @ rot("X", naik * k) @ rot("Y", gulung * k))
        for q in KELUARGA[n]:
            D[q] = R @ D[q]
    angin = 1 - .62 * w                                                        # jambul bergetar oleh angin, lebih tenang saat bertengger
    D["jambul"] = poros(titik("jambul"), rot("X", angin * (2.1 * math.sin(t * 13.1) + 1.3 * math.sin(t * 21.7 + 1.1))) @ rot("Z", angin * 1.3 * math.sin(t * 9.3 + .4))) @ D["jambul"]
    for q, sx in (("R", 1), ("L", -1)):                                        # sayap terlipat ikut naik turun oleh napas, lalu dirapikan sekali
        rapi = 3.2 * math.exp(-((f - 468) / 5.5) ** 2) * (1 if q == "R" else .55)
        R = poros(titik("atas" + q), rot("Y", -sx * (.7 * napas * w + rapi)))
        for n in sayap[q]:
            D[n] = R @ D[n]
    pangkal = D["badan"] @ V((0, -.92, .03))
    R = poros(pangkal, rot("Z", w * (2.4 * math.sin(t * 1.15 + .5) + .8 * math.sin(t * 2.9))) @ rot("X", w * (1.5 * math.sin(t * 1.5) - .8 * napas)))
    for n in belakang:
        D[n] = R @ D[n]
    DASAR.append(D["badan"].copy())
    for n, j in I.items():
        m = Matrix.Translation(-V(KEP[j])) @ D[n] @ Matrix.Translation(V(KEP[j]))
        Bp[i, j], Bq[i, j] = m.translation, m.to_quaternion()


def juntai(i, angkat):
    """Kelima bulu juntai pada frame ke-i: tiap ruas menyusul badan dengan jeda, ujungnya paling lambat. Mengembalikan matriks tulang dan titik-titiknya."""
    f, D, titik = F[i], {}, []
    w = ss(f, 418, 446)
    laju = 1 - w
    qb = DASAR[i].to_quaternion()
    kini = Quaternion(Hq[i]) @ qb
    for k in range(5):
        ruas = RUAS[k]
        sendi, gz, gx = DASAR[i] @ V(KEP[I[ruas[0]]]), 0., 0.
        for a, n in enumerate(ruas):
            u = (a + 1) / len(ruas)
            x = max(0., i - 7.5 * u)
            x0 = int(x)
            x1 = min(N - 1, x0 + 1)
            dulu = (Quaternion(Hq[x0]) @ Quaternion(BADAN[x0])).slerp(Quaternion(Hq[x1]) @ Quaternion(BADAN[x1]), x - x0)
            susul = Quaternion().slerp(kini.inverted() @ dulu, .55)
            gz += (1.7 * laju + 1.2 * w) * math.sin(FASE[i] - a * .66 + k * 1.3) * (.35 + u)
            gx += (1.9 * laju + .7 * w) * math.sin(FASE[i] * 1.17 - a * .60 + k * .8) * (.35 + u) - angkat
            R = qb @ susul @ rot("Z", gz).to_quaternion() @ rot("X", gx).to_quaternion()
            D[n] = Matrix.Translation(sendi) @ R.to_matrix().to_4x4() @ Matrix.Translation(-V(KEP[I[n]]))
            arah = V(KEP[I[ruas[min(a + 1, len(ruas) - 1)]]]) - V(KEP[I[ruas[min(a, len(ruas) - 2)]]])
            sendi = D[n] @ (V(KEP[I[n]]) + arah)
            titik.append(sendi)
        titik += [sendi + R @ arah.normalized() * x + R @ V((y, 0, 0)) for x in (.25, .55) for y in (-.3, 0, .3)]      # kipas di ujung bulu
    return D, titik


atap = bpy.data.objects["Senayan atap membran"]
Mi = atap.matrix_world.inverted()


def terendah(i, titik):
    """Jarak terkecil titik bulu ke atap dalam satuan scene; besar bila tidak di atas atap."""
    m = Matrix.LocRotScale(V(Hp[i]), Quaternion(Hq[i]), V(Hs[i])) @ RIG[i]
    jarak = 9.
    for p in titik:
        p = m @ p
        ok, q, _, _ = atap.ray_cast(Mi @ (p + V((0, 0, 30))), (Mi.to_3x3() @ V((0, 0, -1))).normalized())
        if ok:
            jarak = min(jarak, p.z - (atap.matrix_world @ q).z)
    return jarak


L = np.zeros(N)
for i, f in enumerate(F):
    if f >= 380:
        while L[i] < 14 and terendah(i, juntai(i, L[i])[1]) < .16:
            L[i] += .5
mentah = L.copy()
L = np.array([L[max(0, i - 7):i + 8].max() for i in range(N)])                 # sudah terangkat sebelum menyentuh
L = halus(L[:, None], 4.)[:, 0]
print("BULU DIANGKAT maks", round(float(mentah.max()), 1), "derajat per ruas, mulai frame", int(F[mentah > 0][0]) if (mentah > 0).any() else None)
for i in range(N):
    D, _ = juntai(i, L[i])
    for n, M in D.items():
        j = I[n]
        m = Matrix.Translation(-V(KEP[j])) @ M @ Matrix.Translation(V(KEP[j]))
        Bp[i, j], Bq[i, j] = m.translation, m.to_quaternion()
Bq = searah(Bq)

# ---------------------------------------------------------------- kunci ulang
for c in hero.constraints:
    c.enabled = False
buang(hero, "location", "rotation_quaternion", 'constraints["Follow Path"].offset_factor')
hero.rotation_mode = "QUATERNION"
kunci(hero, "location", Hp)
kunci(hero, "rotation_quaternion", Hq)
hero.scale = Hs[0]
buang(rig, *[f'pose.bones["{n}"].{x}' for n in B for x in ("location", "rotation_quaternion", "rotation_euler")])
for n, j in I.items():
    rig.pose.bones[n].rotation_mode = "QUATERNION"
    kunci(rig, f'pose.bones["{n}"].location', Bp[:, j])
    kunci(rig, f'pose.bones["{n}"].rotation_quaternion', Bq[:, j])

# awan yang terbelah sayap mengikuti jalur baru
ubah = [Matrix.LocRotScale(V(Hp[i]), Quaternion(Hq[i]), None) @ Matrix.LocRotScale(V(Hp_asal[i]), Quaternion(Hq_asal[i]), None).inverted() for i in range(N)]
pindah = 0
for m in bpy.data.materials:
    if not m.node_tree:
        continue
    G = {}
    for f in kurva(m.node_tree):
        n = m.node_tree.nodes.get(f.data_path.split('"')[1]) if '"' in f.data_path else None
        if n and n.bl_idname == "ShaderNodeCombineXYZ":
            G.setdefault(n.name, {})[int(f.data_path.split("inputs[")[1].split("]")[0])] = f
    for g in G.values():
        if len(g) == 3 and len({len(f.keyframe_points) for f in g.values()}) == 1:
            for K in zip(*(g[a].keyframe_points for a in range(3))):
                i = min(N - 1, max(0, round(K[0].co.x) - A))
                p = ubah[i] @ V([k.co.y for k in K])
                for k, y in zip(K, p):
                    k.co.y = y
            for f in g.values():
                f.update()
            pindah += 1
for o in s.objects:
    if o.name.startswith("Pusaran |"):
        i = int(o.name.split()[-1]) - A
        a, b = V(o.location), ubah[i] @ V(o.location)
        for f in kurva(o):
            if f.data_path == "location":
                for k in f.keyframe_points:
                    k.co.y += (b - a)[f.array_index]
                f.update()
        pindah += 1
print("ARUS AWAN dipindah", pindah)

# kamera: haluskan di dalam tiap shot
for c, a, b in zip(KAM, (1, 83, 347), (85, 352, 506)):
    for jalur in ("location", "rotation_quaternion"):
        K = sorted((f for f in kurva(c) if f.data_path == jalur), key=lambda f: f.array_index)
        x = np.array([[k.co.x for k in f.keyframe_points] for f in K])
        y = np.array([[k.co.y for k in f.keyframe_points] for f in K]).T
        if jalur[0] == "r":
            y = searah(y)
        y = halus(y, 2.2)
        if jalur[0] == "r":
            y = satuan(y)
        for f, u in zip(K, y.T):
            for k, v in zip(f.keyframe_points, u):
                k.co.y, k.interpolation, k.handle_left_type, k.handle_right_type = v, "BEZIER", "AUTO", "AUTO"
            for q in (f.keyframe_points[0], f.keyframe_points[-1]):
                q.handle_left_type = q.handle_right_type = "VECTOR"
            f.update()

# nilai yang melompat di pergantian kamera tidak boleh bercampur di gambar antara
tahan = 0
sumber = [*bpy.data.materials, s.world, *bpy.data.lights, *bpy.data.objects, *bpy.data.node_groups, s]
for x in [getattr(q, "node_tree", None) for q in sumber] + sumber:
    for f in kurva(x) if x is not None else []:
        if x in KAM or x in (hero, rig):
            continue
        for a, b in zip(f.keyframe_points, list(f.keyframe_points)[1:]):
            if b.co.x - a.co.x <= 1.01 and round(b.co.x) in POTONG and abs(a.co.y - b.co.y) > 1e-6:
                a.interpolation = "CONSTANT"
                tahan += 1
print("NILAI DITAHAN DI POTONGAN", tahan)

# ---------------------------------------------------------------- percikan: butir diam yang tampak seperti confetti dibuang, bara dikecilkan dan dijarangkan
r = random.Random(12)
for n in ("KIC_Cinema_Golden_Motes",):
    if n in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[n])
b = bpy.data.objects["Bara"].data.attributes["besar"]
u = np.empty(len(b.data), "f4")
b.data.foreach_get("value", u)
acak = np.random.default_rng(5).random(len(u))
u = np.where(acak < .55, 0, u * np.interp(acak, (.55, .97, 1.), (.26, .46, .62)))
b.data.foreach_set("value", u.astype("f4"))
print("BARA tersisa", int((u > 0).sum()), "dari", len(u))

# ---------------------------------------------------------------- langit pembuka: kontras kembali, logo menyatu dengan awan
W = s.world.node_tree
N_, l = W.nodes, W.links
c = N_["Mix.017"]
masuk = next(i for i in c.inputs if i.is_linked and i.links[0].from_node.name == "Mix.016")
asal = masuk.links[0].from_socket
g, h = N_.new("ShaderNodeGamma"), N_.new("ShaderNodeHueSaturation")
g.name, h.name = "Final | Kontras langit", "Final | Warna langit"
g.inputs["Gamma"].default_value = 1.42
h.inputs["Saturation"].default_value, h.inputs["Value"].default_value = 1.12, .80
l.new(asal, g.inputs[0])
l.new(g.outputs[0], h.inputs["Color"])
l.new(h.outputs[0], masuk)
op = N_["KIC_HOK_CoreOp"]
tujuan = [k.to_socket for k in op.outputs[0].links]
awan, kali = N_.new("ShaderNodeMapRange"), N_.new("ShaderNodeMath")
awan.inputs["From Min"].default_value, awan.inputs["From Max"].default_value, awan.inputs["To Min"].default_value, awan.inputs["To Max"].default_value = .36, .62, .95, .22
kali.operation = "MULTIPLY"
l.new(N_["Math.020"].outputs[0], awan.inputs["Value"])
l.new(op.outputs[0], kali.inputs[0])
l.new(awan.outputs[0], kali.inputs[1])
for k in tujuan:
    l.new(kali.outputs[0], k)


def redup(nama, k):
    o = bpy.data.objects[nama].data
    K = [f for f in kurva(o) if f.data_path == "energy"]
    for f in K:
        for q in f.keyframe_points:
            q.co.y *= k
        f.update()
    o.energy *= k


redup("Awan | Ambien", .55)
redup("Awan | Nada bulu", .62)
redup("Awan | Tepi", 1.15)

# ---------------------------------------------------------------- bulu: serat sedikit lebih tegas, kilau tidak seperti plastik
for m in bpy.data.materials:
    if m.name.startswith("bulu garuda") and m.node_tree:
        for n in m.node_tree.nodes:
            if n.bl_idname == "ShaderNodeBsdfPrincipled":
                n.inputs["Specular IOR Level"].default_value = .28
                n.inputs["Sheen Weight"].default_value = .18
                n.inputs["Sheen Roughness"].default_value = .45

# ---------------------------------------------------------------- setelan render film
c = s.cycles
c.samples, c.adaptive_threshold, c.use_denoising = 96, .02, True
c.denoiser, c.denoising_input_passes, c.denoising_prefilter = "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL", "ACCURATE"
c.sample_clamp_indirect = 6.
s.render.use_motion_blur, s.render.motion_blur_shutter = True, .5
s.render.use_persistent_data = True
bpy.ops.wm.save_as_mainfile(filepath=keluar, compress=True, copy=True)
print("DISIMPAN", keluar)
