"""Hero orisinal: pengembara bertudung, jalan dari rekaman gerak, jubah dan rok disimulasikan sebagai kain.

Uji: blender -b --python hero.py -- <folder_proyek> <keluaran> <jumlah_frame>
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector

import cape as CAPE
import hero_base as HB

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


def extract(body, group, name):
    """Pisahkan geometri bantu MPFB (celana ketat, rok, mata) menjadi objek sendiri, bobot tulang ikut."""
    o = body.copy()
    o.data = body.data.copy()
    o.name = name
    bpy.context.collection.objects.link(o)
    for m in [m for m in o.modifiers if m.type == "MASK"]:
        o.modifiers.remove(m)
    keep_only(o, lambda v, g=o.vertex_groups[group].index: any(e.group == g and e.weight > .5 for e in v.groups))
    return o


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


def cloth(o, pin, mass=.35, bend=2.0, stiff=18, wind=0.):
    c = o.modifiers.new("cloth", "CLOTH")
    s = c.settings
    s.quality = 8
    s.mass = mass
    s.air_damping = .35
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness = stiff * .5
    s.bending_stiffness = bend
    s.vertex_group_mass = pin
    s.pin_stiffness = 1
    k = c.collision_settings
    k.collision_quality = 4
    k.distance_min = .008
    k.use_self_collision = False
    c.point_cache.frame_start, c.point_cache.frame_end = 1, bpy.context.scene.frame_end
    return c


def build(root, total, clip="07_01"):
    sc = bpy.context.scene
    body, rig = HB.make_human()
    n = HB.retarget(rig, f"{root}/v3/dl/mocap/{clip}.bvh", first=5)
    period = (LOOP or loop_walk)(rig, n, total)
    sc.frame_start, sc.frame_end = 1, total
    sc.frame_set(1)
    bpy.context.view_layer.update()

    M = dict(
        cloak=shader("h_cloak", (.105, .006, .011), .85, sheen=.08, weave=.35),
        gold=shader("h_gold", (.80, .50, .16), .30, 1.),
        dark=shader("h_dark", (.012, .015, .024), .70, sheen=.2, weave=.3),
        dress=shader("h_dress", (.020, .050, .075), .75, sheen=.35, weave=.3),
        leather=shader("h_leather", (.030, .016, .010), .48, weave=.25, scale=260),
        skin=shader("h_mask", (.78, .50, .18), .27, 1., weave=.06, scale=60),
        eye=shader("h_eye", (.75, .72, .70), .08),
        iris=shader("h_iris", (.02, .16, .17), .10))
    for k in ("eye", "iris"):
        q = M[k].node_tree.nodes["Principled BSDF"]
        q.inputs["Base Color"].default_value = (.01, .02, .03, 1)
        q.inputs["Emission Color"].default_value = (.12, .75, 1, 1)
        q.inputs["Emission Strength"].default_value = 5 if k == "iris" else .6
    M["steel"] = shader("h_steel", (.055, .065, .085), .34, 1., weave=.05, scale=90)
    eyes = [extract(body, f"helper-{s}-eye", f"eye_{s}") for s in "lr"]
    skirt = extract(body, "helper-skirt", "skirt")
    for m in [m for m in body.modifiers if m.type == "MASK"]:
        body.modifiers.remove(m)
    g = body.vertex_groups["body"].index
    keep_only(body, lambda v: any(e.group == g and e.weight > .5 for e in v.groups))
    for o in (body, skirt, *eyes):
        o.data.materials.clear()
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    for m in ("skin", "leather", "dark"):
        body.data.materials.append(M[m])
    hand = {body.vertex_groups[k].index for k in ("LeftHand", "RightHand", "LeftFingerBase", "RightFingerBase", "LeftHandFinger1", "RightHandFinger1", "LThumb", "RThumb")
            if k in body.vertex_groups}
    glove = {v.index for v in body.data.vertices if any(e.group in hand and e.weight > .35 for e in v.groups)}
    face = {body.vertex_groups[k].index for k in ("Head", "Neck1") if k in body.vertex_groups}
    shin = {body.vertex_groups[k].index for k in ("LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase") if k in body.vertex_groups}
    W = [(sum(e.weight for e in v.groups if e.group in face), sum(e.weight for e in v.groups if e.group in shin)) for v in body.data.vertices]
    for p in body.data.polygons:
        f = sum(W[i][0] for i in p.vertices) / len(p.vertices)
        b = sum(W[i][1] for i in p.vertices) / len(p.vertices)
        p.material_index = 1 if b > .5 or all(i in glove for i in p.vertices) else 0 if f > .5 else 2
    hv = [v.co for v, w in zip(body.data.vertices, W) if w[0] > .9]
    x0 = (min(c.x for c in hv) + max(c.x for c in hv)) / 2
    top_, front_ = max(c.z for c in hv), min(c.y for c in hv)
    at = body.data.attributes.new("mask", "FLOAT", "POINT")
    for v, a in zip(body.data.vertices, at.data):
        c = v.co
        a.value = 1.5 - ((c.x - x0) / .068) ** 2 - ((c.z - top_ + .132) / .094) ** 2 - max(0, (c.y - front_ - .085) / .03)
    nt = M["skin"].node_tree
    q = nt.nodes["Principled BSDF"]
    n0 = nt.nodes.new("ShaderNodeAttribute")
    n0.attribute_name = "mask"
    n1 = nt.nodes.new("ShaderNodeMapRange")
    n1.inputs["From Min"].default_value, n1.inputs["From Max"].default_value = .46, .54
    n2 = nt.nodes.new("ShaderNodeMix")
    n2.data_type = "RGBA"
    n2.inputs[6].default_value, n2.inputs[7].default_value = (.010, .010, .014, 1), tuple(q.inputs["Base Color"].default_value)
    nt.links.new(n0.outputs["Fac"], n1.inputs["Value"])
    nt.links.new(n1.outputs[0], n2.inputs[0])
    nt.links.new(n2.outputs[2], q.inputs["Base Color"])
    nt.links.new(n1.outputs[0], q.inputs["Metallic"])
    n3 = nt.nodes.new("ShaderNodeMapRange")
    n3.inputs["To Min"].default_value, n3.inputs["To Max"].default_value = .8, .27
    nt.links.new(n1.outputs[0], n3.inputs["Value"])
    nt.links.new(n3.outputs[0], q.inputs["Roughness"])
    skirt.data.materials.append(M["dress"])
    skirt.data.materials.append(M["gold"])
    lo = min(v.co.z for v in skirt.data.vertices)
    for q in skirt.data.polygons:
        z = sum(skirt.data.vertices[i].co.z for i in q.vertices) / len(q.vertices)
        q.material_index = int(.018 < z - lo < .050)
    for o in eyes:
        o.data.materials.append(M["eye"])
        o.data.materials.append(M["iris"])
        front = min(v.co.y for v in o.data.vertices)
        for p in o.data.polygons:
            p.material_index = int(sum(o.data.vertices[i].co.y for i in p.vertices) / len(p.vertices) < front + .0045)

    for side in ("Left", "Right"):
        ids = {body.vertex_groups[k].index for k in (side + "Foot", side + "ToeBase") if k in body.vertex_groups}
        o = body.copy()
        o.data = body.data.copy()
        o.name = "boot_" + side
        bpy.context.collection.objects.link(o)
        keep_only(o, lambda v: any(e.group in ids and e.weight > .5 for e in v.groups))
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        h = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=[v for v in h["geom_interior"] if isinstance(v, bmesh.types.BMVert)], context="VERTS")
        c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        for v in bm.verts:
            v.co = c + (v.co - c) * 1.12
        bm.to_mesh(o.data)
        bm.free()
        o.data.materials.clear()
        o.data.materials.append(M["leather"])
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        e = o.modifiers.new("e", "REMESH")
        e.mode, e.voxel_size, e.use_smooth_shade = "VOXEL", .009, True
        e = o.modifiers.new("m", "SMOOTH")
        e.factor, e.iterations = .6, 14

    # badan sebagai penghalang kain
    body.modifiers.new("col", "COLLISION")
    body.collision.thickness_outer = .012
    body.collision.cloth_friction = 2

    def pos(b, tail=False):
        p = rig.pose.bones[b]
        return rig.matrix_world @ (p.tail if tail else p.head)

    # rok: bagian pinggang ikut tulang, sisanya kain
    zs = [v.co.z for v in skirt.data.vertices]
    z1, z0 = max(zs), min(zs)
    pin = skirt.vertex_groups.new(name="pin")
    for v in skirt.data.vertices:
        t = (z1 - v.co.z) / (z1 - z0)
        pin.add([v.index], max(0., min(1., (.20 - t) / .14)), "REPLACE")
    cloth(skirt, "pin", .6, 2.0)
    skirt.modifiers.new("s", "SOLIDIFY").thickness = .004
    skirt.modifiers.new("ss", "SUBSURF").render_levels = 1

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
        rows.append([])
        for i in range(NU):
            a = -math.pi / 2 + gap + (2 * math.pi - 2 * gap) * i / (NU - 1)
            k = 1 + fold * math.sin(a * 11 + .6 * math.sin(a * 3))
            rows[-1].append((sh.x + rx * k * math.cos(a), cy + ry * k * math.sin(a), z))
    cape = grid("cape", rows, [M["cloak"], M["gold"]], lambda j, i: int(j >= NV - 4 and j < NV - 2 or i in (1, 2, NU - 4, NU - 3) and j > 8))
    pin = cape.vertex_groups.new(name="pin")
    for v in cape.data.vertices:
        t = (v.index // NU) / (NV - 1)
        pin.add([v.index], max(0., min(1., (.185 - t) / .07)), "REPLACE")
    cape.modifiers.new("s", "SOLIDIFY").thickness = .007
    cape.modifiers.new("ss", "SUBSURF").render_levels = 1

    # tudung: membungkus kepala, terbuka di depan wajah, runcing ke belakang
    h0, h1 = pos("Head"), pos("Head", True)
    hc = Vector((h0.x, h0.y + .012, h0.z + .095))
    rows = []
    HU, HV = 64, 30
    for j in range(HV):
        t = j / (HV - 1)
        th = math.radians(58 + 122 * t)
        rows.append([])
        for i in range(HU + 1):
            a = 2 * math.pi * i / HU
            c, d = math.cos(a), math.sin(a)
            x = .118 * math.sin(th) * c
            z = (.146 if d > 0 else .205) * math.sin(th) * d + .010
            y = -.150 * math.cos(th) - .012
            if d < 0:  # bagian bawah melebar ke bahu
                x *= 1 + .45 * d * d
                y += .030 * d * d * t * math.sin(th)
            peak = max(0, d) ** 2 * t * (1 - t) * 4
            fold = .0022 * math.sin(a * 10 + t * 7) * math.sin(math.pi * min(1, t * 1.15))
            rows[-1].append((hc.x + x * (1 + fold * 8), hc.y + y + .035 * peak, hc.z + z + fold - .012 * peak))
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
        rx, ry, z = lerp([(0, .088, .098, neck.z + .075), (.35, .112, .118, neck.z + .030), (.7, half * .78, .138, sh.z + .078), (1, half + .030, .158, sh.z + .012)], t)
        R.append([(sh.x + rx * (1 + .035 * t * math.sin(a * 9)) * math.cos(a), cy + ry * (1 + .035 * t * math.sin(a * 9)) * math.sin(a) * (1 - .22 * t * max(0, math.sin(a)) ** .5), z)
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

    def torso(name, z0, z1, push, bone, mat, rows=22, flare=0., dip=0., ridge=0., edge=1):
        N, R = 72, []
        S = [measure(z0 + (z1 - z0) * j / (rows - 1)) for j in range(rows)]
        S = [tuple(sum(S[min(rows - 1, max(0, j + d))][k] for d in (-2, -1, 0, 1, 2)) / 5 for k in range(4)) for j in range(rows)]
        for j, (x, rx, y0, y1) in enumerate(S):
            t = j / (rows - 1)
            f = push + flare * (1 - t) ** 2
            ry, yc = (y1 - y0) / 2 + f, (y0 + y1) / 2
            R.append([])
            for i in range(N + 1):
                a = 2 * math.pi * i / N - math.pi / 2
                front = max(0, -math.sin(a))
                q = abs(math.cos(a)) ** .85 * (1 if math.cos(a) > 0 else -1)
                z = z0 + (z1 - z0) * t - dip * front ** 6 * (1 - t) ** 2
                back = max(0, math.sin(a))  # punggung dirapatkan supaya tidak menembus jubah
                R[-1].append((x + (rx + f) * q * (1 - .10 * back), yc + ry * math.sin(a) * (.70 if back else 1) - ridge * front ** 14, z))
        o = grid(name, R, [M[mat], M["gold"]], lambda j, i: int(j < edge or j >= rows - 1 - edge))
        to_bone(o, rig, bone)
        a = o.modifiers.new("so", "SOLIDIFY")
        a.thickness, a.offset, a.use_even_offset = .010, 1, False
        o.modifiers.new("ss", "SUBSURF").render_levels = 1
        return o
    zw = pos("LowerBack").z
    torso("cuirass", zw + .10, sh.z - .015, .014, "Spine1", "steel", ridge=.012, dip=.05)
    torso("sash", zw + .015, zw + .125, .010, "Spine", "leather", rows=12)
    torso("belt", zw - .045, zw + .030, .020, "LowerBack", "leather", rows=9)

    def shell(name, bones, limit, push, thick, mat, smooth=12, zone=None):
        """Lapisan zirah yang dibentuk dari permukaan badan, ikut tulang yang sama."""
        g = {body.vertex_groups[k].index for k in bones if k in body.vertex_groups}
        o = body.copy()
        o.data = body.data.copy()
        o.name = name
        bpy.context.collection.objects.link(o)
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
        a = o.modifiers.new("so", "SOLIDIFY")
        a.thickness, a.offset, a.material_offset_rim = thick, 1, 1
        o.modifiers.new("ss", "SUBSURF").render_levels = 1
        return o
    for side in ("Left", "Right"):
        shell("bracer_" + side, (side + "ForeArm",), .88, .010, .007, "steel", 8)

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
            o.scale = (.080 - .007 * k, .094 - .008 * k, .078 - .006 * k)
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = out.to_track_quat("Z", "Y")
            o.data.materials.append(M["steel"])
            o.data.materials.append(M["gold"])
            o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
            m = o.modifiers.new("so", "SOLIDIFY")
            m.thickness, m.offset, m.material_offset_rim = .09, 1, 1
            bpy.context.view_layer.update()
            to_bone(o, rig, side + "Arm")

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
              and sum(e.weight for e in v.groups if e.group in feet) < .80)
    body.hide_render = True

    # bros penutup jubah
    bpy.ops.mesh.primitive_torus_add(major_radius=.026, minor_radius=.005, major_segments=40, location=(sh.x, cy - .118, neck.z - .012), rotation=(math.pi / 2 - .5, 0, 0))
    ring = bpy.context.object
    ring.data.materials.append(M["gold"])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.018, location=(sh.x, cy - .118, neck.z - .012))
    gem = bpy.context.object
    gem.scale = (1, .55, 1)
    gm = shader("h_gem", (.02, .25, .30), .05)
    gm.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (.1, .8, 1, 1)
    gm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.5
    gem.data.materials.append(gm)
    for o in (ring, gem):
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        bpy.context.view_layer.update()
        to_bone(o, rig, "Spine1")
    LAST.update(rig=rig, body=body, cape=cape, skirt=skirt, hood=hood, period=period, cape_grid=(NU, NV), cache=f"{root}/v3/cape_{total}.pc2")
    return LAST


def bake():
    bpy.context.view_layer.update()
    bpy.ops.ptcache.free_bake_all()
    bpy.ops.ptcache.bake_all(bake=True)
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
