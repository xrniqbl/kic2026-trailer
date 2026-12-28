"""Kembalikan Musashi ke bentuk aslinya: bahan, baju, dan lengan kanan. Yang ditambahkan hanya rangka dan bobot."""


def load(p):
    return open(p, encoding="utf8").read()


def save(p, s):
    open(p, "w", encoding="utf8", newline=chr(10)).write(s)


def cut(s, a, b, new=""):
    assert s.count(a) == 1, (s.count(a), a[:80])
    i = s.index(a)
    j = s.index(b, i)
    return s[:i] + new + s[j:]


p = "v5/scripts/musashi.py"
s = load(p)
s = cut(s, '    for n, rough, spec in (("Part1_Mat"', "    for o in keep:\n        o.data.transform")
s = cut(s, "            kc = KDTree(len(isl[1]))", "            for k, ids in enumerate(isl):")
s = cut(s, '        if o.name == "Part3":\n            for i, d in move.items():', "        for v in o.data.vertices:\n            w = rule")
a = "(1 - ss(d, .03, .12)) * ss(p.z, 1.10, 1.20))"
assert s.count(a) == 1
s = s.replace(a, "(1 - ss(d, .05, .13)) * ss(p.z, 1.06, 1.16))")
save(p, s)

p = "v5/scripts/tangan.py"
s = load(p)
s = cut(s, "def pasang(rig, o):", "def frame(d, side):", '''def pasangan(me, L, R):
    """Pasangkan tiap titik lengan kiri ke lengan kanan dengan menelusuri sambungan mukanya. Bentuk keduanya tidak disentuh."""
    uv = {l.vertex_index: me.uv_layers[0].data[l.index].uv.copy() for l in me.loops}
    sl, sr = set(L), set(R)
    fl = [tuple(f.vertices) for f in me.polygons if f.vertices[0] in sl]
    fr = [tuple(f.vertices) for f in me.polygons if f.vertices[0] in sr]
    turn = lambda f: [(f[i], f[(i + 1) % 3], f[(i + 2) % 3]) for i in range(3)]
    el, er = ({(a, b): (c, i) for i, f in enumerate(F) for a, b, c in turn(f)} for F in (fl, fr))
    best = None
    for f in fl[::40]:                                    # beberapa muka awal dicoba; dipilih yang seluruh sambungannya cocok
        cand = sorted(((sum((uv[a] - uv[b]).length for a, b in zip(f, (x, z, y))), (x, z, y)) for g in fr for x, y, z in turn(g)))[:2]
        cand += sorted(((sum((uv[a] - uv[b]).length for a, b in zip(f, g_)), g_) for g in fr for g_ in turn(g)))[:2]
        for _, g in cand:
            m, todo, bad = dict(zip(f, g)), [f], 0
            flip = (g[0], g[1]) not in er
            seen = set()
            while todo:
                a, b, c = todo.pop()
                k = el[(a, b)][1] if (a, b) in el else None
                if k is None or k in seen:
                    continue
                seen.add(k)
                for x, y, _ in turn((a, b, c)):
                    if (y, x) not in el:
                        continue
                    z, _k = el[(y, x)]
                    e = (m[x], m[y]) if flip else (m[y], m[x])
                    if e not in er:
                        bad += 1
                        continue
                    w = er[e][0]
                    if m.setdefault(z, w) != w:
                        bad += 1
                        continue
                    todo.append((y, x, z))
            d = max((uv[a] - uv[b]).length for a, b in m.items())
            score = (len(m) < len(L), bad, d)
            if best is None or score < best[0]:
                best = score, m, len(seen)
    (short, bad, d), m, n = best
    print("PASANGAN titik", len(m), "/", len(L), "| muka", n, "/", len(fl), "| sambungan tidak cocok", bad, "| selisih tekstur maks %.4f" % d, "| kembar", len(m) - len(set(m.values())), flush=True)
    assert not short and not bad and len(set(m.values())) == len(m)
    return m


def pasang(rig, o):
    """Tambahkan 15 tulang jari per tangan dan bagi bobotnya. Bentuk tangan asli tidak diubah. Panggil setelah musashi.build()."""
    me, arm = o.data, {}
    for ids in M.islands(o)[2:6]:
        q = [me.vertices[i].co for i in ids]
        if 500 < len(ids) < 600 and .8 < min(p.z for p in q) < .9:
            arm["L" if sum(p.x for p in q) > 0 else "R"] = ids
    key, pos, G, D = jari.reach(me, arm["L"], "L")
    C, _ = jari.fingers(pos, G, D, jari.CUT["L"])
    tip = [max(D[k] for k in c) for c in C]
    t = min(range(5), key=tip.__getitem__)
    own = {k: i for i, c in enumerate(C) for k in c}
    for k in sorted((k for k in D if .045 < D[k] <= jari.CUT["L"]), key=lambda k: -D[k]):      # telusuri permukaan ke pangkal jari
        near = [n for n in G.get(k, {}) if n in own and D[n] > D[k]]
        if near:
            own[k] = own[max(near, key=lambda n: D[n])]
    twin = pasangan(me, arm["L"], arm["R"])
    order = None
    for s, S in (("L", "Left"), ("R", "Right")):
        put = (lambda v: v) if s == "L" else twin.__getitem__
        pts = {}                                          # titik las -> letak rata-rata di sisi ini
        for v in arm["L"]:
            pts.setdefault(key(v), []).append(me.vertices[put(v)].co)
        pts = {k: sum(q, V()) / len(q) for k, q in pts.items()}

        def mid(i, d):
            w = [(math.exp(-((D[k] - d) / .008) ** 2), pts[k]) for k in own if own[k] == i]
            return sum((p * a for a, p in w), V()) / sum(a for a, _ in w)
        line = {}
        for i in range(5):
            a = (.34, .60, .82) if i == t else JOINT
            line[i] = [mid(i, x * tip[i]) for x in (*a, 1)], [x * tip[i] for x in a]
        rest = [i for i in range(5) if i != t]
        base = {i: line[i][0][0] for i in rest}
        cen = sum(base.values(), V()) / 4
        along = (cen - M.J[s + "wri"]).normalized()
        if order is None:
            far = max(((a, b) for a in rest for b in rest if a != b), key=lambda q: (base[q[0]] - base[q[1]]).length)
            if (base[far[0]] - base[far[1]]).dot(line[t][0][1] - cen) < 0:
                far = far[::-1]
        side = base[far[0]] - base[far[1]]                # dari kelingking ke telunjuk
        side = (side - along * side.dot(along)).normalized()
        palm = along.cross(side)
        palm = palm if palm.dot(sum((line[i][0][3] for i in rest), V()) / 4 - cen) > 0 else -palm      # ke arah jari menggenggam
        if order is None:
            order = sorted(rest, key=lambda i: -base[i].dot(side)) + [t]
        H = HAND[S] = dict(axes=(along, palm, side), seg={}, joint={}, rest=M.J[s + "wri"])
        hand = o.vertex_groups[S + "Hand"].index
        for n, i in zip((*NAMES, "jempol"), order):
            P, c = line[i]
            H["seg"][n], H["joint"][n] = [(b - a).normalized() for a, b in zip(P, P[1:])], P
            for v in arm["L"]:
                k = key(v)
                if own.get(k) != i:
                    continue
                u, w = put(v), 1.
                h = next((g.weight for g in me.vertices[u].groups if g.group == hand), 0)
                for j in (2, 1, 0):
                    a = M.ss(D[k], c[j] - (.010, .007, .006)[j], c[j] + (.010, .007, .006)[j])
                    name = f"{S}_{n}{j}"
                    g = o.vertex_groups.get(name) or o.vertex_groups.new(name=name)
                    if w * a * h > .003:
                        g.add([u], w * a * h, "REPLACE")
                    w *= 1 - a
                o.vertex_groups[S + "Hand"].add([u], w * h, "REPLACE")
        print("TANGAN", S, {n: round(sum((b - a).length for a, b in zip(q, q[1:])) * 100, 1) for n, q in H["joint"].items()}, "cm", flush=True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for S in HAND:
        for n, P in HAND[S]["joint"].items():
            up = rig.data.edit_bones[S + "Hand"]
            for j in range(3):
                e = rig.data.edit_bones.new(f"{S}_{n}{j}")
                e.head, e.tail, e.parent = P[j], P[j + 1], up
                up = e
    bpy.ops.object.mode_set(mode="OBJECT")
    for S in HAND:
        HAND[S]["pose"] = {p: solve(rig, S, p) for p in POSE}


''')
save(p, s)
print("asli lagi ok")
