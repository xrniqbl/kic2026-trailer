"""Hero orisinal: pengembara laki-laki bertudung, jalan dari rekaman gerak, jubah berlogo HOK Bandung.

Uji: blender -b --python hero.py -- <folder_proyek> <keluaran> <jumlah_frame>
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector

import cape as CAPE
import hands as HANDS
import hero_base as HB
import man as MAN

LAST = {}

LOOP = None  # pengganti gerak jalan; diisi oleh intro3d
HOLD, RAMP = 14, 22  # frame diam lalu percepatan, supaya kain sempat jatuh sebelum dipakai


def loop_walk(rig, n_src, total):
    """Ulangi satu siklus jalan tanpa sambungan terlihat, dimulai pelan dari diam."""
    sc = bpy.context.scene
    P = []
    for f in range(1, n_src + 1):
        sc.frame_set(f)
        P.append(({b.name: b.rotation_quaternion.copy() for b in rig.pose.bones}, rig.pose.bones["Hips"].location.copy()))

    def diff(a, b):
        return sum(1 - abs(P[a][0][k].dot(P[b][0][k])) for k in P[a][0])
    _, a, b = min((diff(a, b), a, b) for a in range(8, 22) for b in range(a + 20, min(a + 36, n_src - 1)))
    L, D = b - a, P[b][1] - P[a][1]
    up = rig.data.bones["Hips"].matrix_local.to_3x3().inverted() @ Vector((0, 0, 1))
    D -= up * D.dot(up)

    def pose(x):
        c, m = divmod(x, L)
        i, w = int(m), m % 1

        def at(j):
            q, l = P[a + j]
            k = max(0., (j - (L - 6)) / 6)
            if k > 0:
                q0, l0 = P[a + j - L]
                return {n: q[n].slerp(q0[n], k) for n in q}, l.lerp(l0 + D, k)
            return q, l
        q0, l0 = at(i)
        q1, l1 = at(i + 1) if i + 1 < L else (P[a][0], P[a][1] + D)
        return {n: q0[n].slerp(q1[n], w) for n in q0}, l0.lerp(l1, w) + D * c
    rig.animation_data_clear()
    x = 0.
    last = {}
    for f in range(1, total + 1):
        x += min(1, max(0, (f - HOLD) / RAMP))
        q, l = pose(x)
        for pb in rig.pose.bones:
            v = q[pb.name]
            if pb.name in last and last[pb.name].dot(v) < 0:
                v.negate()
            last[pb.name] = v
            pb.rotation_quaternion = v
            pb.keyframe_insert("rotation_quaternion", frame=f)
        rig.pose.bones["Hips"].location = l
        rig.pose.bones["Hips"].keyframe_insert("location", frame=f)
    return L


def shader(name, color, rough=.7, metal=0., sheen=0., weave=0., sss=0., scale=900):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Subsurface Weight"].default_value = sss
    if sss:
        b.inputs["Subsurface Radius"].default_value = (.012, .005, .003)
    if weave:
        t = n.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = scale
        t.inputs["Detail"].default_value = 4
        c = n.new("ShaderNodeTexCoord")
        l.new(c.outputs["UV"] if scale < 900 else c.outputs["Object"], t.inputs["Vector"])
        u = n.new("ShaderNodeBump")
        u.inputs["Strength"].default_value = weave
        u.inputs["Distance"].default_value = .002
        l.new(t.outputs[0], u.inputs["Height"])
        l.new(u.outputs[0], b.inputs["Normal"])
    return m


def keep_only(o, test):
    import bmesh
    ok = {v.index for v in o.data.vertices if test(v)}
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in ok], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()


def lerp(pts, x):
    for p, q in zip(pts, pts[1:]):
        if x <= q[0]:
            t = (x - p[0]) / (q[0] - p[0])
            t = t * t * (3 - 2 * t)
            return [a + (b - a) * t for a, b in zip(p[1:], q[1:])]
    return pts[-1][1:]


def grid(name, rows, mats, matid):
    nv, nu = len(rows), len(rows[0])
    me = bpy.data.meshes.new(name)
    me.from_pydata([p for r in rows for p in r], [], [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)])
    for m in mats:
        me.materials.append(m)
    for k, p in enumerate(me.polygons):
        p.use_smooth = True
        p.material_index = matid(k // (nu - 1), k % (nu - 1))
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def to_bone(o, rig, bone):
    """Tempel ke tulang pada pose sekarang tanpa menggeser objek."""
    w = o.matrix_world.copy()
    o.parent, o.parent_type, o.parent_bone = rig, "BONE", bone
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone]
    from mathutils import Matrix
    o.matrix_parent_inverse = (rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))).inverted()
    o.matrix_basis = w


def emblem(root, cape, mat, x0, y0, top, height=.66):
    """Logo HOK Bandung putih di punggung: diproyeksikan datar dari belakang, melekat ke kain lewat UV."""
    img = bpy.data.images.load(root + "/assets/logo/hokbdg_white.png")
    wide = height * img.size[0] / img.size[1]
    uv = cape.data.uv_layers.new(name="logo")
    for l in cape.data.loops:
        c = cape.data.vertices[l.vertex_index].co
        u = .5 - (c.x - x0) / wide
        if c.y < y0:      # sisi depan jubah tidak ikut tercetak
            u = 3 if u > .5 else -2
        uv.data[l.index].uv = (u, 1 - (top - c.z) / height)
    n, k = mat.node_tree.nodes, mat.node_tree.links
    b = n["Principled BSDF"]
    v = n.new("ShaderNodeUVMap")
    v.uv_map = "logo"
    t = n.new("ShaderNodeTexImage")
    t.image, t.extension, t.interpolation = img, "CLIP", "Cubic"
    m = n.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.inputs[6].default_value, m.inputs[7].default_value = tuple(b.inputs["Base Color"].default_value), (.86, .86, .84, 1)
    k.new(v.outputs[0], t.inputs["Vector"])
    k.new(t.outputs["Alpha"], m.inputs[0])
    k.new(m.outputs[2], b.inputs["Base Color"])


def folds(o):
    """Kerutan kain celana: gelombang melintang yang makin rapat di lutut dan di atas bot."""
    x = bpy.data.textures.new("folds", "CLOUDS")
    x.noise_scale, x.noise_depth = .075, 1
    d = o.modifiers.new("fold", "DISPLACE")
    d.texture, d.strength, d.mid_level, d.texture_coords, d.vertex_group = x, .022, .5, "LOCAL", "slim"
    while o.modifiers.find("fold") > o.modifiers.find("so"):
        with bpy.context.temp_override(object=o, active_object=o):
            bpy.ops.object.modifier_move_up(modifier="fold")
    q = o.modifiers.new("ss0", "SUBSURF")
    q.levels = q.render_levels = 1
    while o.modifiers.find("ss0") > o.modifiers.find("fold"):
        with bpy.context.temp_override(object=o, active_object=o):
            bpy.ops.object.modifier_move_up(modifier="ss0")


def build(root, total, clip="07_01"):
    sc = bpy.context.scene
    body, rig, parts, skin_mat = MAN.make_man(root)
    n = HB.retarget(rig, f"{root}/v3/dl/mocap/{clip}.bvh", first=5)
    period = (LOOP or loop_walk)(rig, n, total)
    HANDS.settle(rig, total)
    sc.frame_start, sc.frame_end = 1, total
    sc.frame_set(1)
    bpy.context.view_layer.update()

    M = dict(
        cloak=shader("h_cloak", (.105, .006, .011), .85, sheen=.08, weave=.35),
        gold=shader("h_gold", (.80, .50, .16), .30, 1.),
        dark=shader("h_dark", (.012, .015, .024), .70, sheen=.03, weave=.4),
        pants=shader("h_pants", (.020, .022, .030), .88, sheen=.02, weave=.5),
        leather=shader("h_leather", (.030, .016, .010), .48, weave=.25, scale=260),
        skin=skin_mat)
    M["steel"] = shader("h_steel", (.075, .082, .100), .46, 1., weave=.12, scale=140)
    for m in [m for m in body.modifiers if m.type == "MASK"]:
        body.modifiers.remove(m)
    g = body.vertex_groups["body"].index
    keep_only(body, lambda v: any(e.group == g and e.weight > .5 for e in v.groups))
    body.data.materials.clear()
    body.data.polygons.foreach_set("use_smooth", [True] * len(body.data.polygons))
    for m in ("skin", "leather", "dark"):
        body.data.materials.append(M[m])
    hand = {body.vertex_groups[k].index for k in ("LeftHand", "RightHand", "LeftFingerBase", "RightFingerBase", "LeftHandFinger1", "RightHandFinger1", "LThumb", "RThumb")
            if k in body.vertex_groups}
    glove = {v.index for v in body.data.vertices if any(e.group in hand and e.weight > .35 for e in v.groups)}
    bare = set()      # tangan telanjang mulai sedikit di atas pergelangan
    for side in ("Left", "Right"):
        a, b = rig.data.bones[side + "ForeArm"].head_local, rig.data.bones[side + "Hand"].head_local
        ids = {body.vertex_groups[k].index for k in body.vertex_groups.keys() if k in (side + "ForeArm", side + "Hand", side + "FingerBase", side + "HandFinger1", side[0] + "Thumb")}
        bare |= {v.index for v in body.data.vertices if sum(e.weight for e in v.groups if e.group in ids) > .5 and (v.co - a).dot(b - a) > .86 * (b - a).length_squared}
    face = {body.vertex_groups[k].index for k in ("Head", "Neck1") if k in body.vertex_groups}
    shin = {body.vertex_groups[k].index for k in ("LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase") if k in body.vertex_groups}
    W = [(sum(e.weight for e in v.groups if e.group in face), sum(e.weight for e in v.groups if e.group in shin)) for v in body.data.vertices]
    for p in body.data.polygons:
        f = sum(W[i][0] for i in p.vertices) / len(p.vertices)
        b = sum(W[i][1] for i in p.vertices) / len(p.vertices)
        p.material_index = 0 if f > .5 or all(i in bare for i in p.vertices) else 1 if b > .5 else 2
    def pos(b, tail=False):
        p = rig.pose.bones[b]
        return rig.matrix_world @ (p.tail if tail else p.head)

    # jubah
    neck, sh, hip = pos("Neck"), (pos("LeftArm") + pos("RightArm")) / 2, pos("Hips")
    half = (pos("LeftArm") - pos("RightArm")).length / 2
    cy = (neck.y + sh.y) / 2 + .012
    prof = [(0, .070, .078, neck.z + .035), (.05, .098, .100, neck.z + .010), (.12, half * .86, .128, sh.z + .066), (.19, half + .040, .155, sh.z + .010),
            (.30, half + .050, .200, sh.z - .16), (.55, half + .11, .27, hip.z), (1, half + .20, .40, .12)]
    NU, NV = 92, 74
    rows = []
    for j in range(NV):
        t = j / (NV - 1)
        rx, ry, z = lerp(prof, t)
        gap = math.radians(lerp([(0, 38), (.16, 62), (.30, 84), (1, 78)], t)[0])
        fold = .055 * min(1, max(0, (t - .2) / .5))
        calm = .75 * min(1, max(0, (.80 - t) / .25))
        rows.append([])
        for i in range(NU):
            a = -math.pi / 2 + gap + (2 * math.pi - 2 * gap) * i / (NU - 1)
            k = 1 + fold * (1 - calm * max(0, math.sin(a)) ** 2) * math.sin(a * 11 + .6 * math.sin(a * 3))
            rows[-1].append((sh.x + rx * k * math.cos(a), cy + ry * k * math.sin(a), z))
    M["lining"] = shader("h_lining", (.060, .004, .008), .9, weave=.35)
    cape = grid("cape", rows, [M["cloak"], M["gold"], M["lining"], M["gold"]], lambda j, i: 2 + int(j >= NV - 4 and j < NV - 2 or i in (1, 2, NU - 4, NU - 3) and j > 8))
    pin = cape.vertex_groups.new(name="pin")
    for v in cape.data.vertices:
        t = (v.index // NU) / (NV - 1)
        pin.add([v.index], max(0., min(1., (.185 - t) / .07)), "REPLACE")
    q = cape.modifiers.new("s", "SOLIDIFY")
    q.thickness, q.material_offset = .007, -2
    q = cape.modifiers.new("ss", "SUBSURF")
    q.render_levels, q.uv_smooth = 1, "NONE"
    emblem(root, cape, M["cloak"], sh.x, cy, sh.z - .095)

    # tudung: membungkus kepala, terbuka di depan wajah, runcing ke belakang
    dg = bpy.context.evaluated_depsgraph_get()

    def cloud(o, keep=None):
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        c = [e.matrix_world @ v.co for v in me.vertices if keep is None or keep(v.index)]
        e.to_mesh_clear()
        return c
    hb = body.vertex_groups["Head"].index
    inhead = {v.index for v in body.data.vertices if any(e.group == hb and e.weight > .85 for e in v.groups)}
    head_pts = cloud(body, lambda i: i in inhead)
    hair_pts = [p for o in (parts["hair"], parts["locks"]) for p in cloud(o)]
    face_y = min(p.y for p in head_pts)
    crown = max(p.z for p in head_pts + hair_pts)
    skull = [p for p in head_pts if p.y > face_y + .06]
    xs = [p.x for p in skull]
    hx, hw = (min(xs) + max(xs)) / 2, (max(xs) - min(xs)) / 2
    y_back = max(p.y for p in head_pts + hair_pts)
    chin = min(p.z for p in head_pts if p.y < face_y + .05)
    hc = Vector((hx, (face_y + y_back) / 2 + .020, crown - .115))
    rx, rup, rdn, ry = hw + .034, .115 + .020, hc.z - chin + .050, (y_back - face_y) / 2 + .018
    print("KEPALA lebar", round(2 * hw, 3), "dalam", round(y_back - face_y, 3), "tudung", round(2 * rx, 3), round(2 * ry, 3))
    rows = []
    HU, HV = 64, 30
    for j in range(HV):
        t = j / (HV - 1)
        th = math.radians(44 + 136 * t)
        rows.append([])
        for i in range(HU + 1):
            a = 2 * math.pi * i / HU
            c, d = math.cos(a), math.sin(a)
            full = 1 - .16 * math.cos(th) ** 2 if th < math.pi / 2 else max(0, math.sin(th)) ** .7
            x = rx * full * c
            z = (rup if d > 0 else rdn) * full * d
            y = -ry * math.cos(th)
            if d < 0:  # bagian bawah melebar ke bahu
                x *= 1 + .38 * d * d
                y += .030 * d * d * t * math.sin(th)
            peak = max(0, d) ** 2 * t * (1 - t) * 4
            brim = .014 * max(0, d) * (1 - min(1, t * 5)) ** 2
            fold = .0022 * math.sin(a * 10 + t * 7) * math.sin(math.pi * min(1, t * 1.15))
            rows[-1].append((hc.x + x * (1 + fold * 8), hc.y + y + .030 * peak - brim, hc.z + z + fold - .006 * peak))
    hood = grid("hood", rows, [M["cloak"], M["gold"]], lambda j, i: int(j in (0, 1)))
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(hood.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008)
    bm.to_mesh(hood.data)
    bm.free()
    to_bone(hood, rig, "Head")
    # kerah kain dari dasar tudung sampai bahu
    R = []
    for j in range(12):
        t = j / 11
        rx, ry, z = lerp([(0, .086, .092, neck.z + .060), (.35, .112, .114, neck.z + .024), (.7, half * .78, .138, sh.z + .078), (1, half + .030, .158, sh.z + .012)], t)
        R.append([(sh.x + rx * (1 + .035 * t * math.sin(a * 9)) * math.cos(a), cy + ry * (1 + .035 * t * math.sin(a * 9)) * math.sin(a) * (1 - .22 * t * max(0, math.sin(a)) ** .5), z - (1 - t) * max(0, z - chin + .050) * max(0, -math.sin(a) + .5) / 1.5)
                  for a in (-math.pi / 2 + .34 * t + (2 * math.pi - .68 * t) * i / 72 for i in range(73))])
    cowl = grid("cowl", R, [M["cloak"], M["gold"]], lambda j, i: int(j == 10 and not 16 < i < 55))
    to_bone(cowl, rig, "Spine1")
    cowl.modifiers.new("s", "SOLIDIFY").thickness = .008
    cowl.modifiers.new("ss", "SUBSURF").render_levels = 1
    hood.modifiers.new("s", "SOLIDIFY").thickness = .008
    hood.modifiers.new("ss", "SUBSURF").render_levels = 2

    # zirah badan: cangkang cembung dari ukuran badan sebenarnya di tiap ketinggian
    core = {body.vertex_groups[k].index for k in ("Hips", "LowerBack", "Spine", "Spine1", "LeftShoulder", "RightShoulder", "LHipJoint", "RHipJoint") if k in body.vertex_groups}
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    T = [ev.matrix_world @ v.co for v, w in zip(me.vertices, body.data.vertices) if sum(e.weight for e in w.groups if e.group in core) > .6]
    ev.to_mesh_clear()

    def measure(z):
        q = [c for c in T if abs(c.z - z) < .018] or [min(T, key=lambda c: abs(c.z - z))]
        xs, ys = [c.x for c in q], [c.y for c in q]
        return (min(xs) + max(xs)) / 2, (max(xs) - min(xs)) / 2, min(ys), max(ys)

    def torso(name, z0, z1, push, bone, mat, rows=22, flare=0., dip=0., ridge=0., edge=1, flat=False):
        N, R = 72, []
        S = [measure(z0 + (z1 - z0) * j / (rows - 1)) for j in range(rows)]
        S = [tuple(sum(S[min(rows - 1, max(0, j + d))][k] for d in (-2, -1, 0, 1, 2)) / 5 for k in range(4)) for j in range(rows)]
        fy = sorted(q[2] for q in S)[len(S) // 3]
        for j, (x, rx, y0, y1) in enumerate(S):
            t = j / (rows - 1)
            if flat:
                y0 = fy + .18 * (y0 - fy) + .030 * t ** 3
            f = push + flare * (1 - t) ** 2
            ry, yc = (y1 - y0) / 2 + f, (y0 + y1) / 2
            R.append([])
            for i in range(N + 1):
                a = 2 * math.pi * i / N - math.pi / 2
                front = max(0, -math.sin(a))
                q = abs(math.cos(a)) ** .85 * (1 if math.cos(a) > 0 else -1)
                z = z0 + (z1 - z0) * t - dip * front ** 6 * (1 - t) ** 2
                back = max(0, math.sin(a))  # punggung dirapatkan supaya tidak menembus jubah
                R[-1].append((x + (rx + f) * q * (1 - .10 * back), yc + ry * (math.sin(a) * .70 if back else -abs(math.sin(a)) ** (.62 if flat else 1)) - ridge * front ** 14, z))
        o = grid(name, R, [M[mat], M["gold"]], lambda j, i: int(j < edge or j >= rows - 1 - edge))
        to_bone(o, rig, bone)
        a = o.modifiers.new("so", "SOLIDIFY")
        a.thickness, a.offset, a.use_even_offset = .010, 1, False
        o.modifiers.new("ss", "SUBSURF").render_levels = 1
        return o
    zw = pos("LowerBack").z
    ch = sh.z - .030
    mid_ = zw + .10 + (ch - zw - .10) * .46
    for k in range(3):      # tiga lapis pelat perut, bertumpuk dari bawah ke atas
        h = (mid_ - zw - .075) / 3
        torso(f"lame_{k}", zw + .075 + h * k, zw + .075 + h * (k + 1) + .014, .016 + .004 * k, "Spine", "steel", rows=8, flare=.004, flat=True)
    torso("cuirass", mid_ - .012, ch, .031, "Spine1", "steel", rows=22, ridge=.006, dip=.035, flat=True)
    torso("sash", zw + .010, zw + .092, .030, "Spine", "leather", rows=10, flat=True)
    torso("belt", zw - .050, zw + .026, .038, "LowerBack", "leather", rows=9, flat=True)

    def shell(name, bones, limit, push, thick, mat, smooth=12, zone=None, slim=None, rim=1):
        """Lapisan zirah yang dibentuk dari permukaan badan, ikut tulang yang sama."""
        g = {body.vertex_groups[k].index for k in bones if k in body.vertex_groups}
        o = body.copy()
        o.data = body.data.copy()
        o.name = name
        bpy.context.collection.objects.link(o)
        o.shape_key_clear()
        for m in [m for m in o.modifiers if m.type == "COLLISION"]:
            o.modifiers.remove(m)
        keep_only(o, lambda v: sum(e.weight for e in v.groups if e.group in g) > limit and (zone is None or zone(v.co)))
        o.data.materials.clear()
        o.data.materials.append(M[mat])
        o.data.materials.append(M["gold"])
        for q in o.data.polygons:
            q.material_index = 0
        a = o.modifiers.new("sm", "SMOOTH")
        a.factor, a.iterations = .7, smooth
        a = o.modifiers.new("dp", "DISPLACE")
        a.strength, a.mid_level = push, 0
        if slim:      # bagian bawah merapat ke kaki supaya masuk ke bot
            v = o.vertex_groups.new(name="slim")
            for c in o.data.vertices:
                v.add([c.index], .25 + .75 * min(1, max(0, (c.co.z - slim) / .10)), "REPLACE")
            a.vertex_group = "slim"
        a = o.modifiers.new("so", "SOLIDIFY")
        a.thickness, a.offset, a.material_offset_rim = thick, 1, rim
        o.modifiers.new("ss", "SUBSURF").render_levels = 1
        return o
    for side in ("Left", "Right"):
        shell("sleeve_" + side, (side + "Arm", side + "ForeArm"), .55, .009, .004, "dark", 10, rim=0)
        elbow, wrist = rig.data.bones[side + "ForeArm"].head_local, rig.data.bones[side + "Hand"].head_local
        shell("bracer_" + side, (side + "ForeArm",), .60, .018, .006, "steel", 8, lambda c, e=elbow, x=wrist - elbow: .30 < (c - e).dot(x) / x.length_squared < .97)
    knee = rig.data.bones["LeftLeg"].head_local.z
    hipj = rig.data.bones["LeftUpLeg"].head_local
    for side, sx in (("Left", 1), ("Right", -1)):      # pelindung paha di sisi depan dan luar
        ax = abs(rig.data.bones[side + "UpLeg"].head_local.x)
        shell("cuisse_" + side, (side + "UpLeg",), .60, .040, .006, "steel", 14,
              lambda c, sx=sx, ax=ax: knee + .07 < c.z < hipj.z - .07 and (c.y - hipj.y) - .9 * (c.x * sx - ax) < -.01)
    legs = [a + b for a in ("Left", "Right") for b in ("UpLeg", "Leg", "Foot")]
    pants = shell("pants", ["Hips", "LHipJoint", "RHipJoint", "LowerBack", *legs], .55, .030, .004, "pants", 24, lambda c: knee - .30 < c.z < zw + .04, slim=knee - .10, rim=0)
    folds(pants)
    shell("boots", ("LeftLeg", "RightLeg", "LeftFoot", "RightFoot"), .50, .030, .006, "leather", 8, lambda c: .050 < c.z < knee - .045)

    import bmesh
    for side, sx in (("Left", 1), ("Right", -1)):
        head, elbow = pos(side + "Arm"), pos(side + "ForeArm")
        along = (elbow - head).normalized()
        out = Vector((sx * .72, 0, .70)).normalized()
        for k in range(3):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=1, location=head + along * (.004 + .044 * k) + out * (.012 - .004 * k))
            o = bpy.context.object
            o.name = f"pauldron_{side}_{k}"
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < .12], context="VERTS")
            bm.to_mesh(o.data)
            bm.free()
            o.scale = (.081 - .006 * k, .096 - .007 * k, .078 - .005 * k)
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = out.to_track_quat("Z", "Y")
            o.data.materials.append(M["steel"])
            o.data.materials.append(M["gold"])
            o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
            m = o.modifiers.new("so", "SOLIDIFY")
            m.thickness, m.offset, m.material_offset_rim = .09, 1, 1
            bpy.context.view_layer.update()
            to_bone(o, rig, side + "Arm")

    legset = {body.vertex_groups[k].index for k in legs if k in body.vertex_groups}
    show = body.copy()
    show.data = body.data.copy()
    show.name = "body_show"
    bpy.context.collection.objects.link(show)
    for m in [m for m in show.modifiers if m.type == "COLLISION"]:
        show.modifiers.remove(m)
    trunk = {show.vertex_groups[k].index for k in ("LowerBack", "Spine", "Spine1") if k in show.vertex_groups}
    top = rig.data.bones["LeftArm"].head_local.z - .05
    feet = {show.vertex_groups[k].index for k in ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase") if k in show.vertex_groups}
    keep_only(show, lambda v: not (sum(e.weight for e in v.groups if e.group in trunk) > .93 and v.co.z < top)
              and sum(e.weight for e in v.groups if e.group in legset or e.group in feet) < .30)
    show.modifiers.new("ss", "SUBSURF").render_levels = 1
    body.hide_render = True

    # bros penutup jubah
    bpy.ops.mesh.primitive_torus_add(major_radius=.026, minor_radius=.005, major_segments=40, location=(sh.x, cy - .118, neck.z - .012), rotation=(math.pi / 2 - .5, 0, 0))
    ring = bpy.context.object
    ring.data.materials.append(M["gold"])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.018, location=(sh.x, cy - .118, neck.z - .012))
    gem = bpy.context.object
    gem.scale = (1, .55, 1)
    gm = shader("h_gem", (.02, .25, .30), .05)
    gm.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (.02, .35, .55, 1)
    gm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .5
    gem.data.materials.append(gm)
    for o in (ring, gem):
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        bpy.context.view_layer.update()
        to_bone(o, rig, "Spine1")
    for f in range(28, total + 8, 60):      # kedip setiap 2,5 detik
        for g, v in ((-3, 0), (0, 1), (1, 1), (4, 0)):
            if f + g > 0:
                MAN.blink((show, parts["lash"]), v, f + g)
    LAST.update(rig=rig, body=body, cape=cape, skirt=pants, hood=hood, period=period, cape_grid=(NU, NV), cache=f"{root}/v3/cape_{total}.pc2")
    return LAST


def bake():
    bpy.context.view_layer.update()
    CAPE.animate(LAST, LAST["cache"])


if __name__ == "__main__":
    import time
    root, out, total = sys.argv[-3], sys.argv[-2], int(sys.argv[-1])
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    sc.render.fps = 24
    H = build(root, total)
    print("SIKLUS", H["period"], "frame; tinggi", round(H["body"].dimensions.z, 2))
    bpy.ops.wm.save_as_mainfile(filepath=root + "/v3/hero_test.blend")
    k = time.time()
    bake()
    print("SIMULASI", round(time.time() - k), "dtk")
    bpy.ops.wm.save_as_mainfile(filepath=root + "/v3/hero_test.blend")
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 24
    sc.eevee.use_raytracing = True
    sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x, sc.render.resolution_y = 480, 720
    w = sc.world or bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .06, .08, 1)
    rig = H["rig"]
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 60
    L = []
    for off, col, e in (((-2.2, -2.4, 1.6), (1, .85, .68), 160), ((2.4, 1.8, 1.8), (.55, .72, 1), 260)):
        d = bpy.data.lights.new("l", "AREA")
        d.energy, d.color, d.size = e, col, 1.4
        o = bpy.data.objects.new("l", d)
        sc.collection.objects.link(o)
        L.append((o, Vector(off)))
    bpy.ops.mesh.primitive_plane_add(size=60)
    views = [(1, (1.6, -4.2, .3)), (total // 2, (1.6, -4.2, .3)), (total // 2 + 7, (-4.3, -.6, .2)), (total // 2 + 14, (1.8, 4.1, .5)), (total - 6, (0, -4.4, .1)), (total - 1, (.35, -1.35, .62))]
    for i, (f, off) in enumerate(views):
        for g in range(max(1, f - 1), f + 1):
            sc.frame_set(g)
        h = (rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation
        for o, v in L:
            o.location = h + v
            o.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
        cam.location = h + Vector(off)
        t = h + Vector((0, 0, .62 if i == 5 else -.02))
        cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{out}/hero_{i}.png"
        bpy.ops.render.render(write_still=True)
    print("DONE")
