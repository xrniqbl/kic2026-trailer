"""Penonton: tangan lawan kepala dan badannya sendiri, untuk semua gabungan orang dan gerak."""
import bpy, sys
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
root = sys.argv[sys.argv.index("--") + 1]
with bpy.data.libraries.load(root + "/v5/orang.blend") as (a, b): b.collections = [c for c in a.collections if c.startswith("org_")]
s = bpy.context.scene
for c in b.collections: s.collection.children.link(c)
def group(o, keys): return {g.index for g in o.vertex_groups if any(k in g.name for k in keys)}
P = []
for c in b.collections:
    M = [o for o in c.objects if o.type == "MESH" and o.name.split(".")[0] != "ponsel"]
    body = max(M, key=lambda o: len(group(o, ("Hand",))) * 1000000 + len(o.data.vertices) * (len(o.vertex_groups) > 5) * ("Human" in o.name or "body" in o.name.lower()))
    P.append((c.name, M, body))
R = {}
for f in range(1, 145, 9):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for n, M, body in P:
        hand, head, trunk = ([], []), ([], []), ([], [])
        for o in M:
            e = o.evaluated_get(dg); me = e.to_mesh(); X = [e.matrix_world @ v.co for v in me.vertices]
            gh = group(o, ("Hand", "Finger", "Thumb")); gk = group(o, ("Head", "Neck")); gt = group(o, ("Spine", "LowerBack", "Hips"))
            w = [(sum(g.weight for g in v.groups if g.group in gh), sum(g.weight for g in v.groups if g.group in gk), sum(g.weight for g in v.groups if g.group in gt)) for v in o.data.vertices]
            if len(w) == len(X):
                for (p, F), i in ((hand, 0), (head, 1), (trunk, 2)):
                    k = len(p); p += X; F += [tuple(j + k for j in q.vertices) for q in me.polygons if all(w[j][i] > .6 for j in q.vertices)]
            e.to_mesh_clear()
        T = [BVHTree.FromPolygons(*x) if x[1] else None for x in (hand, head, trunk)]
        for i, k in ((1, "kepala"), (2, "badan")):
            if T[0] and T[i]:
                x = len(T[0].overlap(T[i]))
                if x: R.setdefault((n, k), []).append((f, x))
for (n, k), v in sorted(R.items()): print("ORANG tangan x", k, n, len(v), "/ 16 saat, terbanyak", max(x for _, x in v))
print("ORANG selesai", len(P), "gabungan")
# uji pengukurnya: jumlah muka yang benar-benar diperiksa, dan apakah tembusan buatan terdeteksi
print("ORANG muka tangan", len(hand[1]), "kepala", len(head[1]), "badan", len(trunk[1]), "(orang terakhir)")
c = sum(head[0], V()) / max(1, len(head[0])); h = sum(hand[0], V()) / max(1, len(hand[0]))
ids = {i for f in hand[1] for i in f}; one = sum((hand[0][i] for i in ids), V()) / max(1, len(ids))
kids = {i for f in head[1] for i in f}; ck = sum((head[0][i] for i in kids), V()) / max(1, len(kids))
fh = [f for f in hand[1] if hand[0][f[0]].x > one.x]; hi = {i for f in fh for i in f}; mh = sum((hand[0][i] for i in hi), V()) / max(1, len(hi))
geser = [p - mh + ck + V((.06, 0, 0)) for p in hand[0]]
print("ORANG tembusan buatan terdeteksi:", len(BVHTree.FromPolygons(geser, fh).overlap(BVHTree.FromPolygons(*head))), "muka")

