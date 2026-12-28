"""Tangan Musashi dengan tulang di tiap ruas jari, menggantikan jari.py.

Pose ditulis sebagai sudut tekuk nyata terhadap telapak, jadi tidak bergantung pada pose asli mesh yang menggenggam pedang.
Uji: blender -b --disable-autoexec v5/model/musashi_isi/Musashi.blend --python v5/scripts/tangan.py -- <awalan_keluaran>
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "v3", "scripts")]
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector as V

import jari
import musashi as M

NAMES = ("telunjuk", "tengah", "manis", "kelingking")
JOINT = (.50, .73, .87)                 # letak tiga engsel sepanjang jari
# tekukan tiap ruas (derajat) untuk telunjuk sampai kelingking; jempol = arah tiap ruas (depan, telapak, samping)
POSE = dict(
    santai=(((16, 24, 14), (20, 30, 17), (25, 34, 20), (28, 36, 22)), ((.72, .30, .62), (.88, .32, .34), (.94, .30, .16))),
    buka=(((3, 6, 4), (2, 6, 4), (4, 8, 5), (6, 10, 6)), ((.62, .16, .77), (.78, .16, .60), (.86, .14, .48))),
    kait=(((24, 62, 34), (26, 64, 36), (30, 66, 36), (34, 66, 36)), ((.70, .42, .58), (.88, .44, .18), (.92, .38, .02))),
    angkat=(((22, 40, 22), (24, 42, 24), (28, 44, 24), (32, 46, 26)), ((.80, .38, .46), (.90, .40, .16), (.93, .36, .04))),      # mengait tutup peti dari bawah
    pegang=(((36, 7, 3), (36, 7, 3), (35, 7, 3), (33, 7, 3)), None))      # foto dijepit: jari di belakang, jempol di depan
SPLAY = dict(santai=.05, buka=.13, kait=.02, angkat=.04, pegang=.05)
HAND = {}


def pasangan(me, L, R):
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
    rl, rr = [v for v in L if v not in m], [v for v in R if v not in set(m.values())]
    if rl and len(rl) == len(rr) <= 7:                    # titik yang tersambung hanya lewat ujung: cari susunan yang mukanya cocok
        import itertools
        faces, left = {frozenset(f) for f in fr}, [f for f in fl if any(v in rl for v in f)]
        ok = []
        for q in itertools.permutations(rr):
            t = {**m, **dict(zip(rl, q))}
            if all(frozenset(t[v] for v in f) in faces for f in left):
                ok.append((sum((uv[x] - uv[y]).length for x, y in zip(rl, q)), t))
        assert ok, "sisa titik tidak cocok"
        m = min(ok, key=lambda x: x[0])[1]
        short, n, d = False, len({frozenset(m[v] for v in f) for f in fl} & faces), max((uv[x] - uv[y]).length for x, y in m.items())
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
        rapatkan(rig, o, S)


def rapatkan(rig, o, S):
    """Ukur permukaan jari pada pose memegang: kertas tepat di muka jari, jempol tepat di sisi lainnya, tanpa menembus."""
    H = HAND[S]
    g = {k.index: k.name for k in o.vertex_groups}
    ibu, lain = [], []
    for v in o.data.vertices:
        w = {g[q.group]: q.weight for q in v.groups}
        a = sum(x for n, x in w.items() if n.startswith(S + "_jempol"))
        b = sum(x for n, x in w.items() if n.startswith(S + "_") and "jempol" not in n)
        if a > .4:
            ibu.append(v.index)
        elif b > .4:
            lain.append(v.index)
    for _ in range(8):
        H["pose"]["pegang"] = solve(rig, S, "pegang")
        kunci(rig, S, {"pegang": 1})
        bpy.context.view_layer.update()
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = e.to_mesh()
        hold, d, n = H["pegang"]
        q = [me.vertices[i].co.copy() - hold for i in lain]
        t = [me.vertices[i].co.copy() - hold for i in ibu]
        e.to_mesh_clear()
        muka = max(p.dot(n) for p in q if -.024 < p.dot(d) < .06)       # titik jari paling menonjol di bidang kertas
        jempol = min([p.dot(n) for p in t if p.dot(d) > -.024] or [.0])
        if abs(muka + .0008) < .0004 and .0004 < jempol < .0022:
            break
        H["kulit"] = H.get("kulit", .008) + muka + .0008
        H["jempol"] = min(.030, H.get("jempol", .010) + (.0012 - jempol + muka + .0008) * .9)
    kunci(rig, S, {"santai": 1})
    print("RAPAT", S, "jari ke kertas %.1f mm, jempol ke kertas %.1f mm" % (-muka * 1000, jempol * 1000), flush=True)


def ujung(rig, o, S, pose="angkat"):
    """Titik paling depan dari jari pada satu pose, diukur dari permukaan mesh: inilah yang menempel di tutup kotak."""
    kunci(rig, S, {pose: 1})
    bpy.context.view_layer.update()
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    ids = {g.index for g in o.vertex_groups if g.name.startswith(S + "_")}
    a = HAND[S]["axes"][0]
    q = [me.vertices[v.index].co.copy() for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in ids) > .3]
    e.to_mesh_clear()
    kunci(rig, S, {"santai": 1})
    t = HAND[S]["tips"][pose]
    return t + a * (max(p.dot(a) for p in q) - t.dot(a) + .002)


def frame(d, side):
    """Kerangka satu ruas: arah ruas dan sumbu engsel."""
    x = (side - d * side.dot(d)).normalized()
    return Matrix((d, x, d.cross(x))).transposed()


def chain(P, dirs):
    out = [P[0].copy()]
    for a, b, d in zip(P, P[1:], dirs):
        out.append(out[-1] + d * (b - a).length)
    return out


def solve(rig, S, name):
    """Rotasi lokal tiap tulang jari untuk satu pose."""
    H = HAND[S]
    along, palm, side = H["axes"]
    bend, thumb = POSE[name]
    want = {}
    for i, n in enumerate(NAMES):
        a, D = 0, []
        for j in range(3):
            a += math.radians(bend[i][j])
            D.append((along * math.cos(a) + palm * math.sin(a) + side * SPLAY[name] * (1.5 - i) * math.cos(a)).normalized())
        want[n] = D
    P = H["joint"]["jempol"]
    if thumb:
        want["jempol"] = [(along * a + palm * b + side * c).normalized() for a, b, c in thumb]
    else:                                                # jempol menekan bantalan telunjuk, kertas di antaranya
        Q, e = chain(H["joint"]["telunjuk"], want["telunjuk"]), want["telunjuk"][2]
        n = (palm - e * palm.dot(e)).normalized()
        hold = Q[2].lerp(Q[3], .35) + n * H.get("kulit", .008)      # permukaan jari yang menyentuh kertas
        H["pegang"], goal = (hold, e, n), hold + n * H.get("jempol", .010)
        D = [(along * a + palm * b + side * c).normalized() for a, b, c in ((.62, .62, .48), (.80, .55, .20), (.90, .40, .0))]
        for _ in range(60):
            for j in (2, 1, 0):
                Q = chain(P, D)
                r = Quaternion().slerp((Q[3] - Q[j]).rotation_difference(goal - Q[j]), (.55, .35, .22)[j])
                for k in range(j, 3):
                    D[k] = r @ D[k]
        want["jempol"] = D
        print("PEGANG", S, "jarak jempol ke sasaran %.1f mm" % ((chain(P, D)[3] - goal).length * 1000), flush=True)
    H.setdefault("tips", {})[name] = sum((chain(H["joint"][n], want[n])[3] for n in NAMES[:3]), V()) / 3
    out = {}
    for n, D in want.items():
        up = Matrix.Identity(3)
        ax = side if n != "jempol" else palm
        for j in range(3):
            q = frame(D[j], ax) @ frame(H["seg"][n][j], ax).inverted()
            r = rig.data.bones[f"{S}_{n}{j}"].matrix_local.to_3x3()
            out[f"{S}_{n}{j}"] = (r.inverted() @ (up.inverted() @ q) @ r).to_quaternion()
            up = q
    return out


def kunci(rig, S, mix, f=None):
    """Campur beberapa pose, mis. {"santai": .3, "kait": .7}. Dengan f, ditulis sebagai kunci gerak."""
    t = sum(mix.values())
    for b in HAND[S]["pose"]["santai"]:
        q, w = None, 0
        for p, k in mix.items():
            if k <= 0:
                continue
            r = HAND[S]["pose"][p][b]
            w += k / t
            q = r.copy() if q is None else q.slerp(r if q.dot(r) >= 0 else -r, k / t / w)
        pb = rig.pose.bones[b]
        pb.rotation_mode = "QUATERNION"
        if f is not None and pb.rotation_quaternion.dot(q) < 0:
            q.negate()
        pb.rotation_quaternion = q
        if f is not None:
            pb.keyframe_insert("rotation_quaternion", frame=f)


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1]
    rig, parts = M.build()
    o = bpy.data.objects["Part3"]
    pasang(rig, o)
    c, s = M.studio(500, 500), bpy.context.scene
    n = 0
    for S in ("Right", "Left"):
        along, palm, side = HAND[S]["axes"]
        t = HAND[S]["rest"] + along * .10
        for p in ("santai", "buka", "angkat", "pegang"):
            kunci(rig, S, {p: 1})
            for view in (side * .75 + palm * .55, -palm * .8 + side * .35):
                c.location, c.data.lens, c.data.clip_start = t + view.normalized() * .62, 75, .1
                z = view.normalized()
                x = (-along).cross(z).normalized()
                c.rotation_euler = Matrix((x, z.cross(x), z)).transposed().to_euler()
                s.render.filepath = f"{out}_{n:02d}.png"
                bpy.ops.render.render(write_still=True)
                n += 1
    print("DONE", n)
