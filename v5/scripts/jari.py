"""Jari Musashi: aslinya menggenggam gagang pedang. Dibuat shape key open_L/open_R yang meluruskan tiap ruas pada engselnya sendiri."""
import heapq
import math
import os
import sys

from mathutils import Matrix, Vector as V

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "v3", "scripts")]
import musashi as M

CUT = dict(R=.11, L=.12)          # jarak permukaan dari pergelangan tempat kelima jari sudah terpisah


def reach(me, ids, s):
    """Jarak di permukaan mesh dari pergelangan, untuk titik yang sudah dilas."""
    key = lambda i: tuple(round(x, 4) for x in me.vertices[i].co)
    pos, G, S = {key(i): me.vertices[i].co.copy() for i in ids}, {}, set(ids)
    for e in me.edges:
        a, b = e.vertices
        if a in S and b in S and key(a) != key(b):
            d = (pos[key(a)] - pos[key(b)]).length
            G.setdefault(key(a), {})[key(b)] = d
            G.setdefault(key(b), {})[key(a)] = d
    w = M.J[s + "wri"]
    al = (M.J[s + "knu"] - w).normalized()
    D = {k: 0. for k in pos if abs((pos[k] - w).dot(al)) < .02}
    h = [(0., k) for k in D]
    heapq.heapify(h)
    while h:
        d, k = heapq.heappop(h)
        if d > D[k]:
            continue
        for n, l in G.get(k, {}).items():
            if (pos[n] - w).dot(al) > -.02 and d + l < D.get(n, 9):
                D[n] = d + l
                heapq.heappush(h, (d + l, n))
    return key, pos, G, D


def fingers(pos, G, D, cut):
    left, C = {k for k in D if D[k] > cut}, []
    while left:
        st = [left.pop()]
        c = [st[0]]
        while st:
            for n in G.get(st.pop(), {}):
                if n in left:
                    left.discard(n)
                    st.append(n)
                    c.append(n)
        C.append(c)
    C = sorted(C, key=len, reverse=True)[:5]
    owner = {k: i for i, c in enumerate(C) for k in c}
    for k in sorted((k for k in D if D[k] <= cut and D[k] > .055), key=lambda k: -D[k]):      # pangkal jari ikut jari terdekat
        n = min(owner, key=lambda q: (pos[q] - pos[k]).length)
        owner[k] = owner[n]
    return C, owner


def straighten(pos, D, own, lo, hi, amount, along=None):
    """Luruskan satu jari: tekukan antar ruas dibalik sebesar amount."""
    P = {k: pos[k].copy() for k in own}
    step = (hi - lo) / 4
    at = [lo + step * i for i in range(5)]

    def center(d, Q):
        w = [(math.exp(-((D[k] - d) / (step * .45)) ** 2), Q[k]) for k in own]
        t = sum(a for a, _ in w)
        return sum((p * a for a, p in w), V()) / t
    for j in range(1, 4):
        a, b, c = center(at[j - 1], P), center(at[j], P), center(at[j + 1], P)
        u, v = (b - a).normalized(), (c - b).normalized()
        if j == 1 and along:
            u = along
        axis = v.cross(u)
        if axis.length < 1e-4:
            continue
        ang = math.acos(max(-1, min(1, u.dot(v)))) * amount
        for k in own:
            t = M.ss(D[k], at[j] - step * .45, at[j] + step * .45)
            if t:
                P[k] = b + Matrix.Rotation(ang * t, 3, axis.normalized()) @ (P[k] - b)
    return P


def add(o):
    """Tambahkan shape key ke mesh badan Musashi."""
    me = o.data
    o.shape_key_add(name="Basis", from_mix=False)
    for ids in M.islands(o)[2:6]:
        q = [me.vertices[i].co for i in ids]
        if not (500 < len(ids) < 600 and .8 < min(p.z for p in q) < .9):
            continue
        s = "L" if sum(p.x for p in q) > 0 else "R"
        key, pos, G, D = reach(me, ids, s)
        C, owner = fingers(pos, G, D, CUT[s])
        thumb = min(range(len(C)), key=lambda i: max(D[k] for k in C[i]))
        new = {}
        for i, c in enumerate(C):
            own = [k for k in owner if owner[k] == i]
            hi = max(D[k] for k in c)
            arg = (.055, hi, .35, None) if i == thumb else (.070, hi, .85, (M.J[s + "knu"] - M.J[s + "wri"]).normalized())
            q = straighten(pos, D, own, *arg)
            new.update(q if i == thumb else straighten({**pos, **q}, D, own, *arg))
        k = o.shape_key_add(name="open_" + s, from_mix=False)
        k.value, k.slider_max = 0, 1.2
        for i in ids:
            if key(i) in new:
                k.data[i].co = new[key(i)]
        print("JARI", s, len(C), "jari, jempol", thumb, "titik bergerak", len(new), flush=True)
