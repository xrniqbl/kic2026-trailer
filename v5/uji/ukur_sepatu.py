"""Arah, kemiringan, dan tinggi telapak sepatu yang terlihat (mesh), bukan tulangnya. Tanpa render.

Pakai: blender -b --factory-startup --python v5/uji/ukur_sepatu.py -- <hero.blend> <awal> <akhir> [...]
"""
import math
import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
for f, x, y in zip(a[::3], a[1::3], a[2::3]):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(f) as (s, d):
        d.collections = ["hero"]
    bpy.context.scene.collection.children.link(d.collections[0])
    rig = next(o for o in d.collections[0].objects if o.type == "ARMATURE")
    o = next(o for o in d.collections[0].objects if o.name.startswith("Part3"))
    nama = {g.index: g.name for g in o.vertex_groups}
    P0 = np.array([tuple(v.co) for v in o.data.vertices])
    sepatu, sol = {}, {}
    for S in ("Left", "Right"):
        k = [v.index for v in o.data.vertices if sum(g.weight for g in v.groups if nama[g.group] in (S + "Foot", S + "ToeBase")) > .9]
        sepatu[S] = np.array(k)
        z = P0[k, 2]
        sol[S] = sepatu[S][z < z.min() + .012]
        q = P0[sol[S], :2]
        w, v = np.linalg.eigh(np.cov((q - q.mean(0)).T))
        d0 = v[:, 1] * np.sign(-v[1, 1])
        b = rig.data.bones
        t = b[S + "ToeBase"].tail_local - b[S + "Foot"].head_local
        print("DIAM", S, "titik", len(k), "sol", len(sol[S]), "arah sepatu mesh", round(math.degrees(math.atan2(d0[0], -d0[1])), 1), "arah tulang", round(math.degrees(math.atan2(t.x, -t.y)), 1), "z sol", round(float(z.min()), 3), "panjang", round(float(np.ptp(q @ d0)), 3))
    H = {S: [] for S in sepatu}
    for g in range(int(x), int(y)):
        bpy.context.scene.frame_set(g)
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = e.to_mesh()
        X = np.empty(len(m.vertices) * 3, "f4")
        m.vertices.foreach_get("co", X)
        X = X.reshape(-1, 3)
        e.to_mesh_clear()
        M = np.array(e.matrix_world)
        X = X @ M[:3, :3].T + M[:3, 3]
        for S in sepatu:
            q = X[sol[S]]
            c = q.mean(0)
            r = P0[sol[S]] - P0[sol[S]].mean(0)
            u, _, vt = np.linalg.svd(r.T @ (q - c))          # putaran kaku terbaik sol dari pose diam
            R = (u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt).T
            k = P0[sol[S], :2]
            w, v = np.linalg.eigh(np.cov((k - k.mean(0)).T))
            d0 = np.r_[v[:, 1] * np.sign(-v[1, 1]), 0]
            d1, n = R @ d0, R @ [0, 0, 1]
            sx = 1 if S == "Left" else -1
            samping = np.array([sx, 0, 0])
            H[S].append((c[0], c[1], X[sepatu[S], 2].min(), sx * math.degrees(math.atan2(d1[0], -d1[1])), math.degrees(math.asin(np.clip(d1[2], -1, 1))), math.degrees(math.asin(np.clip(n @ samping, -1, 1))), X[sepatu[S], 0].min(), X[sepatu[S], 0].max()))
    print("==", f.split("/")[-1])
    for S in H:
        h = np.array(H[S])
        diam = np.r_[np.linalg.norm(np.diff(h[:, :2], axis=0), axis=1), 1] < .02
        p = lambda i, m: tuple(round(float(z), 1) for z in np.percentile(h[m, i], (5, 50, 95)))
        print("  ", S, "| arah sepatu keluar: menapak", p(3, diam), "melangkah", p(3, ~diam), "| miring samping menapak", p(5, diam), "| ujung naik menapak", p(4, diam), "| sol terendah cm", tuple(round(100 * float(z), 1) for z in np.percentile(h[diam, 2], (5, 50, 95))), "melangkah", tuple(round(100 * float(z), 1) for z in np.percentile(h[~diam, 2], (5, 50, 95))))
    L, K = np.array(H["Left"]), np.array(H["Right"])
    print("   jarak antar-sol samping cm", tuple(round(100 * float(z), 1) for z in np.percentile(L[:, 0] - K[:, 0], (5, 50, 95))), "| sela sepatu saat berpapasan cm", round(100 * float((L[:, 6] - K[:, 7])[np.abs(L[:, 1] - K[:, 1]) < .12].min()), 1))
