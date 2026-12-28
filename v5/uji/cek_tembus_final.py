"""Garuda terhadap semua benda padat di sekitarnya sepanjang rangkaian Jakarta. Tanpa render."""
import collections
import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
s = bpy.context.scene
g = bpy.data.objects["Garuda"]
nama = [q.name for q in g.vertex_groups]
utama = [nama[max(v.groups, key=lambda q: q.weight).group] if v.groups else "" for v in g.data.vertices]
LEWAT = ("Garuda", "Bara", "Pita", "Serpihan", "Awan", "Cumulus", "Pusaran", "KIC_Cinema", "KIC_BlueHour", "Hembusan", "Gelombang", "Malam |", "GBK | Udara", "Udara", "Kabut", "Sorot")
jumlah, contoh = collections.Counter(), {}
for f in list(range(85, 413, 6)) + list(range(413, 504, 9)):
    s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    e = g.evaluated_get(dg)
    m = e.matrix_world
    P = np.array([m @ v.co for v in e.data.vertices])
    lo, hi = P.min(0) - .3, P.max(0) + .3
    poli = [tuple(p.vertices) for p in e.data.polygons][::2]
    t = BVHTree.FromPolygons([V(p) for p in P], poli)
    for i in dg.object_instances:
        o = i.object
        if o.type != "MESH" or o.name.startswith(LEWAT) or not i.show_self or o.hide_render:
            continue
        w = i.matrix_world
        K = [w @ V(c) for c in o.bound_box]
        if any(max(k[a] for k in K) < lo[a] or min(k[a] for k in K) > hi[a] for a in range(3)) or any(q.type.startswith("VOLUME") or q.type == "PRINCIPLED_VOLUME" for x in o.data.materials if x and x.node_tree for q in x.node_tree.nodes):
            continue
        q = [w @ v.co for v in o.data.vertices]
        F = [tuple(p.vertices) for p in o.data.polygons]
        F = [p for p in F if all(max(q[k][a] for k in p) > lo[a] and min(q[k][a] for k in p) < hi[a] for a in range(3))]
        if not F:
            continue
        kena = t.overlap(BVHTree.FromPolygons(q, F))
        if kena:
            c = collections.Counter(utama[poli[a][0]] for a, _ in kena)
            for k, n in c.items():
                jumlah[(o.name, k)] += 1
            contoh.setdefault(o.name, (f, c.most_common(3)))
print("PERSENTUHAN", len(jumlah))
for n, c in contoh.items(): print("  ", n, "mulai frame", c[0], c[1], "| frame terlibat", max(v for (a, _), v in jumlah.items() if a == n))
