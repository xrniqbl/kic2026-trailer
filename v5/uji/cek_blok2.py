"""Benda jalan (pohon, lampu) terhadap badan gedung, dan daun terhadap videotron. Tanpa render."""
import math, runpy
import bpy, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
runpy.run_path("C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_blok.py", run_name="__main__")
s = bpy.context.scene; bpy.context.view_layer.update()
def pohon(o, z=None):
    m = o.data; P = np.empty(len(m.vertices)*3, "f4"); m.vertices.foreach_get("co", P); P = np.c_[P.reshape(-1,3), np.ones(len(m.vertices))]
    return (P @ np.array(o.matrix_world).T)[:, :3]
G = []
for o in s.objects:
    if o.type == "MESH" and o.name.startswith("Gedung"):
        m = o.data; W = pohon(o)
        G.append((o.name, W.min(0), W.max(0), BVHTree.FromPolygons([V(p) for p in W], [tuple(p.vertices) for p in m.polygons])))
kena = {}
for o in s.objects:
    if o.type != "MESH" or not ("pohon" in o.data.name or "lampu_jalan" in o.data.name): continue
    P = pohon(o); a, b = P.min(0), P.max(0); T = None
    for n, c, d, t in G:
        if (a < d).all() and (c < b).all():
            T = T or BVHTree.FromPolygons([V(p) for p in P], [tuple(p.vertices) for p in o.data.polygons])
            k = len(T.overlap(t))
            if k: kena.setdefault(n, []).append((o.data.name[5:], k, tuple(round(float(x)) for x in o.matrix_world.translation), "atap" if o.parent else "jalan"))
print("KENA", sum(map(len, kena.values())))
for n, k in kena.items(): print("K", n, k[:7])
