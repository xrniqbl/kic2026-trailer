p = "v5/scripts/tangan.py"
s = open(p, encoding="utf8").read()
i, j = s.index("def pasang(rig, o):"), s.index("def frame(d, side):")
new = '''def pasang(rig, o):
    """Tambahkan 15 tulang jari per tangan. Tangan kiri dibagi per jari; tangan kanan adalah cerminannya. Panggil setelah musashi.build()."""
    me, arm = o.data, {}
    for ids in M.islands(o)[2:6]:
        q = [me.vertices[i].co for i in ids]
        if 500 < len(ids) < 600 and .8 < min(p.z for p in q) < .9:
            arm["L" if sum(p.x for p in q) > 0 else "R"] = ids
    ids = arm["L"]
    key, pos, G, D = jari.reach(me, ids, "L")
    C, _ = jari.fingers(pos, G, D, jari.CUT["L"])
    tip = [max(D[k] for k in c) for c in C]
    t = min(range(5), key=tip.__getitem__)
    own = {k: i for i, c in enumerate(C) for k in c}
    for k in sorted((k for k in D if .045 < D[k] <= jari.CUT["L"]), key=lambda k: -D[k]):      # telusuri permukaan ke pangkal jari
        near = [n for n in G.get(k, {}) if n in own and D[n] > D[k]]
        if near:
            own[k] = own[max(near, key=lambda n: D[n])]

    def mid(i, d):
        w = [(math.exp(-((D[k] - d) / .008) ** 2), pos[k]) for k in own if own[k] == i]
        return sum((p * a for a, p in w), V()) / sum(a for a, _ in w)
    line = {}
    for i in range(5):
        a = (.34, .60, .82) if i == t else JOINT
        line[i] = [mid(i, x * tip[i]) for x in (*a, 1)], [x * tip[i] for x in a]
    rest = [i for i in range(5) if i != t]
    base = {i: line[i][0][0] for i in rest}
    cen = sum(base.values(), V()) / 4
    along = (cen - M.J["Lwri"]).normalized()
    far = max(((a, b) for a in rest for b in rest if a != b), key=lambda q: (base[q[0]] - base[q[1]]).length)
    side = base[far[0]] - base[far[1]]
    side = side if side.dot(line[t][0][1] - cen) > 0 else -side          # menuju jempol
    side = (side - along * side.dot(along)).normalized()
    palm = along.cross(side)
    palm = palm if palm.dot(sum((line[i][0][3] for i in rest), V()) / 4 - cen) > 0 else -palm      # ke arah jari menggenggam
    H = HAND["Left"] = dict(axes=(along, palm, side), seg={}, joint={}, rest=M.J["Lwri"])
    for n, i in zip((*NAMES, "jempol"), sorted(rest, key=lambda i: -base[i].dot(side)) + [t]):
        P, cut = line[i]
        H["seg"][n], H["joint"][n] = [(b - a).normalized() for a, b in zip(P, P[1:])], P
        for v in ids:
            k = key(v)
            if own.get(k) != i:
                continue
            w = 1.
            hand = o.vertex_groups["LeftHand"].index
            h = next((g.weight for g in me.vertices[v].groups if g.group == hand), 0)
            for j in (2, 1, 0):
                a = M.ss(D[k], cut[j] - (.010, .007, .006)[j], cut[j] + (.010, .007, .006)[j])
                name = f"Left_{n}{j}"
                g = o.vertex_groups.get(name) or o.vertex_groups.new(name=name)
                if w * a * h > .003:
                    g.add([v], w * a * h, "REPLACE")
                w *= 1 - a
            o.vertex_groups["LeftHand"].add([v], w * h, "REPLACE")
    cermin(o, arm, {v for v in ids if key(v) in own})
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


def fit(X, Y):
    """Putaran dan geseran terbaik dari X ke Y; pasangan yang meleset dibuang bertahap."""
    keep = np.ones(len(X), bool)
    for _ in range(6):
        a, b = X[keep].mean(0), Y[keep].mean(0)
        U, _, W = np.linalg.svd((X[keep] - a).T @ (Y[keep] - b))
        Q = W.T @ np.diag([1, 1, np.sign(np.linalg.det(W.T @ U.T))]) @ U.T
        e = np.linalg.norm((X - a) @ Q.T + b - Y, axis=1)
        keep = e < max(.002, 2.2 * np.median(e[keep]))
    return Q, b - Q @ a, float(np.median(e[keep]))


def cermin(o, arm, finger):
    """Ganti lengan kanan dengan cerminan lengan kiri, dipaskan per ruas ke lengan kanan lama lewat tekstur yang sama."""
    me = o.data
    layer = me.uv_layers[0]
    uv = {l.vertex_index: layer.data[l.index].uv.copy() for l in me.loops}
    names = [g.name for g in o.vertex_groups]
    W = {v: {names[g.group]: g.weight for g in me.vertices[v].groups if g.weight > 0} for v in arm["L"]}
    kd = M.KDTree(len(arm["L"]))
    for v in arm["L"]:
        kd.insert((*uv[v], 0), v)
    kd.balance()
    pair = [(q[0][1], v) for v in arm["R"] for q in [kd.find_range((*uv[v], 0), .0016)] if len(q) == 1]
    T = {}
    for n in ("LeftArm", "LeftForeArm", "LeftHand"):
        q = [(u, v) for u, v in pair if W[u].get(n, 0) > .9 and u not in finger]
        X = np.array([me.vertices[u].co[:] for u, _ in q]) * (-1, 1, 1)
        T[n] = fit(X, np.array([me.vertices[v].co[:] for _, v in q]))
        print("CERMIN", n, len(q), "pasangan, meleset %.1f mm" % (T[n][2] * 1000), flush=True)

    def move(p, w):
        q = np.array(p[:]) * (-1, 1, 1)
        w = {n: w.get(n, 0) for n in ("LeftArm", "LeftForeArm")} | {"LeftHand": sum(x for n, x in w.items() if n not in ("LeftArm", "LeftForeArm"))}
        t = sum(w.values())
        return sum((T[n][0] @ q + T[n][1]) * (x / t) for n, x in w.items() if x)
    order = {v: i for i, v in enumerate(arm["L"])}
    face = [f for f in me.polygons if f.vertices[0] in order]
    nm = bpy.data.meshes.new("lengan")
    nm.from_pydata([move(me.vertices[v].co, W[v]) for v in arm["L"]], [], [[order[v] for v in reversed(f.vertices)] for f in face])
    nm.materials.append(me.materials[face[0].material_index])
    nm.polygons.foreach_set("use_smooth", [True] * len(nm.polygons))
    q = nm.uv_layers.new(name=layer.name)
    k = 0
    for f in face:
        for l in reversed(f.loop_indices):
            q.data[k].uv = layer.data[l].uv
            k += 1
    b = bpy.data.objects.new("lengan", nm)
    bpy.context.scene.collection.objects.link(b)
    for v, i in order.items():
        for n, x in W[v].items():
            n = n.replace("Left", "Right")
            (b.vertex_groups.get(n) or b.vertex_groups.new(name=n)).add([i], x, "REPLACE")
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[v] for v in arm["R"]], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    with bpy.context.temp_override(active_object=o, object=o, selected_editable_objects=[o, b], selected_objects=[o, b]):
        bpy.ops.object.join()
    A, t = T["LeftHand"][0] @ np.diag([-1, 1, 1]), T["LeftHand"][1]
    vec, pt, L = (lambda d: V(A @ np.array(d[:]))), (lambda p: V(A @ np.array(p[:]) + t)), HAND["Left"]
    HAND["Right"] = dict(axes=tuple(vec(d) for d in L["axes"]), seg={n: [vec(d) for d in q] for n, q in L["seg"].items()},
                         joint={n: [pt(p) for p in q] for n, q in L["joint"].items()}, rest=pt(L["rest"]))


'''
s = s[:i] + new + s[j:]
open(p, "w", encoding="utf8", newline="\n").write(s)
