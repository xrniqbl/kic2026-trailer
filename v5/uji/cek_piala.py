"""Garuda terhadap piala di stage tiap 1/60 detik, dengan gerak piala dari frame() stage. Tanpa render."""
import sys
R = sys.argv[sys.argv.index("--") + 1]
sys.path[:0] = [R + "/v5/scripts", R + "/v3/scripts", R + "/blender"]
import bpy
from mathutils.bvhtree import BVHTree
import assets as A, garuda as GA, venue3d as VN
A.reset()
VN.crowd = lambda *a, **k: (lambda f: None)
old, _ = VN.build_stage(R, "stage")
P = set()
for a in bpy.data.objects:
    if a.name.startswith("trophy"):
        P |= {o for o in (a, *a.children_recursive) if o.type == "MESH"}
print("PIALA", [(o.name, len(o.data.polygons)) for o in P][:12])
rig, o, g, _ = GA.pasang(1)
s = bpy.context.scene
def pohon(x, dg):
    e = x.evaluated_get(dg); m = e.to_mesh()
    t = BVHTree.FromPolygons([e.matrix_world @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]) if len(m.polygons) else None
    e.to_mesh_clear(); return t
K = {}
for j in range(0, 60 * 5, 2):
    f = j * .4
    s.frame_set(int(f) + 1, subframe=f % 1)
    old(f)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    b = pohon(o, dg)
    n = sum(len(b.overlap(t)) for t in (pohon(p, dg) for p in P) if t)
    if n: K[round(j / 60, 2)] = n
print("KENA PIALA", K or "tidak ada")
