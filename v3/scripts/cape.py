"""Gerak jubah: pegas teredam per baris, mengikuti badan dengan jeda dan selalu berada di luar rok.

Lebih stabil daripada simulasi kain penuh: jubah tidak pernah mengerut atau tersangkut.
"""
import math
import struct

import bpy
import numpy as np


def spring(target, freq, damp, dt=1 / 24, sub=4):
    """Pegas teredam yang mengejar target (frame, dimensi)."""
    x, v = target[0].copy(), np.zeros_like(target[0])
    out, w, h = np.zeros_like(target), 2 * math.pi * freq, dt / sub
    for f in range(len(target)):
        for _ in range(sub):
            v += h * (w * w * (target[f] - x) - 2 * damp * w * v)
            x += h * v
        out[f] = x
    return out


def blur(a, s, axis, wrap=False):
    r = int(3 * s + 1)
    k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    k /= k.sum()
    p = [(0, 0)] * a.ndim
    p[axis] = (r, r)
    return np.apply_along_axis(lambda m: np.convolve(m, k, "valid"), axis, np.pad(a, p, mode="wrap" if wrap else "edge"))


def animate(H, path):
    sc = bpy.context.scene
    rig, cape, skirt = H["rig"], H["cape"], H["skirt"]
    NU, NV = H["cape_grid"]
    n = sc.frame_end
    P = np.array([v.co[:] for v in cape.data.vertices]).reshape(NV, NU, 3)
    T, Rm, Hp, S = [], [], [], []
    arms = [o for o in bpy.data.objects if o.name.startswith(("bracer_", "sleeve_")) or o.name == "body_show"]
    for f in range(1, n + 1):
        sc.frame_set(f)
        m = rig.matrix_world @ rig.pose.bones["Spine1"].matrix
        T.append(m.translation[:])
        Rm.append(np.array(m.to_3x3().normalized()))
        Hp.append((rig.matrix_world @ rig.pose.bones["Hips"].matrix).translation[:])
        e = skirt.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = e.to_mesh()
        a = np.empty(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("co", a)
        a = a.reshape(-1, 3) @ np.array(e.matrix_world.to_3x3()).T + np.array(e.matrix_world.translation)
        e.to_mesh_clear()
        for o in arms:      # lengan yang berayun ke belakang tetap di dalam jubah
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            me = e.to_mesh()
            b = np.empty(len(me.vertices) * 3, "f4")
            me.vertices.foreach_get("co", b)
            b = b.reshape(-1, 3) @ np.array(e.matrix_world.to_3x3()).T + np.array(e.matrix_world.translation)
            e.to_mesh_clear()
            c = b - np.array([T[-1][0], T[-1][1], 0])
            r = np.hypot(c[:, 0], c[:, 1])
            a = np.vstack([a, b[(c[:, 1] > -.03) & (r < .50) & (np.abs(c[:, 0]) < .19) & (b[:, 2] < Hp[-1][2] + .28)]])
        S.append(a)
    T, Rm, Hp = np.array(T), np.array(Rm), np.array(Hp)
    R = np.einsum("fij,kj->fik", Rm, Rm[0])                 # rotasi relatif terhadap frame 1
    yaw = blur(np.arctan2(R[:, 1, 0], R[:, 0, 0])[:, None], 1.5, 0)
    vel = blur(np.gradient(T, axis=0) * 24, 2.0, 0)

    # jarak terluar rok per ketinggian dan arah, dari badan
    AZ, AA = 30, 60
    z0, z1 = .02, float(Hp[:, 2].mean()) + .28
    need = np.zeros((n, AZ, AA))
    for f in range(n):
        d = S[f] - np.array([T[f, 0], T[f, 1], 0])
        iz = np.clip(((d[:, 2] - z0) / (z1 - z0) * AZ).astype(int), 0, AZ - 1)
        ia = ((np.arctan2(d[:, 1], d[:, 0]) / (2 * np.pi) % 1) * AA).astype(int) % AA
        np.maximum.at(need[f], (iz, ia), np.hypot(d[:, 0], d[:, 1]))
    for _ in range(6):      # tutup celah bin lalu ratakan ke tetangga
        need = np.maximum(need, .985 * np.maximum(np.roll(need, 1, 2), np.roll(need, -1, 2)))
        up = np.concatenate([need[:, 1:], need[:, -1:]], 1)
        need = np.maximum(need, .965 * up)
    for _ in range(12):
        below = np.concatenate([need[:, :1], need[:, :-1]], 1)
        need = np.maximum(need, .97 * below)
    grow = need.copy()      # rok yang mendekat sudah diantisipasi beberapa frame sebelumnya
    for k in (1, 2, 3):
        grow[:-k] = np.maximum(grow[:-k], need[k:])
        grow[k:] = np.maximum(grow[k:], need[:-k])
    need = blur(blur(blur(grow, 1.8, 0), 1.8, 1), 2.4, 2, True)

    out = np.empty((n, NV, NU, 3), "f4")
    ang = np.linspace(0, 1, NU)
    fr = np.arange(n)
    phase = np.cumsum(np.linalg.norm(vel[:, :2], axis=1)) / 24   # gelombang mengikuti jarak tempuh
    for j in range(NV):
        t = j / (NV - 1)
        s = min(1, max(0, (t - .17) / .83))
        rel = P[j] - np.array([T[0, 0], T[0, 1], T[0, 2]])
        stiff = np.einsum("fij,uj->fui", R, rel) + T[:, None]
        q = spring(yaw * 1.3, 1.9 - 1.0 * s, .42)[:, 0]
        c, sn = np.cos(q)[:, None], np.sin(q)[:, None]
        soft = np.stack([c * rel[None, :, 0] - sn * rel[None, :, 1], sn * rel[None, :, 0] + c * rel[None, :, 1], np.broadcast_to(rel[None, :, 2], (n, NU))], 2) + T[:, None]
        base = spring(np.stack([T[:, 0], T[:, 1] * 0, T[:, 2]], 1), 1.7 - .8 * s, .45)
        soft[:, :, 0] += (base[:, 0] - T[:, 0])[:, None] * .9 * s
        soft[:, :, 2] += (base[:, 2] - T[:, 2])[:, None] * .5 * s
        w = s ** .6
        p = stiff * (1 - w) + soft * w
        drag = spring(-vel * .15 * s ** 1.35, 1.5 - .7 * s, .38)
        p += drag[:, None, :] * np.array([1, 1, 0])
        lift = np.linalg.norm(drag[:, :2], axis=1)
        p[:, :, 2] += (.35 * lift * s)[:, None]
        # riak halus merambat ke ujung kain
        speed = np.clip(np.linalg.norm(vel[:, :2], axis=1) / 1.2, .16, 1)
        wave = .030 * s ** 1.5 * speed[:, None] * np.sin(2 * np.pi * (phase[:, None] * 1.15 - 1.5 * s + .8 * ang)) \
            + .012 * s ** 1.3 * speed[:, None] * np.sin(2 * np.pi * (phase[:, None] * 2.1 - 2.6 * s - 2.2 * ang + fr[:, None] * .004))
        d = p[:, :, :2] - T[:, None, :2]
        r = np.hypot(d[..., 0], d[..., 1])
        u = d / np.maximum(r, 1e-5)[..., None]
        r = r + wave
        if t > .20:
            iz = np.clip((p[..., 2] - z0) / (z1 - z0) * AZ - .5, 0, AZ - 1.001)
            ia = (np.arctan2(u[..., 1], u[..., 0]) / (2 * np.pi) % 1) * AA - .5
            a0, i0 = np.floor(ia).astype(int), iz.astype(int)
            fa, fz = ia - a0, iz - i0
            F = fr[:, None]
            g = lambda x, y: need[F, np.minimum(x, AZ - 1), y % AA]
            lim = (g(i0, a0) * (1 - fa) + g(i0, a0 + 1) * fa) * (1 - fz) + (g(i0 + 1, a0) * (1 - fa) + g(i0 + 1, a0 + 1) * fa) * fz
            e = min(1, (t - .20) / .18)
            lim = (lim + .035) * e * e * (3 - 2 * e)
            k = .03
            m = r - lim
            r = lim + (m + np.sqrt(m * m + k * k)) / 2      # batas lunak
        p[:, :, :2] = T[:, None, :2] + u * r[..., None]
        p[..., 2] = np.maximum(p[..., 2], .035)
        out[:, j] = p
    keep = out[:, :14].copy()
    out = blur(blur(out, .8, 0), 1.2, 1)
    f0 = np.clip((np.arange(14) - 6) / 7, 0, 1)[None, :, None, None]
    out[:, :14] = keep * (1 - f0) + out[:, :14] * f0
    out[:, :, :] = blur(out, .7, 2)
    with open(path, "wb") as h:
        h.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, NU * NV, 1.0, 1.0, n))
        h.write(out.reshape(n, -1).astype("<f4").tobytes())
    m = cape.modifiers.new("cache", "MESH_CACHE")
    m.cache_format, m.filepath, m.frame_start, m.interpolation = "PC2", path, 1, "LINEAR"
    while cape.modifiers[0] != m:
        with bpy.context.temp_override(object=cape, active_object=cape):
            bpy.ops.object.modifier_move_up(modifier=m.name)
    sc.frame_set(1)
    e = cape.evaluated_get(bpy.context.evaluated_depsgraph_get())
    print("JUBAH", n, "frame, selisih frame 1:", round(float((e.matrix_world.translation).length), 3))
