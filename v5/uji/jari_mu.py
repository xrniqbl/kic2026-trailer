"""Cari kelima jari: jarak di permukaan mesh dari pergelangan, lalu cabang yang terpisah di ujungnya."""
import bpy, sys, heapq
sys.path[:0] = ["v5/scripts", "v3/scripts"]
from mathutils import Vector as V
import musashi as M
rig, parts = M.build()
o = bpy.data.objects["Part3"]; me = o.data
for ids in M.islands(o)[2:6]:
    q = [me.vertices[i].co for i in ids]
    if not (500 < len(ids) < 600 and .8 < min(p.z for p in q) < .9): continue
    s = "L" if sum(p.x for p in q) > 0 else "R"
    key = lambda i: tuple(round(x, 4) for x in me.vertices[i].co)
    pos, G, S = {}, {}, set(ids)
    for i in ids: pos[key(i)] = me.vertices[i].co.copy()
    for e in me.edges:
        a, b = e.vertices
        if a in S and b in S and key(a) != key(b):
            d = (pos[key(a)] - pos[key(b)]).length
            G.setdefault(key(a), {})[key(b)] = d; G.setdefault(key(b), {})[key(a)] = d
    w, al = M.J[s + "wri"], (M.J[s + "knu"] - M.J[s + "wri"]).normalized()
    D = {k: 0. for k in pos if abs((pos[k] - w).dot(al)) < .02}
    h = [(0., k) for k in D]; heapq.heapify(h)
    while h:
        d, k = heapq.heappop(h)
        if d > D[k]: continue
        for n, l in G.get(k, {}).items():
            if (pos[n] - w).dot(al) > -.02 and d + l < D.get(n, 9): D[n] = d + l; heapq.heappush(h, (d + l, n))
    print("JARI", s, "titik", len(D), "terjauh %.3f" % max(D.values()))
    for cut in (.07, .08, .09, .10, .11, .12, .13):
        left, C = {k for k in D if D[k] > cut}, []
        while left:
            st = [left.pop()]; c = [st[0]]
            while st:
                for n in G.get(st.pop(), {}):
                    if n in left: left.discard(n); st.append(n); c.append(n)
            C.append(c)
        C.sort(key=len, reverse=True)
        print("JARI  potong", cut, [(len(c), "%.3f" % max(D[k] for k in c), [round(x, 3) for x in sum((pos[k] for k in c), V()) / len(c)]) for c in C[:7]])
