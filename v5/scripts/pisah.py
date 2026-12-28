"""Jauhkan lengan dari sarung pedang, baju, dan mantel. Yang diubah hanya gerak lengan, bukan bentuk model.

Tiap frame diperiksa dengan mesh yang sudah bergerak. Bila lengan bawah memotong benda lain, pergelangan digeser keluar;
bila tangan sedang memegang sesuatu, letaknya tetap dan hanya siku yang diputar keluar.
"""
import math

import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

import motion as MO
import musashi as M


def bagian(o):
    """Muka mesh badan per benda: badan, mantel, sarung, lengan kiri dan kanan."""
    S = {}
    for k, ids in enumerate(M.islands(o)):
        q = [o.data.vertices[i].co for i in ids]
        c = sum(q, V()) / len(q)
        if k == 0:
            n = "badan"
        elif k == 1:
            n = "mantel"
        elif 500 < len(ids) < 600 and abs(c.x) > .18 and .8 < min(p.z for p in q) < .9:
            n = "Left" if c.x > 0 else "Right"
        elif c.x < -.04 and .5 < c.z < 1.2:
            n = "sarung"
        else:
            continue
        S.setdefault(n, set()).update(ids)
    F = {n: [tuple(f.vertices) for f in o.data.polygons if f.vertices[0] in q] for n, q in S.items()}
    for s in ("Left", "Right"):                          # badan tanpa lengan baju sisi itu
        ids = {o.vertex_groups[s + b].index for b in ("Arm", "ForeArm")}
        ikut = {v.index for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in ids) > .35}
        F["badan" + s] = [f for f in F["badan"] if not any(i in ikut for i in f)]
        F["mantel" + s] = [f for f in F["mantel"] if not any(i in ikut for i in f)]
    return F


def titik(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    q = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", q)
    m = np.array(e.matrix_world)
    e.to_mesh_clear()
    return q.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def haluskan_siku(sk, P, sigma=3.):
    """Letak pergelangan dan arah tangan tetap; hanya arah siku yang dibuat berubah pelan, jadi lengan tidak tersentak."""
    n, r = len(P), int(3 * sigma)
    w = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    for S in ("Left", "Right"):
        T, A = [], np.zeros((n, 3))
        for f, p in enumerate(P):
            W, H = sk.fk(p)
            a, e, h = (H[S + b] for b in ("Arm", "ForeArm", "Hand"))
            v = (h - a).normalized()
            q = (e - a) - v * (e - a).dot(v)              # makin lurus lengannya, makin kecil suaranya dalam rata-rata
            turun = MO.ss(-v.z, .55, .85)                 # tangan di bawah: siku manusia hanya bisa menekuk ke belakang, sedikit ke luar
            if turun > 0:
                luar = V((.12 if S == "Left" else -.12, 1, .05))
                luar = (luar - v * luar.dot(v)).normalized()
                kurang = max(0, .75 * q.length - q.dot(luar))
                q = q + luar * kurang * 1.4 * turun
            A[f] = q[:]
            T.append((h.copy(), W[S + "Hand"].copy()))
        B = np.pad(A, ((r, r), (0, 0)), mode="edge")
        B = np.stack([np.convolve(B[:, k], w / w.sum(), "valid") for k in range(3)], 1)
        for f, p in enumerate(P):
            if np.linalg.norm(B[f]) > 1e-4:
                sk.arm(p, S, *T[f], V(B[f]))


def lengan(rig, sk, P, start=1, pegang=None, putaran=11, step=2):
    """pegang(S, f) -> 0..1: seberapa letak tangan harus dipertahankan pada indeks frame f."""
    o = bpy.data.objects["Part3"]
    F = bagian(o)
    n = len(P)
    asal = [({k: q.copy() for k, q in p[0].items()}, p[1].copy()) for p in P]
    K = {S: np.zeros(n) for S in ("Left", "Right")}
    halus = lambda a: np.convolve(np.pad(a, 9, mode="edge"), np.exp(-.5 * (np.arange(-9, 10) / 4.) ** 2) / np.exp(-.5 * (np.arange(-9, 10) / 4.) ** 2).sum(), "valid")
    for it in range(putaran):
        bad, sebab = {S: 0 for S in K}, {}
        naik = {S: np.zeros(n) for S in K}
        for f in range(0, n, step):
            bpy.context.scene.frame_set(start + f)
            X = titik(o)
            pts = [V(x) for x in X]
            lain = {S: BVHTree.FromPolygons(pts, F["badan" + S] + F["sarung"] + F["mantel" + S]) for S in K}
            for S in K:
                e, w = (np.array((rig.matrix_world @ rig.pose.bones[S + b].head)[:]) for b in ("ForeArm", "Hand"))
                d = (w - e) / np.linalg.norm(w - e)
                low = [t for t in F[S] if np.dot(X[list(t)].mean(0) - e, d) > .06]
                k = len({i for i, _ in BVHTree.FromPolygons(pts, low).overlap(lain[S])})
                if k > 2:
                    bad[S] += 1
                    for b in ("badan", "sarung", "mantel"):
                        t = {i for i, _ in BVHTree.FromPolygons(pts, low).overlap(BVHTree.FromPolygons(pts, F[b if b == "sarung" else b + S]))}
                        if t:
                            sebab.setdefault((S, b), []).append((f, len(t)))
                    naik[S][f:f + step] = min(1.6, .5 + k / 40)
        print("PISAH putaran", it, "frame lengan menembus", bad, "dari", len(range(0, n, step)), {f"{a} x {b}": (len(q), q[0][0], q[-1][0]) for (a, b), q in sebab.items()}, flush=True)
        if not sum(bad.values()):
            break
        for S in K:
            a = naik[S]
            lebar = np.array([a[max(0, i - 5):i + 6].max() for i in range(n)])      # mulai menghindar sebelum bersentuhan
            K[S] = np.minimum(K[S] + lebar, 18)
        for f in range(n):
            P[f] = ({k: q.copy() for k, q in asal[f][0].items()}, asal[f][1].copy())
        G = {S: halus(K[S]) for S in K}
        for f in range(n):
            for S, sx in (("Left", 1), ("Right", -1)):
                g = G[S][f]
                if g < .02:
                    continue
                W, H = sk.fk(P[f])
                a, e, w = (H[S + b] for b in ("Arm", "ForeArm", "Hand"))
                v = (w - a).normalized()
                pole = e - a
                pole = (pole - v * pole.dot(v)).normalized()
                tetap = pegang(S, f) if pegang else 0
                luar = V((sx, .15, .10))
                luar = (luar - v * luar.dot(v)).normalized()
                pole = pole.lerp(luar, min(.95, g * .14) * tetap + min(.20, g * .02) * (1 - tetap)).normalized()
                maju = -.010 * g if S == "Right" else 0          # kanan: ke depan, menjauh dari sarung pedang di belakang tangan
                sk.arm(P[f], S, w + V((sx * .009 * g, maju, .002 * g)) * (1 - tetap), W[S + "Hand"].copy(), pole)
        haluskan_siku(sk, P)
        MO.write_from(rig, P, start)
    return P


def ayun_aman(rig, sk, P, start=1, tarik=None, putaran=6, step=3):
    """Ayunkan kain, lalu angkat mantel di frame yang menembus sarung pedang sampai bebas."""
    import kain
    o = bpy.data.objects["Part3"]
    F = bagian(o)
    n = len(P)
    K = np.zeros(n)
    halus = lambda a: np.convolve(np.pad(a, 15, mode="edge"), np.exp(-.5 * (np.arange(-15, 16) / 6.) ** 2) / np.exp(-.5 * (np.arange(-15, 16) / 6.) ** 2).sum(), "valid")
    for it in range(putaran):
        G = halus(K)

        def dorong(f, j):
            v = tarik(f, j) if tarik else V()
            return v + V((-.10, .30, .34)) * float(G[min(n - 1, max(0, f))])
        kain.ayun(rig, sk, P, start=start, tarik=dorong)
        bad, naik = [], np.zeros(n)
        for f in range(0, n, step):
            bpy.context.scene.frame_set(start + f)
            pts = [V(x) for x in titik(o)]
            k = len(BVHTree.FromPolygons(pts, F["mantel"]).overlap(BVHTree.FromPolygons(pts, F["sarung"])))
            if k:
                bad.append(f)
                naik[f:f + step] = .5 + min(.8, k / 60)
        print("MANTEL putaran", it, "frame menembus sarung pedang", len(bad), "dari", len(range(0, n, step)), (bad[0], bad[-1]) if bad else "", flush=True)
        if not bad:
            break
        K = np.minimum(K + np.array([naik[max(0, i - 8):i + 9].max() for i in range(n)]), 4)


def sarung(rig, sk, P, start=1, putaran=9, step=3):
    """Miringkan sarung pedang ke depan-bawah di frame yang gagangnya menyentuh kerah mantel."""
    o = bpy.data.objects["Part3"]
    F = bagian(o)
    n = len(P)
    K = np.zeros(n)
    w = np.exp(-.5 * (np.arange(-15, 16) / 6.) ** 2)
    halus = lambda a: np.convolve(np.pad(a, 15, mode="edge"), w / w.sum(), "valid")
    for it in range(putaran):
        G = halus(K)
        for f in range(n):
            W, _ = sk.fk(P[f])
            b = sk.base(W, "Sarung")
            q = (b.inverted() @ MO.rot("X", 2.6 * G[f]) @ b).to_quaternion()
            P[f][0]["Sarung"] = q
            pb = rig.pose.bones["Sarung"]
            pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", q
            pb.keyframe_insert("rotation_quaternion", frame=start + f)
        bad, naik = [], np.zeros(n)
        for f in range(0, n, step):
            bpy.context.scene.frame_set(start + f)
            pts = [V(x) for x in titik(o)]
            if BVHTree.FromPolygons(pts, F["mantel"]).overlap(BVHTree.FromPolygons(pts, F["sarung"])):
                bad.append(f)
                naik[f:f + step] = 1
        print("SARUNG putaran", it, "frame menyentuh mantel", len(bad), "dari", len(range(0, n, step)), "miring maks %.1f derajat" % (2.6 * G.max()), flush=True)
        if not bad:
            break
        K = K + np.array([naik[max(0, i - 8):i + 9].max() for i in range(n)])
    return P


def celana(rig, sk, P, start=1):
    """Tulang kain tiap kaki menunjuk dari pinggul ke pergelangan kaki dan memanjang seperlunya."""
    last = {}
    for f, p in enumerate(P):
        W, H = sk.fk(p)
        for S in ("Left", "Right"):
            n = S + "Kain"
            b = sk.base(W, n)
            a, c = H[S + "UpLeg"], H[S + "Foot"]
            rest = (b @ V((0, 1, 0))).normalized()
            m = rest.rotation_difference((c - a).normalized()).to_matrix() @ b
            q = (b.inverted() @ m).to_quaternion()
            if n in last and last[n].dot(q) < 0:
                q.negate()
            last[n] = q
            p[0][n] = q
            pb = rig.pose.bones[n]
            pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", q
            pb.scale = (1, (c - a).length / pb.bone.length, 1)
            pb.keyframe_insert("rotation_quaternion", frame=start + f)
            pb.keyframe_insert("scale", frame=start + f)
    return P


def write_from(rig, P, start=1):
    """Seperti motion.write, tetapi boleh mulai dari frame mana pun dan hanya menyentuh tulang yang ada di P."""
    last = {}
    for f, (q, l) in enumerate(P):
        for m, r in q.items():
            v = r.copy()
            if m in last and last[m].dot(v) < 0:
                v.negate()
            last[m] = v
            pb = rig.pose.bones[m]
            pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", v
            if any(k in m for k in ("Arm",)) or m.endswith("Hand"):
                pb.keyframe_insert("rotation_quaternion", frame=start + f)


MO.write_from = write_from
