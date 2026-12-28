"""Rambut per helai: tumbuh dari kulit kepala, disisir ke depan dengan belahan samping, digumpalkan jadi juntai."""
import math
import random

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def hair_material():
    m = bpy.data.materials.new("h_hair")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    a = n.new("ShaderNodeAttribute")
    a.attribute_name = "tone"
    r = n.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (.006, .0045, .004, 1), (.034, .022, .016, 1)
    l.new(a.outputs["Fac"], r.inputs[0])
    l.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .52
    b.inputs["Specular IOR Level"].default_value = .16
    return m


def grow(body, cap, count=6500, seed=4):
    """cap: mesh rambut pendek yang menandai area kulit kepala. Semua dalam koordinat diam."""
    rnd = random.Random(seed)
    bv = [v.co.copy() for v in body.data.vertices]
    tree = BVHTree.FromPolygons(bv, [tuple(p.vertices) for p in body.data.polygons])
    cv = np.array([v.co[:] for v in cap.data.vertices])
    lo, hi = cv.min(0), cv.max(0)
    mid = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    top, front, back = hi[2], lo[1], hi[1]
    polys = [p for p in cap.data.polygons if p.area > 1e-7]
    cum = np.cumsum([p.area for p in polys])

    def root():
        while True:      # sisi kepala cukup rambut pendek dari tekstur, helai hanya di atas
            q, nn = pick()
            edge = top - .088 + .030 * min(1, max(0, (mid.y - q.y) / (mid.y - front)))
            if q.z > edge + rnd.uniform(-.008, .008):
                return q, nn

    def pick():
        p = polys[int(np.searchsorted(cum, rnd.random() * cum[-1]))]
        w = [rnd.random() + 1e-4 for _ in p.vertices]
        s = sum(w)
        c = sum((cap.data.vertices[i].co * k for i, k in zip(p.vertices, w)), Vector()) / s
        q, nn, _, _ = tree.find_nearest(c)
        return q, nn
    part = mid.x + .022      # belahan di kiri kepala
    crown = Vector((mid.x + .01, mid.y + .035, top))

    def strand(q, nn, jit, length, lift):
        pts, p = [], q - nn * .002
        fr = min(1, max(0, (mid.y + .015 - q.y) / (mid.y - front)))      # 1 = dekat dahi
        side = min(1, max(0, (top - .045 - q.z) / .05))
        sx = 1 if q.x > part else -1
        d = (q - crown)
        d = Vector((d.x, d.y, d.z * .4))
        d = d.normalized() if d.length > 1e-4 else Vector((0, -1, 0))
        comb = (d * (1 - .6 * fr) + Vector((sx * .48 * fr, -.95 * fr, .06 * fr)) + Vector((0, .45 * side, -1.5 * side))).normalized()
        v = (nn * lift + comb + jit * (1 - .55 * side)).normalized()
        n = 9
        st = length / n
        for k in range(n + 1):
            pts.append(p.copy())
            t = k / n
            v = (v + Vector((0, 0, -.16 - .34 * t)) * (st / .010) + comb * (.10 + .35 * side) + jit * .10 * (1 - side)).normalized()
            p = p + v * st
            c, cn, _, dist = tree.find_nearest(p)
            gap = .003 + .011 * lift * math.sin(math.pi * min(1, .25 + t * .8))
            if (p - c).dot(cn) < gap:
                p = c + cn * gap
        return pts

    # helai pemandu menentukan gumpalan
    guides = []
    for _ in range(170):
        q, nn = root()
        fr = min(1, max(0, (mid.y - q.y) / (mid.y - front)))
        high = min(1, max(0, (q.z - (top - .085)) / .06))
        ln = (.024 + .068 * fr * high + .034 * high) * rnd.uniform(.75, 1.2)
        jit = Vector([rnd.gauss(0, .20) for _ in range(3)])
        guides.append((q, strand(q, nn, jit, ln, rnd.uniform(.35, .80) * (.10 + .90 * high)), ln, high))
    from mathutils.kdtree import KDTree
    kd = KDTree(len(guides))
    for i, g in enumerate(guides):
        kd.insert(g[0], i)
    kd.balance()
    V, F, tone = [], [], []
    for _ in range(count):
        q, nn = root()
        _, gi, gd = kd.find(q)
        gq, gp, ln, high = guides[gi]
        own = strand(q, nn, Vector([rnd.gauss(0, .10) for _ in range(3)]), ln * rnd.uniform(.75, 1.08), .45 * (.12 + .88 * high))
        cl = rnd.uniform(.62, .96)
        w0 = rnd.uniform(.00030, .00055)
        shade = min(1, max(0, rnd.gauss(.35, .22)))
        P = []
        off = q - gq
        for k, (a, b) in enumerate(zip(own, gp)):
            t = k / (len(own) - 1)
            m = cl * t ** .8
            P.append(a.lerp(b + off * .20 * (1 - t), m))
        for k, p in enumerate(P):      # rambut jatuh mengikuti bentuk kepala, tidak mengembang seperti payung
            c, cn, _, dist = tree.find_nearest(p)
            top_ = min(1, max(0, (p.z - (top - .075)) / .05))
            far = .009 + .013 * top_
            out_ = (p - c).dot(cn)
            if out_ > far:
                p -= cn * (out_ - far - .004 * math.tanh((out_ - far) / .010))
        s0 = len(V)
        for k, p in enumerate(P):
            t = k / (len(P) - 1)
            tan = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
            o = (p - mid).normalized()
            s = tan.cross(o)
            s = s.normalized() if s.length > 1e-5 else Vector((1, 0, 0))
            w = w0 * (1 - t) ** .5 + .00008
            V += [p - s * w, p + o * w * .9, p + s * w]
            tone += [shade] * 3
            if k:
                i = s0 + 3 * k
                F += [(i - 3, i - 2, i + 1, i), (i - 2, i - 1, i + 2, i + 1)]
    me = bpy.data.meshes.new("h_locks")
    me.from_pydata([tuple(v) for v in V], [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    a = me.attributes.new("tone", "FLOAT", "POINT")
    a.data.foreach_set("value", tone)
    me.materials.append(hair_material())
    o = bpy.data.objects.new("h_locks", me)
    bpy.context.collection.objects.link(o)
    g = o.vertex_groups.new(name="Head")
    g.add(range(len(V)), 1, "REPLACE")
    return o
