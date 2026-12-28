"""Cari benda yang saling menembus di setiap frame, memakai mesh hero yang sudah bergerak.

Pakai: blender -b [v5/altar.blend] --python v5/uji/tembus.py -- <folder_proyek> <kotak|tangkap|kenangan0..2> [langkah]
Bagian hero: rambut, wajah, badan (baju dan celana), mantel, lengan kiri/kanan, kaki, sarung.
"""
import os
import sys

root, act = sys.argv[sys.argv.index("--") + 1:][:2]
step = int((sys.argv[sys.argv.index("--") + 1:] + ["", "", "4"])[2] or 4) if len(sys.argv[sys.argv.index("--") + 1:]) > 2 else 4
sys.path[:0] = [root + "/v5/scripts", root + "/v3/scripts", root + "/blender"]
import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

import musashi as M

s = bpy.context.scene
box = {}
if act == "kotak":
    for o in bpy.data.objects:
        if o.type == "MESH" and (o.name.startswith("c_") or o.name.startswith("altar")):
            box[o.name] = o
old = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
if old:
    bpy.data.batch_remove({old, *old.children_recursive})
box = {n: bpy.data.objects[n] for n in box if n in bpy.data.objects}
with bpy.data.libraries.load(f"{root}/v5/hero_{act}.blend") as (a, b):
    b.collections = ["hero"]
col = b.collections[0]
s.collection.children.link(col)
rig = next(o for o in col.objects if o.type == "ARMATURE")
part = {o.name.split(".")[0]: o for o in col.objects if o.type == "MESH"}
P3 = part["Part3"]
S = {}
for k, ids in enumerate(M.islands(P3)):
    q = [P3.data.vertices[i].co for i in ids]
    c = sum(q, V()) / len(q)
    if k == 0:
        n = "badan"
    elif k == 1:
        n = "mantel"
    elif 500 < len(ids) < 600 and abs(c.x) > .18 and .8 < min(p.z for p in q) < .9:
        n = "lengan_kiri" if c.x > 0 else "lengan_kanan"
    elif max(p.z for p in q) < .5:
        n = "kaki"
    elif c.x < -.04 and c.z < 1.2:
        n = "sarung"
    else:
        n = "hiasan"
    S.setdefault(n, set()).update(ids)
F = {n: [tuple(f.vertices) for f in P3.data.polygons if f.vertices[0] in q] for n, q in S.items()}

import pisah
F.update({n: f for n, f in pisah.bagian(P3).items() if n.startswith(("badan", "mantel")) and len(n) > 6})


def area(P, f):
    a, b, c = (P[i] for i in f[:3])
    return float(np.linalg.norm(np.cross(b - a, c - a))) / 2


def pose():
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for n, o in part.items():
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        q = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", q)
        m = np.array(e.matrix_world)
        out[n] = q.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        e.to_mesh_clear()
    return out


def tree(P, f):
    return BVHTree.FromPolygons([V(p) for p in P], f)


def hit(P, fa, Q, fb, skip=None):
    """Luas muka A yang memotong B (cm persegi) dan titik tengahnya."""
    T = {i for i, _ in tree(P, fa).overlap(tree(Q, fb))}
    if skip:
        T = {i for i in T if not skip(sum(P[k] for k in fa[i]) / len(fa[i]))}
    if not T:
        return 0., None
    c = sum(sum(P[k] for k in fa[i]) / len(fa[i]) for i in T) / len(T)
    return sum(area(P, fa[i]) for i in T) * 1e4, c


hair = [tuple(f.vertices) for f in part["Part1"].data.polygons]
face = [tuple(f.vertices) for f in part["Part2"].data.polygons]
R = {}
base = {}


def note(name, g, v):
    R.setdefault(name, []).append((v[0], g))


def body_checks(g, X):
    P = X["Part3"]
    for S_ in ("kiri", "kanan"):
        W = {"kiri": "Left", "kanan": "Right"}[S_]
        w = np.array((rig.matrix_world @ rig.pose.bones[W + "Hand"].head)[:])
        e = np.array((rig.matrix_world @ rig.pose.bones[W + "ForeArm"].head)[:])
        d = (w - e) / np.linalg.norm(w - e)
        low = [f for f in F[f"lengan_{S_}"] if np.dot(sum(P[k] for k in f) / 3 - e, d) > .06]      # lengan bawah dan tangan saja
        note(f"lengan {S_} x sarung", g, hit(P, low, P, F["sarung"]))
        note(f"lengan {S_} x badan", g, hit(P, low, P, F["badan" + W]))
        note(f"lengan {S_} x mantel", g, hit(P, low, P, F["mantel" + W]))
        note(f"lengan {S_} x wajah/rambut", g, hit(P, low, np.vstack([X["Part1"], X["Part2"]]), hair + [tuple(i + len(X["Part1"]) for i in f) for f in face]))
    note("baju x mantel", g, hit(P, F["badan"], P, F["mantel"]))
    note("sarung x mantel", g, hit(P, F["sarung"], P, F["mantel"]))
    note("kaki x celana", g, hit(P, F["kaki"], P, F["badan"]))
    note("rambut x mantel", g, hit(X["Part1"], hair, P, F["mantel"]))


rest = {}
rig.data.pose_position = "REST"
bpy.context.view_layer.update()
body_checks(-1, pose())
rest = {n: v[0][0] for n, v in R.items()}
R.clear()
rig.data.pose_position = "POSE"

if act == "tangkap":
    import tangkap as T
    F0, N = T.F0, T.N
    import glob
    H = T.track(rig)
    sheet, w = T.sheet(f"{root}/assets/photos/{T.PHOTO}.jpg", .26, "uji")
    h0 = .26
elif act == "kotak":
    import intro3d as I
    F0, N = I.PRE + 1, I.CUTS[-1]
else:
    import kenangan as Q
    F0, N = Q.F0, Q.N
for g in range(0, N, step):
    s.frame_set(F0 + g)
    X = pose()
    body_checks(g, X)
    if act == "kotak" and g > 190:
        dg = bpy.context.evaluated_depsgraph_get()
        P, L = [], []
        for o in box.values():
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            n = len(P)
            P += [e.matrix_world @ v.co for v in me.vertices]
            L += [tuple(i + n for i in f.vertices) for f in me.polygons]
            e.to_mesh_clear()
        P = np.array([p[:] for p in P])
        for n in ("lengan_kanan", "lengan_kiri", "badan", "mantel", "sarung", "kaki"):
            note(f"kotak/altar x {n}", g, hit(X["Part3"], F[n], P, L))
print("TEMBUS", act, "tiap", step, "frame. Angka = luas muka yang berpotongan (cm2); 'asli' = sudah begitu pada pose asli model")
for n, v in sorted(R.items(), key=lambda q: -max(x for x, _ in q[1])):
    m, g = max(v)
    if m > .5:
        big = [q for x, q in v if x > rest.get(n, 0) + 3]
        print("TEMBUS %-28s maks %6.1f di frame %3d | rata %5.1f | asli %5.1f | frame bermasalah %d/%d %s" % (n, m, g, sum(x for x, _ in v) / len(v), rest.get(n, 0), len(big), len(v), f"{big[0]}-{big[-1]}" if big else ""))
