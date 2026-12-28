"""Percobaan membuka mata Garuda: bola mata diperbesar dan digeser keluar, helai bulu yang menutupinya dibuang. Hanya mengukur; tidak menyimpan dan tidak merender."""
import collections
import math

import bpy
import bmesh
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

bpy.ops.wm.open_mainfile(filepath="C:/Users/Iqbal/Documents/kic2026-trailer/v5/hasil/v5l/Garuda-v5l.blend", use_scripts=False)
me = bpy.data.objects["Garuda"].data
nama = [m.name for m in me.materials]


def pulau(bm):
    """Kelompok titik tersambung beserta nama bahannya."""
    lihat, L = set(), []
    for v in bm.verts:
        if v in lihat or not v.link_faces:
            continue
        g, antre = [], [v]
        lihat.add(v)
        while antre:
            a = antre.pop()
            g.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in lihat:
                    lihat.add(b)
                    antre.append(b)
        L.append((nama[v.link_faces[0].material_index], g))
    return L


def terlihat(bm, sx):
    """Bagian iris yang terlihat dari arah depan (0-50 derajat ke samping, 0-25 derajat dari bawah), dan penghalangnya."""
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    t = BVHTree.FromBMesh(bm)
    P = [f.calc_center_median() for f in bm.faces if nama[f.material_index] == "Iris" and f.calc_center_median().x * sx > 0]
    out, kena = [], collections.Counter()
    for a in (0, 25, 50):
        for b in (0, 25):
            d = V((sx * math.sin(math.radians(a)) * math.cos(math.radians(b)), math.cos(math.radians(a)) * math.cos(math.radians(b)), -math.sin(math.radians(b))))
            n = 0
            for p in P:
                h = t.ray_cast(p + d * 3, -d, 3.2)
                if h[0] is not None and (h[0] - p).length < .012:
                    n += 1
                elif h[2] is not None:
                    kena[nama[bm.faces[h[2]].material_index]] += 1
            out.append((a, b, round(n / len(P), 2)))
    return out, dict(kena)


bm = bmesh.new()
bm.from_mesh(me)
for sx in (1, -1):
    print("SEBELUM", sx, *terlihat(bm, sx))
for BESAR, KELUAR, LEBAR in ((1.5, .030, .075), (1.8, .045, .095)):
    bm = bmesh.new()
    bm.from_mesh(me)
    L = pulau(bm)
    buang, n = [], collections.Counter()
    for sx in (1, -1):
        arah = V((sx * .57, .82, .024)).normalized()
        mata = [g for m, g in L if m in ("Iris", "Kulit") and 200 < len(g) < 300 and .15 < sum(v.co.x for v in g) / len(g) * sx < .24 and 1.34 < sum(v.co.y for v in g) / len(g) < 1.43]
        iris = max((g for m, g in L if m == "Iris" and sum(v.co.x for v in g) * sx > 0), key=lambda g: max(v.co.x for v in g) - min(v.co.x for v in g))
        c = sum((v.co for v in iris), V()) / len(iris)
        for g in mata:
            for v in g:
                v.co = c + (v.co - c) * BESAR + arah * KELUAR
        c = c + arah * KELUAR
        for m, g in L:
            if m != "Bulu":
                continue
            for v in g:
                d = v.co - c
                if any(0 < d.dot(k) < .55 and (d - k * d.dot(k)).length < LEBAR * .8 for k in (arah, V((sx * .2, .96, -.18)).normalized(), V((sx * .45, .82, -.35)).normalized())):
                    buang += g
                    n[sx] += 1
                    break
        print("MATA", sx, "pusat", [round(q, 3) for q in c], "kelompok mata", len(mata))
    bmesh.ops.delete(bm, geom=list(set(buang)), context="VERTS")
    print("COBA", BESAR, KELUAR, LEBAR, "helai bulu dibuang", dict(n))
    for sx in (1, -1):
        print("   SESUDAH", sx, *terlihat(bm, sx))
