"""kic_stage.py di stage KIC sungguhan dengan Garuda berangka, dijalankan dua kali. Tanpa render.
Memeriksa kecocokan Follow Path, tabrakan burung, ruang kamera, garis pandang, bingkai, dan kemulusan gerak."""
import collections
import math
import runpy
import sys

R = "C:/Users/Iqbal/Documents/kic2026-trailer"
sys.path[:0] = [R + "/v5/scripts", R + "/v3/scripts", R + "/blender"]
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view as wc
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

import assets as A
import garuda as GA
import venue3d as VN

A.reset()
VN.crowd = lambda *a, **k: (lambda f: None)
old, _ = VN.build_stage(R, "stage")
s = bpy.context.scene
old(100)
GA.atur(LAHIR=False, TIBA=7.5, DURASI=10.0)
rig, o, d = GA.bangun()
g = GA.gerakkan(rig, d, 1, 1.0)
rig.name = "Hero_Garuda"
next(x for x in bpy.data.objects if x.name.startswith("trophy3d")).name = "Piala_KIC"
# penonton pengganti: tiang setinggi orang, di tempat penonton film berdiri
me = bpy.data.meshes.new("orang")
v, f = [], []
for i in range(-13, 14):
    for j in range(12):
        x, y, k = i * .75, -7.0 - j * .8, len(v)
        v += [(x + a, y + b, z) for z in (-1.15, .75) for a, b in ((-.2, -.2), (.2, -.2), (.2, .2), (-.2, .2))]
        f += [(k + 4, k + 5, k + 6, k + 7)] + [(k + a, k + (a + 1) % 4, k + 4 + (a + 1) % 4, k + 4 + a) for a in range(4)]
me.from_pydata(v, [], f)
s.collection.objects.link(bpy.data.objects.new("orang", me))
for _ in range(2):
    m = runpy.run_path(R + "/v5/scripts/v5l/kic_stage.py", run_name="__main__")
    print("OBJEK", len(s.objects), "mesh", len(bpy.data.meshes), "aksi", len(bpy.data.actions), "lampu", len(bpy.data.lights))
cam, e = s.camera, bpy.data.objects["Cam_Target"]
lewat = {x.name for x in m["anak"](rig)}
TIPIS = ("beam", "fog", "pool", "Pita", "Bara", "Percik", "Stage udara", "Stage_Flight", "Cam_Path")
B = {}
dg = bpy.context.evaluated_depsgraph_get()
for x in s.objects:
    if x.type == "MESH" and x.name not in lewat and not x.name.startswith(TIPIS):
        q = x.evaluated_get(dg)
        me = q.to_mesh()
        if len(me.polygons):
            B[x.name] = BVHTree.FromPolygons([q.matrix_world @ p.co for p in me.vertices], [tuple(p.vertices) for p in me.polygons])
        q.to_mesh_clear()
kena, C, T, H, Z = collections.defaultdict(list), [], [], [], []
for f in range(1, 241):
    s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    M = cam.matrix_world
    C.append(tuple(M.translation)); T.append(tuple(e.matrix_world.translation)); H.append(tuple(rig.matrix_world.translation)); Z.append(tuple(M.to_quaternion()))
    if True:
        q = o.evaluated_get(dg); me = q.to_mesh()
        P = [q.matrix_world @ p.co for p in me.vertices]
        t = BVHTree.FromPolygons(P, [tuple(p.vertices) for p in me.polygons]); q.to_mesh_clear()
        for n, b in B.items():
            k = len(t.overlap(b))
            if k: kena[n.split(".")[0].rstrip("0123456789")].append((f, k))
        lens = min(((x.find_nearest(M.translation)[3] or 99), n) for n, x in B.items())
        halang = [n for n, b in B.items() for p in (rig.matrix_world.translation, V((0, 0, 1.4))) if (f > 185 or p.z > 3) and n.split(".")[0].rstrip("0123456789") not in ("base", "band", "foot", "inside", "petal", "claw", "bandtext", "emblem", "pod", "podlis", "podline") and b.ray_cast(M.translation, (p - M.translation).normalized(), (p - M.translation).length - .5)[0]]
        W = np.array([tuple(wc(s, cam, p)) for p in P[::200]])
        pi = wc(s, cam, V((0, 0, 1.8))), wc(s, cam, V((0, 0, .7)))
        up = M.to_quaternion() @ V((0, 1, 0)); si = M.to_quaternion() @ V((1, 0, 0))
        if f % 12 == 1 or f > 236:
            D = W[:, 2] > 0
            print("F", f, "mata", [round(x, 1) for x in M.translation], "burung", [round(x, 1) for x in H[-1]], "jarak mesh", round(t.find_nearest(M.translation)[3], 1), "lensa", round(cam.data.lens, 1), "roll", round(math.degrees(math.asin(max(-1, min(1, si.z))))),
                  "x", round(float(W[D, 0].min()), 2), round(float(W[D, 0].max()), 2), "y", round(float(W[D, 1].min()), 2), round(float(W[D, 1].max()), 2), "piala", [(round(p.x, 2), round(p.y, 2)) for p in pi], "benda dekat", round(lens[0], 1), lens[1], "HALANG " + str(halang[:3]) if halang else "")
print("TABRAK", {k: (x[0], x[-1], len(x)) for k, x in kena.items()} or "tidak ada")
C, T, H, Z = (np.array(x) for x in (C, T, H, Z))
for n, X in (("kamera", C), ("sasaran", T), ("burung", H)):
    v = np.linalg.norm(np.diff(X, axis=0), axis=1) * 24; a = np.linalg.norm(np.diff(X, 2, axis=0), axis=1) * 576
    print("GERAK", n, "laju maks", round(float(v.max()), 1), "di", int(v.argmax()) + 1, "| percepatan maks", round(float(a.max())), "di", int(a.argmax()) + 1, "| laju per 20 frame", [round(float(x), 1) for x in v[::10]])
w = np.degrees(2 * np.arccos(np.clip(np.abs((Z[1:] * Z[:-1]).sum(1)), 0, 1)))
print("PUTAR kamera maks", round(float(w.max()), 1), "derajat/frame di", int(w.argmax()) + 1, "| orbit 171-240", round(float(np.degrees(np.ptp(np.unwrap(np.arctan2(C[170:, 1], C[170:, 0])))))), "derajat | akhir burung", H[-1].round(2), "gerak 185-240", np.ptp(H[184:], axis=0).round(2))
