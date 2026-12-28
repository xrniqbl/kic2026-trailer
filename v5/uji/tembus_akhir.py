"""Apakah kertas ending menembus piala: uji irisan mesh tiap gambar 60 fps, dari scene edit."""
import bpy
from mathutils.bvhtree import BVHTree
s = bpy.context.scene
kertas = [o for o in bpy.data.objects if o.name.startswith("kertas") and o.type == "MESH"]
akar = next(o for o in bpy.data.objects if o.name.startswith("trophy3d"))
piala = [o for o in (akar, *akar.children_recursive) if o.type == "MESH"]
print("BENDA", [o.name for o in kertas], len(piala))
K = {}
for j in range(0, 250):
    s.frame_set(1 + int(j * .4), subframe=(j * .4) % 1)
    dg = bpy.context.evaluated_depsgraph_get()
    def pohon(o):
        e = o.evaluated_get(dg); me = e.to_mesh()
        t = BVHTree.FromPolygons([e.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear(); return t
    A = [pohon(o) for o in kertas]
    n = sum(len(a.overlap(pohon(p))) for a in A for p in piala)
    if n: K[j] = n
print("TEMBUS gambar", (min(K), max(K), len(K), max(K.values())) if K else "tidak ada")
