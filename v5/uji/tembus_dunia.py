"""Foto dan kertas lawan bangunan: tiang, gapura, balai, puing."""
import sys
root, act, step = sys.argv[sys.argv.index("--") + 1:][:3]
sys.path[:0] = [root + "/v5/scripts", root + "/v3/scripts", root + "/blender"]
import bpy
from mathutils.bvhtree import BVHTree
name = "kenangan" if act.startswith("kenangan") else act
sys.argv = ["x", "--", root, root + "/v5/uji/kosong", "320", "4", "1"] + ([act[-1]] if name == "kenangan" else []) + ["0", "0"]
mod = __import__(name); mod.main()
B = {}
for o in bpy.data.objects:
    n = o.name.split(".")[0]
    if o.type == "MESH" and n in ("tiang", "gapura", "balai", "kiri", "kanan", "kiri2", "menara", "puing", "lantai", "batu", "bongkah", "tebing", "semak", "ranting", "gulma"):
        p, f = B.setdefault(n, ([], [])); k = len(p)
        p += [o.matrix_world @ v.co for v in o.data.vertices]; f += [tuple(i + k for i in q.vertices) for q in o.data.polygons]
B = {n: BVHTree.FromPolygons(p, f) for n, (p, f) in B.items()}
K = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("kertas", "foto", "arus"))]; R = {}
for q in range(0, mod.N, int(step)):
    bpy.context.scene.frame_set(mod.F0 + q)
    for o in K:
        if o.scale.x < .05 or o.matrix_world.translation.z < -5: continue
        t = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons])
        for n, b in B.items():
            if t.overlap(b): R.setdefault((n, "utama" if o.name.startswith(("foto", "kertas_utama")) else "kecil"), []).append((q, o.name))
for (n, j), v in sorted(R.items()): print("DUNIA", act, j, "x", n, len(v), "kejadian,", len({a for _, a in v}), "foto, frame", v[0][0], "-", v[-1][0])
print("DUNIA", act, "selesai")
