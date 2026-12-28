"""Kepala Kongming versi 5, dimodelkan sendiri: wajah muda, mata biru, alis ungu, rambut biru berjuntai.

Badan dasarnya MakeHuman (CC0). Gambar rujukan hanya dilihat, tidak dipakai sebagai tekstur.
Uji: blender -b --python v5/scripts/kongming_kepala.py -- <folder_proyek> <awalan_keluaran>
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "v3", "scripts")]
import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import hands
import man

BOTH = lambda name, w: {f"{name.replace('#', s)}": w for s in "lr"}
FACE = {"head/head-oval": .35, "head/head-invertedtriangular": .30, "head/head-age-decr": .25, "head/head-fat-decr": .25,
        "chin/chin-width-decr": .35, "chin/chin-triangle": .25, "chin/chin-height-decr": .10, "chin/chin-bones-decr": .15,
        "nose/nose-scale-horiz-decr": .40, "nose/nose-point-width-decr": .35, "nose/nose-nostrils-width-decr": .35, "nose/nose-hump-decr": .15,
        "nose/nose-volume-decr": .25, "mouth/mouth-scale-horiz-decr": .22, "mouth/mouth-cupidsbow-incr": .25, "mouth/mouth-lowerlip-volume-incr": .15,
        "neck/neck-scale-vert-incr": .30, **BOTH("eyes/#-eye-scale-incr", .22), **BOTH("eyes/#-eye-height2-decr", .30), **BOTH("eyes/#-eye-height1-decr", .20), **BOTH("eyes/#-eye-height3-decr", .15), **BOTH("eyes/#-eye-corner2-up", .35),
        **BOTH("eyes/#-eye-epicanthus-out", .30), **BOTH("cheek/#-cheek-bones-incr", .15), **BOTH("cheek/#-cheek-volume-decr", .30)}


REST_LID = .26


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def tint(m, color, rough=.6):
    """Warnai bahan alis atau bulu mata tanpa menghilangkan alfa teksturnya."""
    for q in m.node_tree.nodes:
        if q.type == "BSDF_PRINCIPLED":
            for l in list(q.inputs["Base Color"].links):
                m.node_tree.links.remove(l)
            q.inputs["Base Color"].default_value, q.inputs["Roughness"].default_value = (*color, 1), rough


def eyeballs(old):
    """Bola mata baru: putih mata, iris biru berserat, pupil, selaput bening. Letak dan ukurannya dari mata MakeHuman."""
    P = np.array([v.co[:] for v in old.data.vertices])
    mid = (P[:, 0].min() + P[:, 0].max()) / 2
    m = bpy.data.materials.new("km_mata")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    a, r, w, g, mx = (n.new("ShaderNode" + k) for k in ("Attribute", "ValToRGB", "TexNoise", "ValToRGB", "Mix"))
    a.attribute_name = "arah"                       # x,y = sudut di muka mata, z = jarak dari tengah iris
    s = n.new("ShaderNodeSeparateXYZ")
    l.new(a.outputs["Vector"], s.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0, (.001, .001, .003, 1), 1, (.70, .68, .68, 1)
    for p, c in ((.155, (.001, .002, .006)), (.185, (.015, .15, .50)), (.30, (.008, .09, .38)), (.40, (.004, .035, .20)), (.435, (.004, .012, .05)), (.475, (.66, .64, .64))):
        e.new(p).color = (*c, 1)
    w.inputs["Scale"].default_value, w.inputs["Detail"].default_value = 9, 5
    l.new(a.outputs["Vector"], w.inputs["Vector"])
    g.color_ramp.elements[0].position, g.color_ramp.elements[1].position = .35, .68
    g.color_ramp.elements[0].color, g.color_ramp.elements[1].color = (.55, .55, .55, 1), (1.5, 1.5, 1.5, 1)
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[0].default_value = .8
    l.new(s.outputs["Z"], r.inputs[0])
    l.new(w.outputs[0], g.inputs[0])
    l.new(r.outputs[0], mx.inputs[6])
    l.new(g.outputs[0], mx.inputs[7])
    l.new(mx.outputs[2], b.inputs["Base Color"])
    l.new(mx.outputs[2], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value, b.inputs["Roughness"].default_value = .03, .06
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 1, .02
    out = []
    for sx in (-1, 1):
        q = P[(P[:, 0] - mid) * sx > 0]
        lo, hi = q.min(0), q.max(0)
        c, rad = V((lo + hi) / 2), float((hi[0] - lo[0]) / 2) * .985
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=rad, location=(0, 0, 0))
        o = bpy.context.object
        o.name = "km_mata"
        at = o.data.attributes.new("arah", "FLOAT_VECTOR", "POINT")
        for v, d in zip(o.data.vertices, at.data):
            ang = math.acos(max(-1, min(1, -v.co.y / rad)))
            t = math.atan2(v.co.z, v.co.x)
            d.vector = (math.cos(t) * 1.6, math.sin(t) * 1.6, ang / (math.pi / 2) * 1.16)
            v.co = v.co + c
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.data.materials.append(m)
        o.vertex_groups.new(name="Head").add(range(len(o.data.vertices)), 1, "REPLACE")
        out.append(o)
    return out


def hair_material():
    m = bpy.data.materials.new("km_rambut")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    a, r = n.new("ShaderNodeAttribute"), n.new("ShaderNodeValToRGB")
    a.attribute_name = "tone"
    e = r.color_ramp.elements
    e[0].color, e[1].color = (.006, .015, .034, 1), (.075, .150, .290, 1)
    e.new(.5).color = (.022, .052, .108, 1)
    l.new(a.outputs["Fac"], r.inputs[0])
    l.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .40, .35
    b.inputs["Anisotropic"].default_value = .6
    return m


def hair(body, cap, clumps=330, each=46, seed=7):
    """Juntai runcing: tiap juntai punya garis pemandu dan puluhan helai yang bertemu di ujung."""
    r = random.Random(seed)
    tree = BVHTree.FromPolygons([v.co.copy() for v in body.data.vertices], [tuple(p.vertices) for p in body.data.polygons])
    C = np.array([v.co[:] for v in cap.data.vertices])
    lo, hi = C.min(0), C.max(0)
    mid = V((lo + hi) / 2)
    top, front, back = float(hi[2]), float(lo[1]), float(hi[1])
    polys = [p for p in cap.data.polygons if p.area > 1e-7]
    cum = np.cumsum([p.area for p in polys])
    part = mid.x - .020                             # belahan di kanan kepala tokoh
    crown = V((part + .004, mid.y + .018, top))
    brow = top - .108                               # kira-kira setinggi alis

    def root():
        p = polys[int(np.searchsorted(cum, r.random() * cum[-1]))]
        w = [r.random() + 1e-4 for _ in p.vertices]
        c = sum((cap.data.vertices[i].co * k for i, k in zip(p.vertices, w)), V()) / sum(w)
        q, nn, _, _ = tree.find_nearest(c)
        return q, nn

    def guide(q, nn, length, vol, flick, jit, floor):
        fr = ss((mid.y + .010 - q.y) / (mid.y - front))
        bk = ss((q.y - mid.y) / (back - mid.y))
        sd = ss(abs(q.x - mid.x), .035, .070)
        fr *= 1 - .85 * sd
        sx = 1 if q.x > part else -1
        away = q - crown
        away = V((away.x, away.y, 0))
        away = away.normalized() if away.length > 1e-3 else V((sx, 0, 0))
        bang = V((.50, -.78, -.45)) if sx > 0 else V((-.55, -.55, -.75))      # poni tersapu ke kiri tokoh
        comb = away * (1 - fr) + bang * fr + V((0, .10 * bk + .22 * sd * (1 - fr), -1.3 * max(sd, bk)))
        comb = (comb + jit).normalized()
        v, p, pts, n = (nn * (.12 + vol * 9) + comb).normalized(), q - nn * .002, [], 16
        st = length / n
        for k in range(n + 1):
            t = k / n
            pts.append(p.copy())
            c, cn, _, _ = tree.find_nearest(p)
            pull = V((0, 0, -1)) * (.10 + .42 * t) + comb * .20 + cn * flick * .55 * ss(t, .62, 1)
            v = (v + pull * (st / .009) * .62).normalized()
            p = p + v * st
            c, cn, _, _ = tree.find_nearest(p)
            gap = .004 + vol * math.sin(math.pi * min(1, .18 + .62 * t))
            d = (p - c).dot(cn)
            if d < gap:
                p = c + cn * gap
            else:                                   # helai tidak boleh lepas jauh dari bentuk kepala
                far = gap + .003 + .016 * flick * ss(t, .6, 1)
                if d > far:
                    p -= cn * (d - far) * .85
            if p.z < floor and k > 5:
                pts.append(p.copy())
                break
        return pts

    G, tries = [], 0
    while len(G) < clumps and tries < clumps * 30:
        tries += 1
        q, nn = root()
        if any((q - g[0]).length < .0065 for g in G):
            continue
        fr, sd = ss((mid.y + .010 - q.y) / (mid.y - front)), ss(abs(q.x - mid.x), .035, .070)
        hi_ = ss(q.z, top - .11, top - .03)
        length = (.052 + .062 * hi_ + .062 * fr * (1 - sd)) * r.uniform(.82, 1.18)
        floor = -9.
        if fr > .35 and abs(q.x - mid.x) < .062:      # poni berhenti di sekitar alis, beberapa juntai lebih panjang
            floor = brow + r.uniform(-.004, .020) - (.022 if r.random() < .10 else 0)
        vol = (.004 + .011 * hi_) * r.uniform(.6, 1.25)
        flick = r.uniform(.15, .55) + (.55 * r.random() if sd > .5 or q.y > mid.y + .03 else 0)
        G.append((q, guide(q, nn, length, vol, flick, V([r.gauss(0, .13) for _ in range(3)]), floor), r.uniform(.0050, .0085), nn))
    for k in range(4):                              # jambul kecil yang berdiri di ubun-ubun
        q, nn, _, _ = tree.find_nearest(crown + V((.004 * k - .006, .003 * k, 0)))
        P, d = [], V((.10 + .12 * k, .10, 1)).normalized()
        for j in range(17):
            t = j / 16
            P.append(q + d * (.058 - .009 * k) * t + V((.035 * t * t * (1 + .4 * k), .006 * t, -.012 * t ** 3)))
        G.append((q, P, .0050, nn))

    Vt, F, tone = [], [], []
    for q, P, wide, nn in G:
        base = r.gauss(.46, .13)
        A = nn.orthogonal().normalized()
        B = nn.cross(A)
        N = len(P) - 1
        for i in range(each):
            an, rr = r.uniform(0, 2 * math.pi), wide * math.sqrt(r.random())
            off = A * math.cos(an) * rr + B * math.sin(an) * rr
            wild, end = V([r.gauss(0, .0011) for _ in range(3)]), r.uniform(.80, 1.)
            if r.random() < .05:
                wild *= 2.5
            w0, sh = r.uniform(.00034, .00062), min(1, max(0, base + r.gauss(0, .12)))
            s0 = len(Vt)
            for k in range(N + 1):
                t = k / N
                x = t * end * N
                j = min(N - 1, int(x))
                p = P[j].lerp(P[j + 1], x - j) + off * (1 - t ** 1.5) * (.55 + .75 * math.sin(math.pi * min(1, t + .25))) + wild * t * t * 3
                tan = (P[min(j + 1, N)] - P[max(j - 1, 0)]).normalized()
                o = (p - mid).normalized()
                sd_ = tan.cross(o)
                sd_ = sd_.normalized() if sd_.length > 1e-5 else V((1, 0, 0))
                w = w0 * (1 - t) ** .6 + .00006
                Vt += [p - sd_ * w, p + o * w, p + sd_ * w]
                tone += [min(1, sh + .22 * t)] * 3
                if k:
                    z = s0 + 3 * k
                    F += [(z - 3, z - 2, z + 1, z), (z - 2, z - 1, z + 2, z + 1)]
    me = bpy.data.meshes.new("km_rambut")
    me.from_pydata([tuple(v) for v in Vt], [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    me.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", tone)
    me.materials.append(hair_material())
    o = bpy.data.objects.new("km_rambut", me)
    bpy.context.collection.objects.link(o)
    o.vertex_groups.new(name="Head").add(range(len(Vt)), 1, "REPLACE")
    print("RAMBUT", len(G), "juntai", len(G) * each, "helai", flush=True)
    return o


def make(root):
    """Badan, rangka, dan kepala Kongming dalam pose diam."""
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    A, T = f"{root}/v3/dl/mhassets/x", f"{root}/v3/blender_user/extensions/user_default/mpfb/data/targets"
    info = TargetService.get_default_macro_info_dict()
    info.update(gender=.88, age=.45, muscle=.58, weight=.42, height=.68, proportions=.90)
    info["race"] = dict(asian=.70, caucasian=.30, african=0.)
    body = HumanService.create_human(macro_detail_dict=info)
    for k, w in FACE.items():
        TargetService.load_target(body, f"{T}/{k}.target.gz", weight=w, name=k.split("/")[-1])
    rig = HumanService.add_builtin_rig(body, "cmu_mb")
    parts = {}
    for key, kind, f in (("eyes", "Eyes", "eyes/high-poly/high-poly"), ("brow", "Eyebrows", "eyebrows/eyebrow009/eyebrow009"),
                         ("lash", "Eyelashes", "eyelashes/eyelashes02/eyelashes02"), ("cap", "Hair", "hair/short04/short04")):
        parts[key] = HumanService.add_mhclo_asset(f"{A}/{f}.mhclo", body, asset_type=kind, subdiv_levels=0, material_type="MAKESKIN")
        parts[key].name = "km_" + key
    TargetService.bake_targets(body)
    shapes = hands.curl(body, T.replace("/targets", ""))
    keys = []
    base = [v.co.copy() for v in body.data.vertices]
    for k in man.BLINK:
        TargetService.load_target(body, f"{T}/{k}.target.gz", weight=0., name=k.split("/")[-1])
        keys.append(body.data.shape_keys.key_blocks[k.split("/")[-1]])
    hands.add_shapes(body, shapes)
    move = [i for i in range(len(base)) if any((q.data[i].co - base[i]).length > 1e-4 for q in keys)]
    kd = KDTree(len(move))
    for i in move:
        kd.insert(base[i], i)
    kd.balance()
    o = parts["lash"]
    o.shape_key_add(name="Basis")
    for q in keys:                                  # bulu mata mengikuti kelopak
        s = o.shape_key_add(name=q.name)
        s.value = 0
        for v in o.data.vertices:
            near = kd.find_n(v.co, 3)
            w = [1 / (d + 1e-4) for _, _, d in near]
            s.data[v.index].co = v.co + sum(((q.data[i].co - base[i]) * k for (_, i, _), k in zip(near, w)), V()) / sum(w)
    for m in parts["brow"].data.materials:
        tint(m, (.060, .040, .130))
    for m in parts["lash"].data.materials:
        tint(m, (.006, .005, .010))
    for m in parts["cap"].data.materials:           # alas gelap supaya kulit kepala tidak terlihat
        tint(m, (.012, .028, .062))
    parts["hair"] = hair(body, parts["cap"])
    new = eyeballs(parts["eyes"])
    bpy.data.objects.remove(parts.pop("eyes"))
    for i, o in enumerate(new):
        parts[f"eye{i}"] = o
    for k in ("hair", "eye0", "eye1"):
        parts[k].parent = rig
        parts[k].modifiers.new("rig", "ARMATURE").object = rig
    for o in (body, parts["lash"]):                 # tatapan tenang: kelopak turun sedikit
        for k in man.BLINK:
            o.data.shape_keys.key_blocks[k.split("/")[-1]].value = REST_LID
    skin = man.skin_material(f"{A}/skins/young_asian_male/young_lightskinned_male_diffuse3.png")
    for q in skin.node_tree.nodes:
        if q.type == "HUE_SAT":
            q.inputs["Saturation"].default_value, q.inputs["Value"].default_value = .82, 1.12
    body.data.materials.clear()
    body.data.materials.append(skin)
    body.data.polygons.foreach_set("use_smooth", [True] * len(body.data.polygons))
    return body, rig, parts


def studio(target, w=700, h=700):
    """Cahaya netral di latar hitam, sama seperti gambar rujukan."""
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples, s.eevee.use_raytracing = 32, True
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.render.resolution_x, s.render.resolution_y = w, h
    s.world = s.world or bpy.data.worlds.new("w")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.012, .013, .016, 1)
    for p, col, e, size in (((-1.1, -1.7, 1.0), (1, .97, .94), 46, 1.1), ((1.3, -1.2, .3), (.86, .92, 1), 16, 1.2), ((1.0, 1.3, .9), (.66, .80, 1), 60, .8), ((-1.2, 1.2, .7), (.66, .80, 1), 40, .8)):
        d = bpy.data.lights.new("l", "AREA")
        d.energy, d.color, d.size = e, col, size
        o = bpy.data.objects.new("l", d)
        s.collection.objects.link(o)
        o.location = target + V(p)
        o.rotation_euler = (-V(p)).to_track_quat("-Z", "Y").to_euler()
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(c)
    s.camera = c
    return c


def shoot(c, eye, look, lens, path):
    c.location, c.data.lens = eye, lens
    c.rotation_euler = (look - eye).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    root, out = sys.argv[sys.argv.index("--") + 1:][:2]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    body, rig, parts = make(root)
    body.modifiers.new("ss", "SUBSURF").render_levels = 1
    hd = rig.data.bones["Head"].head_local + V((0, 0, .075))
    cam = studio(hd)
    for i, (off, z, lens) in enumerate((((-.62, -1.35, .02), 0, 85), ((0, -1.5, 0), 0, 85), ((1.45, -.35, .02), 0, 85), ((-.33, -.72, .0), -.01, 95), ((.5, 1.4, .1), 0, 85))):
        shoot(cam, hd + V(off), hd + V((0, 0, z)), lens, f"{out}_{i}.png")
    print("DONE", round(body.dimensions.z, 2))
