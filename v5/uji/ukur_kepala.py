"""Arah paruh saat bertengger, isi bola mata, dan apa yang menutupi mata. Tanpa render."""
import collections
import math

import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

bpy.ops.wm.open_mainfile(filepath="C:/Users/Iqbal/Documents/kic2026-trailer/v5/hasil/v5l/Garuda-v5l.blend", use_scripts=False)
s = bpy.context.scene
g, rig = bpy.data.objects["Garuda"], bpy.data.objects["Garuda_Rig"]
me = g.data
nama = [m.name for m in me.materials]
muka = collections.defaultdict(list)
for p in me.polygons:
    muka[nama[p.material_index]].append(tuple(p.vertices))


def pulau(F):
    induk = {}

    def akar(i):
        while induk.setdefault(i, i) != i:
            induk[i] = induk[induk[i]]
            i = induk[i]
        return i
    for f in F:
        for i in f[1:]:
            induk[akar(i)] = akar(f[0])
    G = collections.defaultdict(list)
    for i in list(induk):
        G[akar(i)].append(i)
    return list(G.values())


P0 = np.array([v.co[:] for v in me.vertices])
for n in ("Iris", "Paruh", "Kulit"):
    for q in sorted(pulau(muka[n]), key=len, reverse=True)[:8]:
        x = P0[q]
        print("PULAU", n, len(q), "tengah", x.mean(0).round(3), "ukuran", np.ptp(x, axis=0).round(3))
semua = BVHTree.FromPolygons([V(p) for p in P0], [tuple(p.vertices) for p in me.polygons])
for q in pulau(muka["Iris"]):
    x = P0[q]
    c = (x.min(0) + x.max(0)) / 2
    r = np.linalg.norm(x - c, axis=1).max()
    kena = collections.Counter()
    for d in (x - c) / np.linalg.norm(x - c, axis=1)[:, None]:
        a, _, i, _ = semua.ray_cast(V(c + d * r * 1.04), V(d), .5)
        kena["terbuka" if a is None else nama[me.polygons[i].material_index]] += 1
    print("MATA", c.round(3), "jari", round(float(r), 3), dict(kena))
# arah paruh dan mata di dunia pada beberapa frame bertengger
b = rig.data.bones["kepala"]
for f in (413, 430, 436, 444, 460, 480, 503):
    s.frame_set(f)
    m = rig.matrix_world @ rig.pose.bones["kepala"].matrix @ b.matrix_local.inverted()
    q = m.to_quaternion()
    d = q @ V((0, 1, 0))
    badan = (rig.matrix_world @ rig.pose.bones["badan"].matrix @ rig.data.bones["badan"].matrix_local.inverted()).to_quaternion() @ V((0, 1, 0))
    print("KEPALA", f, "paruh naik", round(math.degrees(math.asin(d.z)), 1), "arah", round(math.degrees(math.atan2(d.x, d.y)), 1), "| badan naik", round(math.degrees(math.asin(badan.z)), 1), "arah", round(math.degrees(math.atan2(badan.x, badan.y)), 1),
          "| leher", [round(math.degrees(rig.pose.bones[n].rotation_quaternion.angle), 1) for n in ("leher1", "leher2", "kepala")])
