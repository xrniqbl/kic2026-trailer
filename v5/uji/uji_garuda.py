"""Uji Garuda tanpa merender: gerak tiap 1/60 detik (loncatan dan sentakan ujung sayap, kepala, badan), serta tabrakan dengan rangka, layar, dan dek stage.

Pakai: blender -b --factory-startup --python v5/uji/uji_garuda.py -- <folder_proyek>
"""
import sys

R = sys.argv[sys.argv.index("--") + 1]
sys.path[:0] = [R + "/v5/scripts", R + "/v3/scripts", R + "/blender"]
import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

import assets as A
import garuda as GA
import venue3d as VN

A.reset()
VN.crowd = lambda *a, **k: (lambda f: None)
VN.build_stage(R, "stage")
B = [o for o in bpy.data.objects if o.type == "MESH" and o.name.split(".")[0] not in ("beam", "fog", "pool", "floor", "pit", "seam", "sign") and not o.name.startswith("trophy")]
dg = bpy.context.evaluated_depsgraph_get()
T = {}
for o in B:
    e = o.evaluated_get(dg)
    m = e.to_mesh()
    if len(m.polygons):
        T[o.name] = BVHTree.FromPolygons([e.matrix_world @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons])
    e.to_mesh_clear()
rig, o, g, _ = GA.pasang(1)
s = bpy.context.scene
titik = {"badan": ("badan", V((0, 0, 0))), "kepala": ("kepala", V((0, 1.7, .4)))}
for n in ("p9Ru", "p9Lu", "p2Ru", "ekor6u", "juntai0_8", "juntai2_8", "kakiR"):
    titik[n] = (n, GA.V(rig.data.bones[n].head_local))
X = {k: [] for k in titik}
for j in range(int(GA.DURASI * 60)):
    f = j * .4 + 1
    s.frame_set(int(f), subframe=f % 1)
    for k, (n, p) in titik.items():
        X[k].append(tuple(rig.matrix_world @ (rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted() @ p)))
for k, x in X.items():
    x = np.array(x)
    v = np.diff(x, axis=0) * 60
    a = np.linalg.norm(np.diff(v, axis=0), axis=1) * 60
    m = np.array([np.median(a[max(0, i - 8):i + 9]) for i in range(len(a))])
    r = a / (m + 6)
    print("GERAK", k, "laju maks", round(float(np.linalg.norm(v, axis=1).max()), 1), "m/dtk | percepatan maks", round(float(a.max())), "| sentakan terhadap sekitarnya", round(float(r.max()), 1), "di", round(float(r.argmax()) / 60, 2), "dtk")
kena, bagian = {}, set()
nama = [v.name for v in o.vertex_groups]
for f in range(6, int(GA.DURASI * 24)):
    s.frame_set(f + 1)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    t = BVHTree.FromPolygons([e.matrix_world @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons])
    e.to_mesh_clear()
    for n, x in T.items():
        h = t.overlap(x)
        if h:
            kena.setdefault(n.split('.')[0].rstrip('0123456789'), []).append(round(f / 24, 2))
            for i in {o.data.polygons[i].vertices[0] for i, _ in h[:40]}:
                b = max(o.data.vertices[i].groups, key=lambda g_: g_.weight)
                bagian.add(nama[b.group])
print("TABRAK", {k: (v[0], v[-1]) for k, v in kena.items()} or "tidak ada")
print("BAGIAN", sorted(bagian)[:40])
