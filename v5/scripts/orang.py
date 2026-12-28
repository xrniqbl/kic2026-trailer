"""Penonton versi 5: delapan orang berbeda (badan, kulit, rambut, baju) masing-masing dengan tiga gerakan.

Tiap gabungan orang + gerakan disimpan sebagai satu koleksi di v5/orang.blend, lalu ditaburkan sebagai instance.
Pakai: blender -b --python v5/scripts/orang.py -- <folder_proyek> [gambar uji]
"""
import glob
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "v3", "scripts")]
import bpy
from mathutils import Matrix, Vector as V

import hands as HANDS
import hero_base as HB
import motion as MO

BEAT, LONG = 9, 144          # 16 ketukan, lalu berulang
WHO = [  # laki-laki?, otot, berat, tinggi, baju, sepatu, rambut, kulit, warna baju (None = asli)
    (1, .55, .50, .55, "male_casualsuit04", "shoes05", "short04", "young_asian_male", (.05, .09, .30)),
    (0, .45, .45, .48, "female_casualsuit01", "shoes02", "long01", "young_asian_female", None),
    (1, .50, .72, .50, "male_casualsuit05", "shoes01", "short01", "young_asian_male", None),
    (0, .45, .50, .42, "female_casualsuit02", "shoes05", "ponytail01", "young_asian_female", None),
    (1, .62, .45, .66, "male_casualsuit02", "shoes06", "short02", "young_caucasian_male2", (.30, .04, .05)),
    (1, .48, .40, .58, "male_casualsuit03", "shoes04", "short03", "young_asian_male", None),
    (0, .50, .60, .50, "female_casualsuit01", "shoes06", "bob01", "young_asian_female", (.16, .05, .28)),
    (1, .52, .58, .45, "male_casualsuit06", "shoes02", "short04", "young_asian_male", (.04, .04, .05)),
]
# gerak: (nama, bentuk tangan). Badan dan kaki dari rekaman orang berdiri (CMU 77_02), lengan diatur di pose_clip.
MOVES = (("sorak", "lepas"), ("tinju", "kepal"), ("ponsel", "grip"), ("santai", "lepas"), ("dua_tinju", "kepal"), ("tepuk", "lepas"),
         ("lambai", "lepas"), ("tinju", "kepal"), ("tepuk_atas", "lepas"), ("sorak", "lepas"), ("santai", "lepas"))
EACH = 4                     # gerak berbeda per orang
HANDS.SHAPES["kepal"] = ({2: (68, 88, 48), 3: (72, 92, 50), 4: (76, 92, 50), 5: (78, 90, 48)}, (26, 34, 40), .95)
HANDS.SHAPES["lepas"] = ({2: (6, 12, 7), 3: (8, 14, 8), 4: (11, 17, 10), 5: (15, 21, 12)}, (0, 6, 8), .55)
HANDS.SHAPES["relaxed"] = ({2: (12, 20, 12), 3: (16, 25, 15), 4: (20, 29, 17), 5: (24, 32, 19)}, (4, 8, 10), .80)
BODY = {}                    # bentuk tangan -> badan orang yang sedang dibuat


def file(kind, name, ext):
    return glob.glob(f"{ROOT}/v5/dl/orang/{kind}/{name}/*{ext}")[0]


def small(img, size=1024):
    if max(img.size) > size:
        k = size / max(img.size)
        img.scale(max(1, int(img.size[0] * k)), max(1, int(img.size[1] * k)))
    img.pack()


def ke_dalam(o, baju, celah=.006, dekat=.022):
    """Titik badan atau sepatu yang menempel atau keluar dari baju ditarik sedikit ke dalam, supaya tidak menembus saat bergerak."""
    from mathutils.bvhtree import BVHTree
    T = BVHTree.FromPolygons([baju.matrix_world @ v.co for v in baju.data.vertices], [tuple(f.vertices) for f in baju.data.polygons])
    m, n = o.matrix_world, 0
    arah, balik = m.to_3x3().normalized(), m.inverted()
    for v in o.data.vertices:
        p = m @ v.co
        c, k, _, _ = T.find_nearest(p, dekat)
        if c is None:
            continue
        if k.dot(arah @ v.normal) < 0:
            k = -k
        x = (p - c).dot(k) + celah
        if x > 0:
            v.co = balik @ (p - k * x)
            n += 1
    o.data.update()
    return n


def helai(o, i, n=9000):
    """Ribuan helai rambut tipis di atas topi rambut o, mengalir dari ubun-ubun ke bawah. Tanpa ini kepala terlihat licin seperti botak."""
    import numpy as np
    me, r = o.data, np.random.default_rng(i)
    img = next(k.image for k in me.materials[0].node_tree.nodes if k.type == "TEX_IMAGE" and k.image)
    w, h = img.size
    A = np.array(img.pixels[:], "f4").reshape(h, w, 4)
    uv = me.uv_layers.active.data
    me.calc_loop_triangles()
    T = [(t.vertices[:], t.loops[:]) for t in me.loop_triangles]
    P = np.array([v.co[:] for v in me.vertices])
    a, b, c = (P[[t[0][k] for t in T]] for k in range(3))
    luas = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    pusat, atas = P.mean(0), P[:, 2].max()
    ubun = np.array([pusat[0], pusat[1] + .02, atas])
    gaya = WHO[i][6]
    panjang = .060 if gaya in ("long01", "bob01") else .030 if gaya == "ponytail01" else .046
    angkat = .4 if gaya in ("long01", "ponytail01") else 1.
    V_, F_, C_, asal = [], [], [], []
    for j in r.choice(len(T), n, p=luas / luas.sum()):
        k = r.dirichlet((1, 1, 1))
        u = sum(k[q] * np.array(uv[T[j][1][q]].uv[:]) for q in range(3))
        px = A[int(u[1] % 1 * (h - 1)), int(u[0] % 1 * (w - 1))]
        if px[3] < .5:
            continue
        p = k[0] * a[j] + k[1] * b[j] + k[2] * c[j]
        m = np.cross(b[j] - a[j], c[j] - a[j])
        m /= np.linalg.norm(m) + 1e-9
        if m @ (p - pusat) < 0:
            m = -m
        d = np.array([0, 0, -.8]) + (p - ubun) / (np.linalg.norm(p - ubun) + .02) + r.normal(0, .13, 3)
        if gaya == "ponytail01" and p[2] > atas - .16:              # ditarik ke ikatan di belakang kepala
            d = np.array([0, .10, atas - .07]) + [pusat[0], pusat[1], 0] - p + r.normal(0, .012, 3)
        d -= m * (d @ m)
        d /= np.linalg.norm(d) + 1e-9
        s, L, tebal = np.cross(d, m), panjang * r.uniform(.55, 1.25), r.uniform(.0007, .0013)
        naik, q0 = r.uniform(.005, .019) * angkat, len(V_)
        for q in range(4):
            t = q / 3
            x = p - m * .002 + d * L * t + m * naik * np.sin(np.pi * min(1, t * .8 + .2)) + np.array([0, 0, -.25 * L * t * t])
            e = s * tebal * (1 - .85 * t)
            V_ += [x - e, x + e]
        F_ += [(q0 + 2 * q, q0 + 2 * q + 1, q0 + 2 * q + 3, q0 + 2 * q + 2) for q in range(3)]
        C_ += [r.uniform(.55, 1.5)] * 8
        asal += [T[j][0][int(np.argmax(k))]] * 8
    g = bpy.data.meshes.new(f"helai{i}")
    g.from_pydata([tuple(x) for x in V_], [], F_)
    g.polygons.foreach_set("use_smooth", [True] * len(F_))
    g.attributes.new("terang", "FLOAT", "POINT").data.foreach_set("value", C_)
    x = o.copy()
    x.data, x.name = g, f"helai{i}"
    while x.vertex_groups:
        x.vertex_groups.remove(x.vertex_groups[0])
    G = {q.index: x.vertex_groups.new(name=q.name) for q in o.vertex_groups}
    for k, v in enumerate(asal):
        for e in me.vertices[v].groups:
            if e.weight > .01:
                G[e.group].add([k], e.weight, "REPLACE")
    warna = np.clip(A[A[..., 3] > .6][:, :3].mean(0) ** 2.2 * .9, .0035, .045)
    m = bpy.data.materials.new(f"helai{i}")
    nt, l = m.node_tree.nodes, m.node_tree.links
    f, t, bs = nt.new("ShaderNodeVectorMath"), nt.new("ShaderNodeAttribute"), nt["Principled BSDF"]
    f.operation, f.inputs[0].default_value, t.attribute_name = "SCALE", tuple(warna), "terang"
    l.new(t.outputs["Fac"], f.inputs["Scale"])
    l.new(f.outputs[0], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value, bs.inputs["Specular IOR Level"].default_value = .50, .22
    g.materials.append(m)
    bpy.context.collection.objects.link(x)
    b = next(k for k in me.materials[0].node_tree.nodes if k.type == "BSDF_PRINCIPLED")      # topi rambut di bawahnya digelapkan
    q = b.inputs["Base Color"]
    hs = me.materials[0].node_tree.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Value"].default_value = .42
    if q.links:
        me.materials[0].node_tree.links.new(q.links[0].from_socket, hs.inputs["Color"])
        me.materials[0].node_tree.links.new(hs.outputs[0], q)
    return x


def person(i):
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    male, muscle, weight, height, suit, shoes, hair, skin, tint = WHO[i]
    info = TargetService.get_default_macro_info_dict()
    info.update(gender=float(male), age=.5, muscle=muscle, weight=weight, height=height, proportions=.6)
    info["race"] = dict(asian=.9, caucasian=.1, african=0.)
    if not male:
        info.update(cupsize=.4, firmness=.5)
    body = HumanService.create_human(macro_detail_dict=info)
    rig = HumanService.add_builtin_rig(body, "cmu_mb")
    A = f"{ROOT}/v3/dl/mhassets/x"
    parts = [body]
    for kind, f in (("Clothes", file("clothes", suit, ".mhclo")), ("Clothes", file("clothes", shoes, ".mhclo")), ("Hair", file("hair", hair, ".mhclo")),
                    ("Eyes", f"{A}/eyes/high-poly/high-poly.mhclo"), ("Eyebrows", f"{A}/eyebrows/eyebrow001/eyebrow001.mhclo")):
        parts.append(HumanService.add_mhclo_asset(f, body, asset_type=kind, subdiv_levels=0, material_type="MAKESKIN"))
    TargetService.bake_targets(body)
    made = HANDS.curl(body, f"{ROOT}/v3/blender_user/extensions/user_default/mpfb/data")
    axes = {k: (v[0].copy(), v[1].copy()) for k, v in HANDS.AXES.items()}
    m = bpy.data.materials.new(f"kulit{i}")
    n, l = m.node_tree.nodes, m.node_tree.links
    t = n.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(file("skins", skin, "diffuse*.png"), check_existing=True)
    h = n.new("ShaderNodeHueSaturation")
    h.inputs["Value"].default_value = .62 + .20 * random.Random(i).random()
    l.new(t.outputs[0], h.inputs["Color"])
    l.new(h.outputs[0], n["Principled BSDF"].inputs["Base Color"])
    n["Principled BSDF"].inputs["Roughness"].default_value = .55
    body.data.materials.clear()
    body.data.materials.append(m)
    dye = f"{ROOT}/v5/aset/baju/{i}.png"
    if os.path.exists(dye):       # tekstur baju yang sudah diwarnai ulang oleh baju.py
        for m in parts[1].data.materials:
            for k in m.node_tree.nodes:
                if k.type == "TEX_IMAGE" and k.image and "diffuse" in k.image.filepath.lower():
                    k.image = bpy.data.images.load(dye, check_existing=True)
    import numpy as np
    base = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", base)
    BODY.clear()
    for k in ("kepal", "lepas", "grip"):
        b = body.copy()
        b.data = body.data.copy()
        b.data.vertices.foreach_set("co", made[k + "_L"].ravel() + made[k + "_R"].ravel() - base)
        bpy.context.collection.objects.link(b)
        BODY[k] = b
    for o in (*parts, *BODY.values()):           # bekukan bagian yang tertutup baju, lalu ringankan
        o.name = f"o{i}_{o.name}"
        for d in [d for d in o.modifiers if d.type != "ARMATURE"]:
            with bpy.context.temp_override(object=o, active_object=o):
                try:
                    bpy.ops.object.modifier_apply(modifier=d.name)
                except RuntimeError:
                    o.modifiers.remove(d)
    print("RAPAT BAJU", i, [ke_dalam(o, parts[1]) for o in (body, *BODY.values(), parts[2])], flush=True)
    parts.append(helai(parts[3], i))
    for b in (body, *BODY.values()):             # tangan tidak ikut disederhanakan
        hand = {q.index for q in b.vertex_groups if "Hand" in q.name or "Finger" in q.name or "Thumb" in q.name}
        w = [1 - min(1, sum(e.weight for e in v.groups if e.group in hand)) for v in b.data.vertices]
        g = b.vertex_groups.new(name="kecuali_tangan")
        for k, x in enumerate(w):
            g.add([k], x, "REPLACE")
        d = b.modifiers.new("ringan", "DECIMATE")
        d.ratio, d.vertex_group, d.vertex_group_factor = .5, "kecuali_tangan", 4
        with bpy.context.temp_override(object=b, active_object=b):
            bpy.ops.object.modifier_apply(modifier="ringan")
    for o in (*parts, *BODY.values()):
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    return rig, parts, axes


def wave(f, r, n=3):
    """Gerak acak halus yang ujungnya menyatu setelah LONG frame. r = daftar fase."""
    return sum(math.sin(2 * math.pi * (k + 1) * f / LONG + r[k]) / (k + 1) for k in range(n)) / 1.6


def pump(u):
    """Satu ayunan ke atas: naik cepat, menahan sebentar, turun lebih pelan."""
    u %= 1
    return MO.reach_curve(u, 0, .34) if u < .46 else 1 - MO.reach_curve(u, .46, 1)


def pose_clip(rig, move, seed, axes):
    name, r = move[0], random.Random(seed)
    sk = MO.Skel(rig)
    n = HB.retarget(rig, f"{ROOT}/v3/dl/mocap2/77_02.bvh", first=5, heading="face")
    src = MO.grab(rig, n)
    lead, speed = 22, r.uniform(.84, 1.0)
    late, power = r.uniform(0, 1), r.uniform(.82, 1.0)
    ph = [[r.uniform(0, 6.28) for _ in range(4)] for _ in range(6)]
    reach = {s: (sk.head[s + "ForeArm"] - sk.head[s + "Arm"]).length + (sk.head[s + "Hand"] - sk.head[s + "ForeArm"]).length for s in ("Left", "Right")}
    main = r.choice(("Left", "Right", "Right"))           # tangan yang dipakai saat hanya satu yang bergerak

    def take(x):
        i, w = min(n - 2, int(x)), min(1, x - int(x))
        a, b = src[i], src[i + 1]
        return {m: a[0][m].slerp(b[0][m] if a[0][m].dot(b[0][m]) >= 0 else -b[0][m], w) for m in a[0]}, a[1].lerp(b[1], w)

    def hang(s, sx, f, k):
        """Lengan menggantung santai, telapak menghadap paha."""
        a = .10 + .05 * wave(f, ph[k])
        d = V((sx * (.17 + .02 * wave(f, ph[k + 1])), -math.sin(a), -math.cos(a)))
        return d.normalized() * reach[s] * .95, V((-sx, .25, 0)), V((sx * .30, 1, -.1)), 0.

    def target(s, sx, f):
        """Letak pergelangan dari bahu, arah telapak, arah siku, dan seberapa bahu terangkat."""
        L, c = reach[s], f / LONG
        off = 0 if s == main else .07                     # dua tangan tidak pernah tepat bersamaan
        if name in ("tinju", "dua_tinju"):
            if name == "tinju" and s != main:
                return hang(s, sx, f, 2)
            amp = power * (.80 + .20 * wave(f, ph[0]))
            u = pump(8 * c + late - off) * amp
            lo, hi = V((sx * .30, -.42, .46)).normalized() * L * .60, V((sx * .16, -.20, 1)).normalized() * L * .965
            return lo.lerp(hi, u) + V((sx * .03 * wave(f, ph[1]), 0, 0)), V((sx * -.35, -1, 0)), V((sx * .75, -.10, -.75)), u
        if name == "sorak":
            u = .72 + .20 * pump(4 * c + late - off) * power + .08 * wave(f, ph[0])
            d = V((sx * (.36 + .10 * wave(f, ph[1 if sx > 0 else 2])), -.20, 1)).normalized()
            return d * L * (.70 + .27 * min(1, u)), V((-sx * .15, -1, .05)), V((sx * .85, .05, -.55)), .85
        if name == "lambai":
            if s != main:
                return hang(s, sx, f, 2)
            a = .34 * math.sin(2 * math.pi * (6 * c + late)) * (.75 + .25 * wave(f, ph[0]))
            return V((sx * .12 + a, -.20, 1)).normalized() * L * .90, V((0, -1, .05)), V((sx * .85, .05, -.55)), .85
        if name == "tepuk_atas":
            gap = .03 + .20 * abs(math.sin(math.pi * (8 * c + late))) ** .8
            up = V((0, -.10, .40 + .02 * wave(f, ph[0])))
            return None, V((-sx, -.10, 0)), V((sx * .9, -.10, -.4)), .85, V((sx * gap, 0, 0)) + up
        if name == "tepuk":
            gap = .022 + (.13 * power) * abs(math.sin(math.pi * (8 * c + late))) ** .8
            return None, V((-sx, -.12, .05)), V((sx * .55, .30, -1)), 0., V((sx * gap, -.27, -.11 - sx * .018)) + V((.012 * wave(f, ph[0]), 0, .02 * wave(f, ph[1])))
        if name == "ponsel":
            return None, V((-sx * .6, .8, 0)), V((sx * .6, .2, -1)), 0., V((sx * .088, -.34, .10 + .008 * wave(f, ph[0])))
        return hang(s, sx, f, 2 if s == main else 3)
    P, lemas = [], {}
    for f in range(-20, LONG):                            # 20 frame awal hanya untuk menenangkan pergelangan, lalu dibuang
        q, l = take((f + lead) * speed)
        w = MO.ss((f - (LONG - lead)) / lead)
        if w > 0:                                         # ujung dilebur ke bagian sebelum awal, jadi putarannya tidak terlihat
            q2, l2 = take((f - (LONG - lead)) * speed)
            q, l = {m: q[m].slerp(q2[m] if q[m].dot(q2[m]) >= 0 else -q2[m], w) for m in q}, l.lerp(l2, w)
        for m in q:                                       # bentuk jari sudah ada di mesh; bahu diatur sendiri
            if any(k in m for k in ("Finger", "Thumb", "Shoulder")):
                q[m].identity()
        p = (q, l)
        beat = .5 - .5 * math.cos(2 * math.pi * (16 * f / LONG + late * 2))
        bob = {"santai": .004, "ponsel": .006}.get(name, .026) * power * beat
        ankles = {s: sk.fk(p)[1][s + "Foot"].copy() for s in ("Left", "Right")}
        p = (p[0], p[1] + sk.rest["Hips"].inverted() @ V((.012 * wave(f, ph[4], 2), 0, -bob)))
        sk.fk(p, {"Spine": MO.rot("X", 1.5 + 2 * beat * (name not in ("santai", "ponsel"))), "Spine1": MO.rot("Z", 3 * wave(f, ph[5], 2))})
        MO.gaze(sk, p, 6 * wave(f, ph[3], 2), -6 + 2.5 * beat, .75)
        for s in ("Left", "Right"):
            sk.leg(p, s, ankles[s])
        T = {s: target(s, sx, f) for s, sx in (("Left", 1), ("Right", -1))}
        sk.fk(p, {s + "Shoulder": MO.rot("Y", -sx * 16 * T[s][3]) for s, sx in (("Left", 1), ("Right", -1))})      # tulang selangka ikut naik
        H = sk.fk(p)[1]
        HANDS.AXES.update(axes)
        for s, sx in (("Left", 1), ("Right", -1)):
            t = T[s]
            wrist = H[s + "Arm"] + t[0] if t[0] is not None else H["Neck"] + t[4]
            if name == "tepuk":
                tip = V((-sx * .16, -.62, .76))
            elif name == "ponsel":
                tip = V((-sx * .50, -.30, .80))
            else:                                         # pergelangan segaris dengan lengan bawah
                sk.arm(p, s, wrist, HANDS.orient(s, sk.rest[s + "Hand"], (wrist - H[s + "Arm"]).normalized(), t[1]), t[2])
                h = sk.fk(p)[1]
                tip = (h[s + "Hand"] - h[s + "ForeArm"]).normalized()
                if name == "tepuk_atas":
                    tip = (tip + V((0, 0, .8))).normalized()
                lemas[s] = lemas.get(s, tip).lerp(tip, .34).normalized()      # telapak menyusul lengan bawah, tidak kaku segaris
                tip = (tip + (lemas[s] - tip) * .85 + V((.05 * wave(f, ph[1]), .04 * wave(f, ph[2]), 0))).normalized()
            sk.arm(p, s, wrist, HANDS.orient(s, sk.rest[s + "Hand"], tip, t[1]), t[2])
        if f >= 0:
            P.append(p)
    P = MO.smooth(P, lambda m: .9)
    rig.animation_data_clear()
    last = {}
    for f, (q, l) in enumerate(P):
        for pb in rig.pose.bones:
            v = q[pb.name].copy()
            if pb.name in last and last[pb.name].dot(v) < 0:
                v.negate()
            last[pb.name] = v
            pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", v
            pb.keyframe_insert("rotation_quaternion", frame=f + 1)
        rig.pose.bones["Hips"].location = l
        rig.pose.bones["Hips"].keyframe_insert("location", frame=f + 1)
    bpy.context.scene.frame_set(1)
    h = (rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation
    low = min(sk.fk(P[f])[1][s + "ToeBase"].z for f in range(0, LONG, 6) for s in ("Left", "Right"))
    return V((h.x, h.y, low - .02))


def phone(rig, col):
    """Ponsel menyala di antara kedua tangan."""
    m, badan = bpy.data.materials.get("layar"), bpy.data.materials.get("badan ponsel")
    if not m:
        m, badan = bpy.data.materials.new("layar"), bpy.data.materials.new("badan ponsel")
        b, t = m.node_tree.nodes["Principled BSDF"], m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(f"{ROOT}/v5/aset/layar_ponsel.jpg", check_existing=True)
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.01, .01, .01, 1), .15
        m.node_tree.links.new(t.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 1.1
        b = badan.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.012, .012, .014, 1), .25
    me = bpy.data.meshes.new("ponsel")
    w, h, d = .078, .038, .004                             # layar menghadap pemegangnya (+Y), kamera ada di belakang penonton
    v = [(x, y, z) for y in (-d, d) for x, z in ((-w, -h), (w, -h), (w, h), (-w, h))]
    a, c = w - .004, h - .003
    v += [(x, d + .0004, z) for x, z in ((a, -c), (-a, -c), (-a, c), (a, c))]
    me.from_pydata(v, [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (8, 9, 10, 11)])
    me.materials.append(badan)
    me.materials.append(m)
    me.polygons[6].material_index = 1
    uv = me.uv_layers.new(name="uv")
    for k, x in zip(me.polygons[6].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[k].uv = x
    o = bpy.data.objects.new("ponsel", me)
    col.objects.link(o)
    for f in range(1, LONG + 1, 3):
        bpy.context.scene.frame_set(f)
        a, b = (rig.matrix_world @ rig.pose.bones[s + "HandFinger1"].head for s in ("Left", "Right"))
        o.location = (a + b) / 2 + V((0, -.02, .02))
        o.keyframe_insert("location", frame=f)
    return o


def main():
    global ROOT
    v = sys.argv[sys.argv.index("--") + 1:]
    ROOT = v[0]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    sc.render.fps = 24
    keep = []
    for i in range(len(WHO)):
        rig, parts, axes = person(i)
        for j in range(EACH):
            move = MOVES[(i * EACH + j + i // 3) % len(MOVES)]
            r2 = rig.copy()                              # rangka dan gerak sendiri; mesh dipakai bersama
            r2.data = rig.data
            r2.animation_data_clear()
            P2 = []
            for o in (BODY[move[1]], *parts[1:]):
                c = o.copy()
                c.parent = r2
                for m in c.modifiers:
                    if m.type == "ARMATURE":
                        m.object = r2
                P2.append(c)
            col = bpy.data.collections.new(f"org_{i}{j}_{move[0]}")
            sc.collection.children.link(col)
            for o in (r2, *P2):
                col.objects.link(o)
            bpy.context.view_layer.update()
            off = pose_clip(r2, move, i * 10 + j, axes)
            if move[0] == "ponsel":
                phone(r2, col)
            col.instance_offset = off
            keep.append(col)
        for o in (rig, *parts, *BODY.values()):
            bpy.data.objects.remove(o)
        print("ORANG", i, WHO[i][4], [c.name for c in keep[-EACH:]], flush=True)
    for img in bpy.data.images:
        if img.source == "FILE" and img.size[0]:
            small(img)
    if len(v) > 1:
        show(keep, v[1])
    bpy.data.libraries.write(ROOT + "/v5/orang.blend", set(keep), fake_user=True, compress=True)
    print("DONE", len(keep))


def show(keep, out):
    """Barisan uji: tiga gerakan per orang, dua saat berbeda."""
    s = bpy.context.scene
    lay = bpy.context.view_layer.layer_collection
    for k, c in enumerate(keep):
        lay.children[c.name].exclude = True
        o = bpy.data.objects.new("i", None)
        o.instance_type, o.instance_collection = "COLLECTION", c
        s.collection.objects.link(o)
        o.location = ((k % 11 - 5) * 1.05, 2.4 * (k // 11), .75 * (k // 11))
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 16
    s.render.resolution_x, s.render.resolution_y = 1920, 1080
    s.view_settings.view_transform = "AgX"
    w = s.world or bpy.data.worlds.new("w")
    s.world = w
    w.node_tree.nodes["Background"].inputs[0].default_value = (.35, .38, .45, 1)
    L = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN"))
    L.data.energy, L.rotation_euler = 2.5, (.8, .2, -.5)
    s.collection.objects.link(L)
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(c)
    s.camera, c.data.lens = c, 40
    c.location = (0, -10.6, 2.3)
    c.rotation_euler = (V((0, 0, 1.2)) - c.location).to_track_quat("-Z", "Y").to_euler()
    s.render.image_settings.file_format = "JPEG"
    for f in (12, 60, 110):
        s.frame_set(f)
        s.render.filepath = f"{out}_{f}.jpg"
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
