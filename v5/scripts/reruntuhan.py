"""Dunia versi 5: malam di pegunungan, reruntuhan bangunan Tiongkok kuno, bulan besar, kabut.

Semua bangunan dibuat dari nol, teksturnya CC0 dari Poly Haven. Satuan meter, tokoh berjalan ke arah -Y.
"""
import math
import os
import random

import bpy
import numpy as np
import nyata
from mathutils import Matrix, Vector as V, noise

TEX = {}


def link(o):
    bpy.context.collection.objects.link(o)
    return o


def pbr(root, name, scale, tint=(1, 1, 1), rough=1., wet=0., mix=.55):
    """Bahan dari tekstur asli, diwarnai supaya senada malam. mix = seberapa kuat warnanya diseragamkan (kesan lukisan)."""
    key = (name, scale, tint, wet, mix)
    if key in TEX:
        return TEX[key]
    d = f"{root}/v5/dl/{name}"
    m = bpy.data.materials.new(name)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    c, mp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale,) * 3
    l.new(c.outputs["Object"], mp.inputs[0])

    def tex(f, data):
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(f"{d}/{f}.jpg", check_existing=True)
        t.projection, t.projection_blend = "BOX", .25
        if data:
            t.image.colorspace_settings.name = "Non-Color"
        l.new(mp.outputs[0], t.inputs[0])
        return t
    a = tex("diff", False)
    bw, r = n.new("ShaderNodeRGBToBW"), n.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .08, .62
    r.color_ramp.elements[0].color = (*(k * .22 for k in tint), 1)
    r.color_ramp.elements[1].color = (*tint, 1)
    x = n.new("ShaderNodeMix")
    x.data_type = "RGBA"
    x.inputs[0].default_value = mix
    l.new(a.outputs[0], bw.inputs[0])
    l.new(bw.outputs[0], r.inputs[0])
    l.new(a.outputs[0], x.inputs[6])
    l.new(r.outputs[0], x.inputs[7])
    l.new(x.outputs[2], b.inputs["Base Color"])
    nm = n.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = .9
    l.new(tex("nor", True).outputs[0], nm.inputs["Color"])
    l.new(nm.outputs[0], b.inputs["Normal"])
    rm = n.new("ShaderNodeMapRange")
    rm.inputs["To Min"].default_value, rm.inputs["To Max"].default_value = .10 if wet else .45 * rough, .55 if wet else rough
    l.new(tex("rough", True).outputs[0], rm.inputs["Value"])
    l.new(rm.outputs[0], b.inputs["Roughness"])
    TEX[key] = m
    return m


def plain(name, color, rough=.8, metal=0., emit=0.):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (*color, 1), rough, metal
    if emit:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*color, 1), emit
    return m


class Build:
    """Kumpulan bidang satu bangunan; digabung per bahan supaya adegannya ringan."""

    def __init__(self, seed=0):
        self.r = random.Random(seed)
        self.parts = {}
        self.potong = []          # (bahan, titik awal, titik akhir, muka awal, muka akhir) tiap potongan

    def add(self, mat, v, f, m=None):
        P, F = self.parts.setdefault(mat, ([], []))
        k = len(P)
        P += [tuple(m @ V(p)) if m else tuple(p) for p in v]
        n = len(F)
        F += [tuple(i + k for i in q) for q in f]
        self.potong.append((mat, k, len(P), n, len(F)))

    def buang_melayang(self, celah=.17):
        """Buang potongan yang tidak tersambung ke tanah lewat potongan lain."""
        if len(self.potong) < 2:
            return 0
        K = np.array([[f(np.array(self.parts[m][0][a:b]), 0) for f in (np.min, np.max)] for m, a, b, _, _ in self.potong])
        lo, hi = K[:, 0] - celah, K[:, 1] + celah
        aman = K[:, 0, 2] < .6
        antre = list(np.flatnonzero(aman))
        while antre:
            i = antre.pop()
            baru = ~aman & (lo <= hi[i]).all(1) & (hi >= lo[i]).all(1)
            aman |= baru
            antre += list(np.flatnonzero(baru))
        hapus = {}
        for (m, _, _, c, d), ok in zip(self.potong, aman):
            if not ok:
                hapus.setdefault(m, set()).update(range(c, d))
        for m, q in hapus.items():
            self.parts[m][1][:] = [f for i, f in enumerate(self.parts[m][1]) if i not in q]
        return int((~aman).sum())

    def box(self, mat, c, s, rot=None, rough=0.):
        """Balok; rough > 0 membuat sudutnya terkikis."""
        x, y, z = (k / 2 for k in s)
        j = lambda: self.r.uniform(-rough, rough)
        v = [(sx * x + j(), sy * y + j(), sz * z + j()) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        m = Matrix.Translation(c) @ (rot or Matrix())
        self.add(mat, v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m)

    def tube(self, mat, a, b, r0, r1, seg=14, jag=0.):
        """Silinder dari a ke b; jag > 0 membuat ujung atasnya patah."""
        a, b = V(a), V(b)
        q = (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
        h = (b - a).length
        v = []
        for k in range(4):
            t = k / 3
            for i in range(seg):
                an = 2 * math.pi * i / seg
                r = r0 + (r1 - r0) * t
                z = h * t + (self.r.uniform(-jag, jag) if k == 3 else 0)
                v.append((r * math.cos(an), r * math.sin(an), z))
        f = [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for k in range(3) for i in range(seg)]
        f += [tuple(range(3 * seg, 4 * seg)), tuple(range(seg - 1, -1, -1))]
        self.add(mat, v, f, Matrix.Translation(a) @ q)

    def done(self, name, loc=(0, 0, 0), yaw=0., tilt=(0, 0), scale=1.):
        if name != "puing":
            print("MELAYANG dibuang", name, self.buang_melayang(), "dari", len(self.potong), flush=True)
        root = link(bpy.data.objects.new(name, None))
        for mat, (v, f) in self.parts.items():
            me = bpy.data.meshes.new(name)
            me.from_pydata(v, [], f)
            me.materials.append(mat)
            o = link(bpy.data.objects.new(name, me))
            o.parent = root
        root.location, root.rotation_euler, root.scale = loc, (tilt[0], tilt[1], yaw), (scale,) * 3
        return root


def roof(B, M, w, d, z, rise, over=1.1, curl=.55, hole=0., seed=0, gap=.24):
    """Atap pelana bersudut melengkung ke atas, ditutup barisan genteng bulat. hole = bagian yang runtuh (0..1)."""
    W, D = w / 2 + over, d / 2 + over
    S = V((seed * 7.3, seed * 3.1, 0))

    def surf(x, s, t):
        """s = sisi (+1/-1), t = 0 di bubungan, 1 di tepi."""
        u = abs(x) / W
        y = s * D * t
        zz = z + rise * max(0, 1 - t) ** 1.55 + curl * (u ** 3.2) * (t ** 1.6)
        return V((x * (1 + .04 * t), y, zz))

    def alive(x, s, t):
        if hole <= 0:
            return True
        k = noise.noise(V((x * .42, s * 4 + t * 2.1, 0)) + S) * .5 + .5
        return k > hole * (.55 + .75 * abs(x) / W)
    n = int(2 * W / gap)
    rows = 11
    for s in (1, -1):
        for i in range(n):
            x = -W + (i + .5) * gap * (2 * W / (n * gap))
            for j in range(rows):
                t0, t1 = j / rows, (j + 1.12) / rows
                if not alive(x, s, (t0 + t1) / 2):
                    if B.r.random() < .30 and j % 3 == 0:      # usuk kayu terlihat di bagian yang bolong
                        B.tube(M["wood"], surf(x, s, t0) - V((0, 0, .16)), surf(x, s, min(1, t0 + .30)) - V((0, 0, .16)), .045, .045, 6)
                    continue
                slip = B.r.uniform(0, .05) if hole else 0
                a, b = surf(x, s, min(1, t0 + slip)), surf(x, s, min(1.03, t1 + slip))
                # genteng bulat di atas genteng datar
                ax = (b - a).normalized()
                side = V((1, 0, 0))
                up = side.cross(ax) * (1 if s < 0 else -1)
                r = gap * .30
                v = []
                for p, k in ((a, .96), (b, 1.06)):
                    for q in range(6):
                        an = math.pi * q / 5
                        v.append(p + side * (r * k * math.cos(an)) + up * (r * k * math.sin(an) + .03))
                B.add(M["tile"], v, [(q, q + 1, q + 7, q + 6) for q in range(5)] + [tuple(range(6, 12))])
                h = gap / 2
                B.add(M["tile2"], [a - side * h, a + side * h, b + side * h, b - side * h], [(0, 1, 2, 3)])
    # bubungan dan hiasan ujung
    top = z + rise + .10
    k = 12
    for i in range(k):
        x0, x1 = -W + 2 * W * i / k, -W + 2 * W * (i + 1) / k
        xm = (x0 + x1) / 2
        if hole and not alive(xm, 1, .05):
            continue
        lift = .50 * (abs(xm) / W) ** 4
        B.box(M["tile2"], (xm, 0, top + lift), (x1 - x0 + .03, .30, .34), rough=.015)
        B.box(M["tile"], (xm, 0, top + lift + .21), (x1 - x0 + .03, .40, .08), rough=.01)
    for sx in (-1, 1):
        if alive(sx * W * .97, 1, .05):      # ujung bubungan hanya ada bila atap di bawahnya masih ada
            for q in range(5):
                a = q / 4
                B.box(M["tile2"], (sx * (W - .10 + .16 * math.sin(a * 2.2)), 0, top + .62 + .30 * q * .55), (.30 - .045 * q, .22, .26), Matrix.Rotation(sx * -.35 * a, 4, "Y"), .02)


def hall(M, bays=5, bw=2.6, deep=5.0, h=4.2, ruin=.4, storeys=1, seed=1):
    """Balai kayu di atas alas batu: tiang, balok, konsol, dinding yang tinggal sebagian, atap."""
    B = Build(seed)
    w = bays * bw
    for i, (g, z) in enumerate(((1.5, .20), (1.1, .56), (.75, .90))):      # alas bertingkat
        B.box(M["stone"], (0, 0, z - .10), (w + 2 * g, deep + 2 * g, .40), rough=.02)
    for i in range(5):
        B.box(M["stone"], (0, -(deep / 2 + 1.75 - .30 * i), .10 + .18 * i), (3.0, .36, .20), rough=.02)
    base = 1.05
    for st in range(storeys):
        k = .74 ** st
        W, D, H = w * k, deep * k, h * (.80 if st else 1)
        for i in range(bays + 1):
            x = -W / 2 + W * i / bays
            for s in (-1, 1):
                broken = B.r.random() < ruin * .75 and st == storeys - 1
                top = base + (H * B.r.uniform(.25, .72) if broken else H)
                B.tube(M["pillar"], (x, s * D / 2, base), (x + (B.r.uniform(-.1, .1) if broken else 0), s * D / 2, top), .19 * k ** .5, .165 * k ** .5, jag=.20 if broken else 0)
                B.tube(M["stone"], (x, s * D / 2, base - .02), (x, s * D / 2, base + .16), .32, .26)
                if not broken:
                    for q in range(3):      # konsol bertumpuk
                        B.box(M["wood"], (x, s * (D / 2 + .10 * q), base + H - .42 + .17 * q), (.42 + .26 * q, .26 + .16 * q, .11), rough=.01)
        for i in range(bays):
            x = -W / 2 + W * (i + .5) / bays
            for s in (-1, 1):
                if B.r.random() > ruin * .55:
                    B.box(M["paint"], (x, s * D / 2, base + H - .62), (W / bays, .20, .30), Matrix.Rotation(B.r.uniform(-.05, .05) * ruin * 3, 4, "Y"), .01)
                if s > 0 and B.r.random() > ruin * .8 or i in (0, bays - 1) and B.r.random() > ruin:      # dinding yang runtuh sebagian
                    P = [(H - .8) * min(1, max(.10, 1 - ruin * 1.3 * B.r.random() - ruin * .5 * abs(q / 7 - .5))) for q in range(7)]
                    tembok(B, M["wall"], x, s * D / 2, base, W / bays + .01, P, H - .8, seed * 31 + i * 7 + st)
        roof(B, M, W, D, base + H - .06, 1.55 * k ** .5, over=1.25 * k ** .5, hole=ruin if st == storeys - 1 else ruin * .55, seed=seed + st)
        base += H + 1.0 * k
    return B


def tembok(B, mat, x, y, z, w, P, penuh, benih, n=52):
    """Tembok runtuh satu ruang: tepi atasnya patah tidak beraturan mengikuti tinggi P, dengan tebal dan bibir yang terkikis."""
    r = random.Random(benih)
    P = [(P[max(0, k - 1)] + 2 * P[k] + P[min(len(P) - 1, k + 1)]) / 4 for k in range(len(P))]      # tidak ada puncak lancip
    T, bata = [], 0.
    for k in range(n + 1):
        u = k / n * (len(P) - 1)
        a = min(int(u), len(P) - 2)
        t = u - a
        t = t * t * (3 - 2 * t)
        h = P[a] * (1 - t) + P[a + 1] * t
        if h < penuh * .97:                             # bagian yang masih utuh tetap rata sampai ke balok
            if k % 3 == 0 or r.random() < .2:
                bata = r.choice((-.20, -.11, 0, 0, .09, .17))      # sisa bata yang lepas satu-satu
            h += bata + .34 * noise.noise(V((k * .31, benih, 0))) + .10 * noise.noise(V((k * 1.3, benih, 4))) + r.uniform(-.03, .03)
        T.append(max(.16, min(penuh, h)))
    v, f = [], []
    for k, h in enumerate(T):
        px, g = x - w / 2 + w * k / n, .080
        c = r.uniform(.012, .040) if h < penuh * .97 else 0
        v += [(px, y - g, z), (px, y - g, z + h - c * 1.6), (px, y - g + c + .012, z + h), (px, y + g - c - .012, z + h + r.uniform(-.02, .02) * (c > 0)), (px, y + g, z + h - c * 1.6), (px, y + g, z)]
    for k in range(n):
        a, b = k * 6, k * 6 + 6
        f += [(a + q, b + q, b + q + 1, a + q + 1) for q in range(5)]
    f += [tuple(range(5, -1, -1)), tuple(range(n * 6, n * 6 + 6))]
    B.add(mat, v, f)


def gate(M, w=7.5, h=6.2, seed=3, ruin=.3):
    """Pailou: gapura tiga lengkung, satu sisi atapnya runtuh."""
    B = Build(seed)
    X = (-w / 2, -w / 5.2, w / 5.2, w / 2)
    for i, x in enumerate(X):
        hh = h if i in (1, 2) else h * .72
        broken = i == 3 and ruin > .2
        B.tube(M["pillar"], (x, 0, 0), (x + (.12 if broken else 0), 0, hh * (.55 if broken else 1)), .27, .24, 18, .25 if broken else 0)
        B.box(M["stone"], (x, 0, .42), (.86, 1.30, .84), rough=.03)
        B.box(M["stone"], (x, 0, .95), (.62, .92, .24), rough=.02)
    B.box(M["paint"], (0, 0, h - .55), (X[2] - X[1] + .5, .30, .52), rough=.01)
    B.box(M["paint"], (0, 0, h - 1.45), (X[2] - X[1] + .3, .24, .34), rough=.01)
    B.box(M["lak"], (0, -.16, h - .98), (1.72, .10, .64), rough=.004)                 # papan nama: lak gelap berbingkai emas
    for dz in (-.31, .31):
        B.box(M["gold"], (0, -.20, h - .98 + dz), (1.86, .14, .07), rough=.006)
    for dx in (-.895, .895):
        B.box(M["gold"], (dx, -.20, h - .98), (.07, .14, .66), rough=.006)
    for dz in (-.235, .235):
        B.box(M["gold"], (0, -.215, h - .98 + dz), (1.60, .012, .012))
    B.box(M["paint"], ((X[0] + X[1]) / 2, 0, h * .72 - .5), (X[1] - X[0] + .3, .26, .42), rough=.01)
    B.box(M["paint"], ((X[2] + X[3]) / 2 + .1, .1, h * .50), (X[3] - X[2] + .1, .24, .40), Matrix.Rotation(.30, 4, "Y"), .01)
    A = Build(seed + 1)
    A.parts, A.potong = B.parts, B.potong
    roof(A, M, X[2] - X[1] + .4, .9, h - .10, .75, over=.72, curl=.42, hole=ruin * .4, seed=seed, gap=.20)
    C = Build(seed + 2)
    roof(C, M, X[1] - X[0], .8, h * .72 - .15, .60, over=.55, curl=.36, hole=ruin * .9, seed=seed + 5, gap=.20)
    for mat, a, b, c, d in C.potong:
        v, f = C.parts[mat]
        A.add(mat, [(p[0] + (X[0] + X[1]) / 2, p[1], p[2]) for p in v[a:b]], [tuple(i - a for i in q) for q in f[c:d]])
    return A


def rubble(M, n, xr, yr, seed=5, ok=lambda x, y: True):
    B = Build(seed)
    for _ in range(n):
        x, y = B.r.uniform(*xr), B.r.uniform(*yr)
        if not ok(x, y):
            continue
        s = B.r.uniform(.08, .42) ** 1.15
        rot = Matrix.Rotation(B.r.uniform(0, 6.3), 4, "Z") @ Matrix.Rotation(B.r.uniform(-.5, .5), 4, "X")
        B.box(M[B.r.choice(("stone", "stone", "tile2", "wall"))], (x, y, s * .18), (s, s * B.r.uniform(.5, 1), s * B.r.uniform(.3, .7)), rot, s * .13)
    return B


def mountains(y, width, height, color, seed, base=-2., rows=26):
    """Satu lapis gunung karst: puncak curam ala lukisan tinta, tepinya jelas, kakinya memudar ke kabut."""
    r = random.Random(seed)
    peaks = [(r.uniform(-width / 2, width / 2), r.uniform(.35, 1.) * height, r.uniform(.045, .10) * width) for _ in range(9)]
    nx = 240
    v = []
    for j in range(rows + 1):
        t = j / rows
        for i in range(nx + 1):
            x = -width / 2 + width * i / nx
            h = max(p[1] * math.exp(-abs((x - p[0]) / p[2]) ** 2.1) for p in peaks)
            h += .10 * height * (noise.noise(V((x * 5 / width * 3, seed, 0))) + .6 * noise.noise(V((x * 60 / width, seed, 1))) + .35 * noise.noise(V((x * 170 / width, seed, 2))))
            z = base + max(.3, h) * t
            v.append((x, y - 2.2 * t + 1.6 * noise.noise(V((x * .22, z * .30, seed))) + .8 * noise.noise(V((x * .7, z * .9, seed))), z))
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(rows) for i in range(nx)]
    me = bpy.data.meshes.new("gunung")
    me.from_pydata(v, [], f)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    m = plain("gunung", color, .95)
    n, l = m.node_tree.nodes, m.node_tree.links
    c, s, q, x = (n.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "MapRange", "Mix"))
    t = n.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = .35, 8
    q.inputs["From Min"].default_value, q.inputs["From Max"].default_value = base, base + height * .62
    x.data_type = "RGBA"
    x.inputs[6].default_value, x.inputs[7].default_value = (*(min(1, k * 2.6 + .03) for k in color), 1), (*color, 1)
    l.new(c.outputs["Object"], s.inputs[0])
    l.new(c.outputs["Object"], t.inputs["Vector"])
    l.new(s.outputs["Z"], q.inputs["Value"])
    l.new(q.outputs[0], x.inputs[0])
    l.new(x.outputs[2], n["Principled BSDF"].inputs["Base Color"])
    l.new(x.outputs[2], n["Principled BSDF"].inputs["Emission Color"])
    n["Principled BSDF"].inputs["Emission Strength"].default_value = .32
    me.materials.append(m)
    return link(bpy.data.objects.new("gunung", me))


def moon(loc, r, strength=2.6):
    """Bulan bertekstur kawah halus dengan lingkar cahaya."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=r, location=loc)
    o = bpy.context.object
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    m = plain("bulan", (0, 0, 0), 1.)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    c, t, k = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Distortion"].default_value = 1.7 / r * 2.2, 7, .6
    k.color_ramp.elements[0].position, k.color_ramp.elements[1].position = .36, .62
    k.color_ramp.elements[0].color, k.color_ramp.elements[1].color = (.42, .47, .62, 1), (1, .95, .84, 1)
    l.new(c.outputs["Object"], t.inputs["Vector"])
    l.new(t.outputs[0], k.inputs[0])
    l.new(k.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    b.inputs["Specular IOR Level"].default_value = 0
    o.data.materials.append(m)
    # lingkar cahaya
    g = bpy.data.materials.new("cincin")
    g.surface_render_method = "BLENDED"
    n, l = g.node_tree.nodes, g.node_tree.links
    n.clear()
    c, d, q, p, e, tr, ad, out = (n.new("ShaderNode" + k) for k in ("TexCoord", "VectorMath", "MapRange", "Math", "Emission", "BsdfTransparent", "AddShader", "OutputMaterial"))
    d.operation, p.operation = "LENGTH", "POWER"
    q.inputs["From Min"].default_value, q.inputs["From Max"].default_value, q.inputs["To Max"].default_value, q.inputs["To Min"].default_value = 1, .22, 1, 0
    p.inputs[1].default_value = 2.6
    e.inputs[0].default_value = (.42, .58, 1, 1)
    l.new(c.outputs["Object"], d.inputs[0])
    l.new(d.outputs["Value"], q.inputs["Value"])
    l.new(q.outputs[0], p.inputs[0])
    l.new(p.outputs[0], e.inputs[1])
    l.new(e.outputs[0], ad.inputs[0])
    l.new(tr.outputs[0], ad.inputs[1])
    l.new(ad.outputs[0], out.inputs[0])
    bpy.ops.mesh.primitive_circle_add(vertices=96, fill_type="NGON", radius=1, location=V(loc) + V((0, -r * .9 - .5, 0)), rotation=(math.pi / 2, 0, 0))
    h = bpy.context.object
    h.scale = (r * 4.2,) * 3
    h.data.materials.append(g)
    return o


def sky(y, low, mid, high, strength=.55, w=900, h=340):
    m = plain("langit", (0, 0, 0), 1.)
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    c, s, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    t, mx = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMix")
    e = r.color_ramp.elements
    e[0].color, e[1].color, e[1].position = (*low, 1), (*high, 1), .31
    e.new(.13).color = (*mid, 1)
    l.new(c.outputs["Generated"], s.inputs[0])
    l.new(s.outputs["Z"], r.inputs[0])
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (3.1, 1, 14)
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Distortion"].default_value = 1.6, 9, .8
    l.new(c.outputs["Generated"], mp.inputs[0])
    l.new(mp.outputs[0], t.inputs["Vector"])
    q = n.new("ShaderNodeMapRange")
    q.inputs["From Min"].default_value, q.inputs["From Max"].default_value, q.inputs["To Max"].default_value = .52, .78, .34
    l.new(t.outputs[0], q.inputs["Value"])
    mx.data_type = "RGBA"
    mx.inputs[7].default_value = (*(min(1, k * 2.4 + .05) for k in mid), 1)
    l.new(q.outputs[0], mx.inputs[0])
    l.new(r.outputs[0], mx.inputs[6])
    l.new(mx.outputs[2], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    me = bpy.data.meshes.new("langit")
    me.from_pydata([(-w / 2, y, -8), (w / 2, y, -8), (w / 2, y, h - 8), (-w / 2, y, h - 8)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    return link(bpy.data.objects.new("langit", me))


def stars(y, n, w, z, seed=2):
    r = random.Random(seed)
    v, f = [], []
    for _ in range(n):
        x, h, s = r.uniform(-w, w), r.uniform(*z), .05 + .16 * r.random() ** 5
        k = len(v)
        v += [(x - s, y, h), (x, y, h - s), (x + s, y, h), (x, y, h + s)]
        f.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new("bintang")
    me.from_pydata(v, [], f)
    me.materials.append(plain("bintang", (.80, .88, 1), 1, 0, 2.2))
    return link(bpy.data.objects.new("bintang", me))


def fog(center, size, density, color, low=0., high=6., aniso=.55, pudar=None):
    """Kabut yang tebal di bawah dan menipis ke atas."""
    m = bpy.data.materials.new("kabut")
    nt = m.node_tree
    n, l = nt.nodes, nt.links
    n.clear()
    v, out, g, s, r, t, k = (n.new("ShaderNode" + x) for x in ("VolumeScatter", "OutputMaterial", "NewGeometry", "SeparateXYZ", "MapRange", "TexNoise", "Math"))
    v.inputs["Color"].default_value, v.inputs["Anisotropy"].default_value = (*color, 1), aniso
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = low, high
    r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = density, density * .12
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = .16, 3
    k.operation = "MULTIPLY"
    l.new(g.outputs["Position"], s.inputs[0])
    l.new(s.outputs["Z"], r.inputs["Value"])
    l.new(g.outputs["Position"], t.inputs["Vector"])
    m2 = n.new("ShaderNodeMapRange")
    m2.inputs["From Min"].default_value, m2.inputs["From Max"].default_value, m2.inputs["To Min"].default_value, m2.inputs["To Max"].default_value = .35, .65, .35, 1.6
    l.new(t.outputs[0], m2.inputs["Value"])
    l.new(r.outputs[0], k.inputs[0])
    l.new(m2.outputs[0], k.inputs[1])
    hasil = k.outputs[0]
    if pudar:                                             # (y tanpa kabut, y berkabut penuh)
        p, q = n.new("ShaderNodeMapRange"), n.new("ShaderNodeMath")
        p.interpolation_type, q.operation = "SMOOTHSTEP", "MULTIPLY"
        p.inputs["From Min"].default_value, p.inputs["From Max"].default_value = pudar
        l.new(s.outputs["Y"], p.inputs["Value"])
        l.new(hasil, q.inputs[0])
        l.new(p.outputs[0], q.inputs[1])
        hasil = q.outputs[0]
    l.new(hasil, v.inputs["Density"])
    l.new(v.outputs[0], out.inputs["Volume"])
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    bpy.context.object.scale = size
    bpy.context.object.data.materials.append(m)


def lamp(kind, loc, to, color, e, size, vol=0.):
    d = bpy.data.lights.new("l", kind)
    d.energy, d.color, d.volume_factor = e, color, vol
    if kind == "SUN":
        d.angle = size
    elif kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    o = link(bpy.data.objects.new("l", d))
    o.location, o.rotation_euler = loc, (V(to) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def palette(root):
    return dict(tile=pbr(root, "grey_roof_tiles_02", .9, (.09, .15, .26), mix=.80), tile2=pbr(root, "lichen_rock", .8, (.07, .11, .20), mix=.75),
                stone=pbr(root, "large_sandstone_blocks_01", .35, (.30, .36, .50), mix=.60), wall=pbr(root, "damaged_plaster", .45, (.48, .46, .50), mix=.45),
                pillar=pbr(root, "damaged_plaster", .55, (.36, .055, .045), mix=.82), paint=pbr(root, "damaged_plaster", .6, (.045, .20, .26), mix=.78),
                wood=pbr(root, "lichen_rock", 1.1, (.13, .085, .070), mix=.85), gold=plain("emas", (.62, .38, .13), .42, .9), lak=plain("lak", (.030, .012, .012), .35),
                ground=pbr(root, "cobblestone_floor_08", .30, (.17, .22, .34), wet=1., mix=.62), rock=pbr(root, "marble_cliff_03", .22, (.16, .20, .32), mix=.65))


def world(root, y0, y1):
    """Seluruh pelataran dari y0 (di belakang kamera) ke y1 (balai utama)."""
    M = palette(root)
    s = bpy.context.scene
    bg = s.world.node_tree.nodes["Background"]
    for l in list(bg.inputs[0].links):
        s.world.node_tree.links.remove(l)
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.050, .085, .22, 1), .50
    # pelataran batu basah dengan genangan
    me = bpy.data.meshes.new("lantai")
    nx, ny = 90, 160
    X, Y = 60, (y0 + 12) - (y1 - 40)
    v = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -X / 2 + X * i / nx, y0 + 12 - Y * j / ny
            v.append((x, y, nyata.jalan(x) * .035 * noise.noise(V((x * .5, y * .5, 3))) - .035 + max(0, abs(x) - 11) * .10 * (1 + noise.noise(V((x * .2, y * .2, 0))))))
    me.from_pydata(v, [], [(j * (nx + 1) + i, (j + 1) * (nx + 1) + i, (j + 1) * (nx + 1) + i + 1, j * (nx + 1) + i + 1) for j in range(ny) for i in range(nx)])
    me.materials.append(M["ground"])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    link(bpy.data.objects.new("lantai", me))
    mid = (y0 + y1) / 2
    # balai utama di ujung, dua balai samping, gapura, menara miring
    hall(M, 7, 2.7, 7.0, 4.8, .34, 2, 4).done("balai", (0, y1 - 6, 0), math.pi)
    hall(M, 4, 2.5, 4.6, 3.9, .62, 1, 7).done("kiri", (-9.6, mid - 3, 0), math.pi / 2, (0, .02))
    hall(M, 4, 2.5, 4.6, 3.9, .50, 1, 12).done("kanan", (9.8, mid + 2, 0), -math.pi / 2, (.02, 0))
    hall(M, 3, 2.4, 4.4, 3.8, .78, 1, 21).done("kiri2", (-8.8, y0 - 3, 0), math.pi / 2 + .12)
    G = gate(M, 9.4)
    G.done("gapura", (0, y0 - 5.2, 0), math.pi)       # kamera melewatinya di awal adegan
    cu = bpy.data.curves.new("papan", "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = "HOK BANDUNG", .34, .015, "CENTER", "CENTER"
    cu.font = bpy.data.fonts.load(root + "/assets/fonts/Anton-400.ttf")
    cu.materials.append(plain("ukir", (.95, .62, .24), .32, .85, .10))
    o = link(bpy.data.objects.new("papan", cu))
    o.location, o.rotation_euler = (0, y0 - 5.2 + .225, 6.2 - .98), (math.pi / 2, 0, math.pi)
    o = link(bpy.data.objects.new("papan belakang", cu))      # sisi dalam gapura terlihat saat hero berjalan pulang
    o.location, o.rotation_euler = (0, y0 - 5.2 + .095, 6.2 - .98), (math.pi / 2, 0, 0)
    hall(M, 3, 1.9, 4.6, 3.3, .30, 3, 9).done("menara", (15.5, y1 - 12, .6), math.pi + .3, (0, -.055), 1.05)
    rubble(M, 420, (-9, 9), (y1 - 4, y0 + 6), 5, lambda x, y: abs(x) > 1.7 + .5 * math.sin(y * .7)).done("puing")
    B = Build(33)      # tiang roboh dan tiang patah di tepi jalan
    for x, y, a in ((-3.6, y0 - 2.5, .5), (4.2, mid - 4, -.7), (-4.4, mid - 7, 1.0)):
        d = V((math.cos(a), math.sin(a), 0)) * 1.9
        B.tube(M["pillar"], V((x, y, .24)) - d, V((x, y, .30)) + d, .24, .22, 16, .12)
    for i in range(6):
        for sx in (-1, 1):
            y = y0 - 1 - i * (y0 - y1 - 6) / 6
            hh = B.r.uniform(.5, 2.6)
            B.box(M["stone"], (sx * 2.9, y, .16), (.66, .66, .32), rough=.03)
            B.tube(M["stone"], (sx * 2.9, y, .3), (sx * 2.9, y, .3 + hh), .20, .17, 14, .14)
    B.done("tiang")
    # gunung berlapis: makin jauh makin pudar kebiruan
    far = y1 - 118
    bulan = V((-15, far, 57))
    nyata.langit(root, bulan - V((0, mid, 0)))
    arah = bulan - V((0, mid, 0))
    nyata.gunung(root, (0, mid), arah)
    nyata.bulan(root, V((0, mid, 0)) + arah * 14, 7.5 * 14, (0, mid, 1.5))      # lebih jauh dari gunung terjauh
    nyata.hiasi(root, y0, y1)
    fog((0, (y0 + y1) / 2, 6), (90, y0 - y1 + 50, 16), .011, (.62, .76, 1), 0, 5)      # hanya di pelataran; gunung jauh memudar lewat warnanya
    lamp("SUN", (-15, far, 57), (0, mid, 0), (.58, .74, 1), 3.6, .02, .9)            # cahaya bulan dari belakang
    lamp("SUN", (14, y0 + 30, 26), (0, mid, 0), (.40, .50, .95), .42, .6)             # isi lembut dari depan
    for x, y, z, e in ((-7.2, mid - 3, 1.9, 130), (7.6, mid + 1, 1.8, 110), (0, y1 - 3.4, 2.2, 260)):      # sisa api di dalam bangunan
        lamp("POINT", (x, y, z), (x, y, 0), (1, .42, .13), e, .35, .5)
    return M
