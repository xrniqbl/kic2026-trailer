"""Lama dibanding baru: kaki dan sepatu yang menembus celana, kedua kaki yang bersentuhan, dan letak tangan kanan di peti. Tanpa render."""
import sys

R = "C:/Users/Iqbal/Documents/kic2026-trailer"
sys.path[:0] = [R + "/v5/scripts", R + "/v3/scripts", R + "/blender"]
import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

import musashi as M
import pisah

TANGAN = {}
for nama, F in (("kenangan0", range(30, 282, 4)), ("kenangan1", range(30, 282, 4)), ("tangkap", range(60, 246, 4)), ("kotak", range(45, 408, 4))):
    for versi, d in (("lama", "/v5/cadangan13/"), ("baru", "/v5/")):
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        with bpy.data.libraries.load(f"{R}{d}hero_{nama}.blend") as (a, b):
            b.collections = ["hero"]
        bpy.context.scene.collection.children.link(b.collections[0])
        rig = next(o for o in b.collections[0].objects if o.type == "ARMATURE")
        o = next(o for o in b.collections[0].objects if o.name.startswith("Part3"))
        bagian = {"L": set(), "R": set()}
        isl = M.islands(o)
        badan = set(isl[0])
        for ids in isl[1:]:
            q = [o.data.vertices[i].co for i in ids]
            if max(p.z for p in q) < .5:
                bagian["L" if sum(p.x for p in q) > 0 else "R"].update(ids)
        T = {k: [tuple(f.vertices) for f in o.data.polygons if f.vertices[0] in v] for k, v in {**bagian, "C": badan}.items()}
        T["C"] = [f for f in T["C"] if all(o.data.vertices[i].co.z < .95 for i in f)]
        tembus, silang = [], []
        for f in F:
            bpy.context.scene.frame_set(f)
            P = [V(x) for x in pisah.titik(o)]
            B = {k: BVHTree.FromPolygons(P, t) for k, t in T.items()}
            tembus.append(len(B["L"].overlap(B["C"])) + len(B["R"].overlap(B["C"])))
            silang.append(len(B["L"].overlap(B["R"])))
            if nama == "kotak":
                m = rig.matrix_world @ rig.pose.bones["RightHand"].matrix
                TANGAN.setdefault(f, {})[versi] = np.array(m.translation)
        t, s = np.array(tembus), np.array(silang)
        print("TEMBUS", nama, versi, "| kaki x celana: frame", int((t > 0).sum()), "/", len(t), "median", int(np.median(t)), "maks", int(t.max()), "di", list(F)[int(t.argmax())], "| kaki kiri x kanan: frame", int((s > 0).sum()), "maks", int(s.max()), flush=True)
L = [(round(1000 * float(np.linalg.norm(x["lama"] - x["baru"])), 1), f) for f, x in TANGAN.items() if f > 41 + 236]
print("TANGAN di peti, selisih letak lama-baru mm (frame rig > 277):", max(L))
