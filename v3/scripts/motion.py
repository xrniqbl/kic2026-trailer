"""Gerak hero: jalan, berhenti, berdiri, dan membuka peti.

Dasarnya rekaman gerak manusia CMU: 07_01 (jalan), 16_33 (melambat lalu berhenti), 77_02 (berdiri santai).
Di atasnya: bahu ikut mengayun, kepala menoleh, badan condong saat meraih, telapak dikunci ke tanah.
"""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import hands as HANDS
import hero_base as HB

DL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dl")
FINGERS = {}      # frame -> {nama shape key: nilai}, dipakai hero.build
SIDES = (("Left", 1), ("Right", -1))


def ss(x, a=0., b=1.):
    x = min(1., max(0., (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def reach_curve(x, a, b):
    """Profil kecepatan gerak meraih manusia (sentakan minimum)."""
    x = min(1., max(0., (x - a) / (b - a)))
    return x ** 3 * (10 - 15 * x + 6 * x * x)


def track(keys, g):
    """Kurva mulus melewati titik kunci tanpa berhenti di tiap titik dan tanpa melampauinya (PCHIP)."""
    x = [k[0] for k in keys]
    y = [np.atleast_1d(np.array(k[1], float)) for k in keys]
    if g <= x[0]:
        return y[0]
    if g >= x[-1]:
        return y[-1]
    h = [b - a for a, b in zip(x, x[1:])]
    d = [(b - a) / k for a, b, k in zip(y, y[1:], h)]
    m = [d[0] * 0] + [np.where(p * q > 0, 2 * p * q / np.where(p + q == 0, 1, p + q), 0) for p, q in zip(d, d[1:])] + [d[-1] * .5]
    i = max(j for j in range(len(h)) if x[j] <= g)
    t = (g - x[i]) / h[i]
    return (2 * t ** 3 - 3 * t * t + 1) * y[i] + (t ** 3 - 2 * t * t + t) * h[i] * m[i] + (3 * t * t - 2 * t ** 3) * y[i + 1] + (t ** 3 - t * t) * h[i] * m[i + 1]


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


class Skel:
    """Kinematika tulang di ruang armature, tanpa menunggu Blender menghitung ulang adegan."""

    def __init__(self, rig):
        self.rig = rig
        self.order, self.rel, self.off, self.up = [], {}, {}, {}

        def walk(b):
            m = b.matrix_local.to_3x3().normalized()
            if b.parent:
                p = b.parent.matrix_local.to_3x3().normalized()
                self.rel[b.name], self.off[b.name] = p.inverted() @ m, p.inverted() @ (b.head_local - b.parent.head_local)
            else:
                self.rel[b.name], self.off[b.name] = m, b.head_local.copy()
            self.up[b.name] = b.parent.name if b.parent else None
            self.order.append(b.name)
            for c in b.children:
                walk(c)
        for b in rig.data.bones:
            if not b.parent:
                walk(b)
        self.rest = {b.name: b.matrix_local.to_3x3().normalized() for b in rig.data.bones}
        self.head = {b.name: b.head_local.copy() for b in rig.data.bones}

    def base(self, W, n):
        return W[self.up[n]] @ self.rel[n] if self.up[n] else self.rel[n]

    def fk(self, pose, add=None):
        """pose = (rotasi lokal, letak pinggul). add: rotasi tambahan di sumbu dunia, menyatu ke pose."""
        q, loc = pose
        W, H = {}, {}
        for n in self.order:
            b = self.base(W, n)
            if add and n in add:
                q[n] = (b.inverted() @ add[n] @ b @ q[n].to_matrix()).to_quaternion()
            W[n] = b @ q[n].to_matrix()
            u = self.up[n]
            H[n] = H[u] + W[u] @ self.off[n] if u else self.off[n] + self.rest[n] @ loc
        return W, H

    def set(self, pose, W, n, m):
        pose[0][n] = (self.base(W, n).inverted() @ m).to_quaternion()
        W[n] = m

    def leg(self, pose, side, ankle):
        """Pindahkan pergelangan kaki ke titik ankle; lutut tetap di bidangnya, telapak tidak berputar."""
        W, H = self.fk(pose)
        a, b, c = (side + k for k in ("UpLeg", "Leg", "Foot"))
        foot = W[c].copy()
        la, lb = (H[b] - H[a]).length, (H[c] - H[b]).length
        v = ankle - H[a]
        d = min(v.length, (la + lb) * .9985)
        v.normalize()
        ca = (la * la + d * d - lb * lb) / (2 * la * d)
        pole = H[b] - H[a]
        pole = pole - v * pole.dot(v)
        pole = pole.normalized() if pole.length > 1e-4 else Vector((0, -1, 0))
        knee = H[a] + v * la * ca + pole * la * math.sqrt(max(0, 1 - ca * ca))
        end = H[a] + v * d
        self.set(pose, W, a, (H[b] - H[a]).rotation_difference(knee - H[a]).to_matrix() @ W[a])
        W, H2 = self.fk(pose)
        self.set(pose, W, b, (H2[c] - H2[b]).rotation_difference(end - H2[b]).to_matrix() @ W[b])
        self.set(pose, W, c, foot)

    def arm(self, pose, side, wrist, hand, pole, k=1.):
        """Lengan dua ruas menuju wrist dengan orientasi tangan hand (matriks dunia); puntiran dibagi ke lengan bawah."""
        W, H = self.fk(pose)
        a, b, c = (side + n for n in ("Arm", "ForeArm", "Hand"))
        la, lb = (self.head[b] - self.head[a]).length, (self.head[c] - self.head[b]).length
        v = wrist - H[a]
        d = min(v.length, (la + lb) * .985)
        v.normalize()
        ca = (la * la + d * d - lb * lb) / (2 * la * d)
        pole = (pole - v * pole.dot(v)).normalized()
        E = H[a] + v * la * ca + pole * la * math.sqrt(max(0, 1 - ca * ca))
        end = H[a] + v * d
        old = {n: pose[0][n].copy() for n in (a, b, c)}
        ra = W[side + "Shoulder"] @ self.rel[a]
        self.set(pose, W, a, (ra @ (self.rest[a].inverted() @ (self.head[b] - self.head[a]))).rotation_difference(E - H[a]).to_matrix() @ ra)
        rf = W[a] @ self.rel[b]
        wf = (rf @ (self.rest[b].inverted() @ (self.head[c] - self.head[b]))).rotation_difference(end - E).to_matrix() @ rf
        x = (end - E).normalized()
        q = (hand @ (wf @ self.rel[c]).inverted()).to_quaternion()      # berapa tangan memuntir terhadap lengan bawah
        tw = 2 * math.atan2(Vector((q.x, q.y, q.z)).dot(x), q.w)
        tw = (tw + math.pi) % (2 * math.pi) - math.pi
        self.set(pose, W, b, Matrix.Rotation(tw * .62, 3, x) @ wf)
        self.set(pose, W, c, hand)
        if k < 1:
            for n in (a, b, c):
                t = pose[0][n]
                pose[0][n] = old[n].slerp(t if old[n].dot(t) >= 0 else -t, k)


def grab(rig, n):
    """Ambil n frame gerak yang sekarang ada di rig."""
    out = []
    for f in range(1, n + 1):
        bpy.context.scene.frame_set(f)
        out.append(({b.name: b.rotation_quaternion.copy() for b in rig.pose.bones}, rig.pose.bones["Hips"].location.copy()))
    return out


def clip(rig, sk, name, ground, heading=True, first=5):
    n = HB.retarget(rig, f"{DL}/{name}.bvh", first=first, heading=heading)
    P = grab(rig, n)
    low = ball_low(sk, P)
    up = sk.rest["Hips"].inverted() @ Vector((0, 0, ground - low))
    return [(q, l + up) for q, l in P]


def ball_low(sk, P):
    return min(min(sk.fk(p)[1][s + "ToeBase"].z for s, _ in SIDES) for p in P)


def cycle(sk, P):
    """Satu siklus jalan yang ujungnya menyatu. Mengembalikan fungsi pose(x), panjang, dan jarak per siklus."""
    n = len(P)

    def diff(a, b):
        return sum(1 - abs(P[a][0][k].dot(P[b][0][k])) for k in P[a][0])
    _, a, b = min((diff(a, b), a, b) for a in range(8, 22) for b in range(a + 20, min(a + 36, n - 1)))
    L, D = b - a, P[b][1] - P[a][1]
    r = sk.rest["Hips"]
    d = r @ D
    D = r.inverted() @ Vector((0, d.y, 0))
    drift = (r.inverted() @ Vector((d.x, 0, d.z))) / L
    C = []
    for j in range(L):
        q, l = P[a + j]
        k = max(0., (j - (L - 8)) / 8)
        q0, l0 = P[a + j - L] if a + j - L >= 0 else (P[a][0], P[a][1] - D)
        C.append(({n: q[n].slerp(q0[n] if q[n].dot(q0[n]) >= 0 else -q0[n], ss(k)) for n in q}, (l - drift * j).lerp(l0 + D - drift * (j - L), ss(k))))

    def pose(x):
        c, m = divmod(x, L)
        i, w = int(m), m % 1
        q0, l0 = C[i]
        q1, l1 = C[i + 1] if i + 1 < L else (C[0][0], C[0][1] + D)
        return {n: q0[n].slerp(q1[n] if q0[n].dot(q1[n]) >= 0 else -q1[n], w) for n in q0}, l0.lerp(l1, w) + D * c
    return pose, L, D


def smooth(P, sigma):
    """Haluskan tiap sendi sepanjang waktu. sigma(nama) dalam frame."""
    n = len(P)
    out = [({}, None) for _ in P]
    names = list(P[0][0])

    def gauss(a, s):
        r = int(3 * s + 1)
        k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
        a = np.pad(a, [(r, r), (0, 0)], mode="edge")
        return np.stack([np.convolve(a[:, i], k / k.sum(), "valid") for i in range(a.shape[1])], 1)
    for m in names:
        q = np.array([p[0][m][:] for p in P])
        for i in range(1, n):
            if q[i] @ q[i - 1] < 0:
                q[i] *= -1
        q = gauss(q, sigma(m))
        for i in range(n):
            out[i][0][m] = Quaternion(q[i]).normalized()
    l = gauss(np.array([p[1][:] for p in P]), .7)
    return [(o[0], Vector(l[i])) for i, o in enumerate(out)]


def swing(sk, P, amount=.16):
    """Tulang bahu di rekaman diam; di sini ia ikut maju mundur dan naik turun bersama ayunan lengan."""
    for p in P:
        W, _ = sk.fk(p)
        add = {}
        for side, sx in SIDES:
            a = side + "Arm"
            d = (W[a] @ (sk.rest[a].inverted() @ (sk.head[side + "ForeArm"] - sk.head[a]))).normalized()
            pitch = math.degrees(math.atan2(-d.y, -d.z))
            add[side + "Shoulder"] = rot("Z", sx * -pitch * amount) @ rot("Y", -sx * .05 * abs(pitch))
        keep = {s + "Arm": W[s + "Arm"].copy() for s, _ in SIDES}
        W, _ = sk.fk(p, add)
        for a, m in keep.items():      # arah lengan tetap, hanya pangkalnya yang berpindah
            sk.set(p, W, a, m)


def lock_feet(sk, P):
    """Kunci bola kaki ke tanah selama menapak supaya tidak meluncur. Mengembalikan jumlah tapakan."""
    n, total = len(P), 0
    H = [sk.fk(p)[1] for p in P]
    for side, _ in SIDES:
        T = np.array([h[side + "ToeBase"][:] for h in H])
        A = np.array([h[side + "Foot"][:] for h in H])
        sp = np.r_[np.linalg.norm(np.diff(T[:, :2], axis=0), axis=1), 0]
        sp = np.maximum(sp, np.r_[0, sp[:-1]])
        on = (T[:, 2] < T[:, 2].min() + .022) & (sp < .021)
        for i in range(1, n - 1):
            on[i] |= on[i - 1] and on[i + 1]
        spans, i = [], 0
        while i < n:
            if on[i]:
                j = i
                while j + 1 < n and on[j + 1]:
                    j += 1
                if j - i >= 2:
                    spans.append((i, j))
                i = j + 1
            else:
                i += 1
        total += len(spans)
        off, w = np.zeros((n, 3)), np.zeros(n)
        for i, j in spans:
            c = np.median(T[i:j + 1], axis=0)
            for f in range(max(0, i - 6), min(n, j + 7)):
                g = 1. if i <= f <= j else ss(1 - (i - f if f < i else f - j) / 7)
                o = c - (T[f] if i <= f <= j else T[i] if f < i else T[j])
                off[f] += g * o
                w[f] += g
        off /= np.maximum(1, w)[:, None]
        for f in range(n):
            if np.abs(off[f]).max() > 1e-5 or on[f]:
                sk.leg(P[f], side, Vector(A[f] + off[f]))
    return total


def write(rig, P):
    rig.animation_data_clear()
    last = {}
    for f, (q, l) in enumerate(P, 1):
        for pb in rig.pose.bones:
            v = q[pb.name].copy()
            if pb.name in last and last[pb.name].dot(v) < 0:
                v.negate()
            last[pb.name] = v
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = v
            pb.keyframe_insert("rotation_quaternion", frame=f)
        rig.pose.bones["Hips"].location = l
        rig.pose.bones["Hips"].keyframe_insert("location", frame=f)


ARMS = ("Shoulder", "Arm")
SIG = lambda n: 1.9 if any(k in n for k in ARMS) else 1.2 if "Hand" in n or "Thumb" in n else .75
HOLD, RAMP = 14, 22


def look(yaw, pitch=0., spine=.18):
    """Menoleh dibagi ke punggung, leher, dan kepala."""
    r = lambda k: rot("Z", yaw * k) @ rot("X", pitch * k)
    return {"Spine1": rot("Z", yaw * spine), "Neck": r(.24), "Neck1": r(.26), "Head": r(.5 - spine if spine < .5 else 0)}


def gaze(sk, p, yaw, down, k):
    """Arahkan wajah ke yaw/down (derajat, dunia); putarannya dibagi ke dua ruas leher dan kepala."""
    goal = rot("Z", yaw) @ rot("X", down) @ sk.rest["Head"]
    for n, w in (("Neck", .30), ("Neck1", .45), ("Head", 1.)):
        W, _ = sk.fk(p)
        d = (goal @ W["Head"].inverted()).to_quaternion()
        if d.w < 0:
            d.negate()
        sk.set(p, W, n, Quaternion().slerp(d, w * k).to_matrix() @ W[n])


def upright(sk, p, k=1.):
    """Rekaman membuat dada condong ke belakang dan leher terjulur; tegakkan dada, luruskan leher, lengan tetap menggantung."""
    sk.fk(p, {"Spine": rot("X", 5 * k), "Spine1": rot("X", 5 * k), "Neck": rot("X", -7 * k), "Neck1": rot("X", -3 * k),
              "LeftArm": rot("X", -10 * k), "RightArm": rot("X", -10 * k)})


def noise(f, seed, slow=1.):
    return (math.sin(f * .061 * slow + seed * 2.1) + math.sin(f * .037 * slow + seed * 4.7) + .5 * math.sin(f * .113 * slow + seed)) / 2.5


def walk(rig, n_src, total):
    """Jalan di aula: tiap langkah sedikit berbeda, kepala menoleh ke foto yang berhenti di sampingnya."""
    sk = Skel(rig)
    pose, L, _ = cycle(sk, grab(rig, n_src))
    P, x = [], 0.
    F0, BAR = 42, 36
    turn = (20, -24, 15, -19, 26, -13, 21)       # derajat ke foto tiap bar, kiri = positif
    keys = [(0, 0)]
    for i, y in enumerate(turn):
        t = F0 + i * BAR
        keys += [(t - 9, keys[-1][1] * .25), (t + 4, y), (t + 17, y * .85)]
    keys.append((F0 + 7 * BAR + 6, 0))
    for f in range(1, total + 1):
        x += min(1, max(0, (f - HOLD) / RAMP)) * (1 + .035 * noise(f, 3))
        p = pose(x)
        yaw = float(track(keys, f)[0])
        tilt = noise(f, 8)
        add = look(yaw, 1.5 * noise(f, 1) - 1.0 + .05 * abs(yaw))
        add["Head"] = add["Head"] @ rot("Y", -.07 * yaw + 1.2 * tilt)
        add["Spine"] = rot("X", .8 * noise(f, 5)) @ rot("Y", .7 * noise(f, 6))
        upright(sk, p)
        sk.fk(p, add)
        gaze(sk, p, yaw, 5 + 1.2 * noise(f, 1) + .06 * abs(yaw), .9)      # pandangan lurus, kepala stabil di atas leher
        P.append(p)
        FINGERS[f] = {f"open_{s}": .16 + .16 * noise(f, 11 + k, 1.6) + .12 * math.sin(2 * math.pi * x / L + k * math.pi) for k, s in enumerate("LR")}
    P = smooth(P, SIG)
    swing(sk, P)
    k = lock_feet(sk, P)
    write(rig, P)
    HANDS.settle(rig, total)
    print("GERAK jalan siklus", L, "tapakan terkunci", k)
    return L


def stop_and_open(rig, n_src, total, pre, stop, reach, opened, stand, lid):
    """Berjalan, berhenti di altar, melihat peti, membuka tutupnya, lalu terdorong cahaya.

    lid(g) mengembalikan titik pegangan di tepi tutup dan sudut bukaannya pada frame film g."""
    sk = Skel(rig)
    src = grab(rig, n_src)
    ground = ball_low(sk, src)
    pose, L, D = cycle(sk, src)
    halt = clip(rig, sk, "mocap2/16_33", ground)
    idle = clip(rig, sk, "mocap2/77_02", ground, heading="face")
    R = sk.rest["Hips"]
    RI = R.inverted()

    # frame rekaman saat ia benar-benar berhenti
    hy = np.array([(R @ p[1])[:] for p in halt])
    v = np.linalg.norm(np.gradient(hy, axis=0)[:, :2], axis=1)
    done = next(i for i in range(8, len(halt)) if v[i:].max() < .009)
    # sambungan: fase siklus dan frame rekaman yang posenya paling mirip
    legs = [s + k for s, _ in SIDES for k in ("Leg", "Foot", "ToeBase", "ForeArm")]

    def shape(p):
        H = sk.fk(p)[1]
        return np.array([(H[k] - H["Hips"])[:] for k in legs])
    CY = [shape(pose(x)) for x in range(L)]
    HA = [shape(p) for p in halt[:16]]
    cost = lambda x, j: np.abs(CY[x] - HA[j]).mean() + 1.5 * np.abs((CY[(x + 1) % L] - CY[x]) - (HA[j + 1] - HA[j])).mean()
    err, px, pj = min((cost(x, j), x, j) for x in range(L) for j in range(3, 13))
    mid = pre + 1 + stop - (done - pj)            # frame rig di tengah sambungan
    X, x = [], 0.
    for f in range(1, total + 1):
        x += ss(f, 12, 34)
        X.append(x)
    shift = px - X[mid - 1] % L
    X = [a + shift + L for a in X]
    B = 7                                         # setengah lebar sambungan
    print("SAMBUNG jalan-berhenti", "selisih cm", round(100 * err, 1), "fase", px, "rekaman", pj, "berhenti di", done, "mulai frame film", mid - pre - 1)

    calm = {n: idle[0][0][n].copy() for n in idle[0][0]}
    P, at = [], None
    rest_at = pre + 1 + stop
    for f in range(1, total + 1):
        k = ss(f, mid - B, mid + B)
        a, b = pose(X[f - 1]), halt[min(len(halt) - 1, max(0, pj + f - mid))]
        a1 = pose(X[max(0, f - 2)])
        b1 = halt[min(len(halt) - 1, max(0, pj + f - 1 - mid))]
        q = {n: a[0][n].slerp(b[0][n] if a[0][n].dot(b[0][n]) >= 0 else -b[0][n], k) for n in a[0]}
        step = R @ (a[1] - a1[1]) * (1 - k) + R @ (b[1] - b1[1]) * k
        at = (R @ a[1]) if at is None else at + Vector((step.x * k, step.y, 0))
        z = (R @ a[1]).z * (1 - k) + (R @ b[1]).z * k
        at.z = z
        # berdiri: badan atas dan perpindahan berat dari rekaman berdiri santai
        s = ss(f, rest_at - 4, rest_at + 20)
        if s > 0:
            i = min(len(idle) - 1, max(0, f - rest_at + 4))
            iq, il = idle[i]
            i0 = idle[0]
            iq = dict(iq)
            for n in q:
                if not any(w in n for w in ("Leg", "Foot", "Toe", "HipJoint", "Hips")):
                    if "Neck" in n or n == "Head":      # kepala di rekaman banyak menengok; arah pandang diatur sendiri
                        iq[n] = calm[n].slerp(iq[n] if calm[n].dot(iq[n]) >= 0 else -iq[n], .25)
                    q[n] = q[n].slerp(iq[n] if q[n].dot(iq[n]) >= 0 else -iq[n], s)
            dq = i0[0]["Hips"].rotation_difference(iq["Hips"])
            q["Hips"] = q["Hips"] @ Quaternion().slerp(dq, .8 * s)
            loc = at + (R @ (il - i0[1])) * .8 * s
        else:
            loc = at.copy()
        P.append((q, RI @ loc))
    P = smooth(P, SIG)

    for f, p in enumerate(P, 1):
        upright(sk, p, 1 - .5 * ss(f - pre - 1, reach, reach + 30))
    # pinggul berhenti tepat di titik berdiri
    H = sk.fk(P[rest_at + 14])[1]["Hips"]
    rig.location = (stand.x - H.x, stand.y - H.y, 0)
    O = Vector(rig.location)
    swing(sk, P)

    r, o = reach, opened
    CH = dict(
        lean=[(r - 14, 0), (r + 2, 3), (r + 34, 14), (r + 46, 16), (r + 52, 17.5), (o, 8), (o + 7, -8), (o + 15, -7), (o + 32, 0), (o + 52, 7), (o + 72, 11)],
        turn=[(r - 22, 0), (r + 4, -5), (r + 34, 9), (r + 50, 10), (o, 3), (o + 8, -13), (o + 19, -10), (o + 48, -2), (o + 72, 2)],
        side=[(r - 12, 0), (r + 30, 3), (o, 1), (o + 8, -3), (o + 40, 1), (o + 72, 2)],
        hyaw=[(stop - 16, 0), (stop + 10, -9), (r + 40, -7), (o + 8, -13), (o + 40, -9), (o + 72, -8)],
        hx=[(r - 16, 0), (r + 28, -.034), (o - 4, -.022), (o + 9, .018), (o + 40, -.010), (o + 72, -.016)],
        hy=[(r - 12, 0), (r + 32, -.055), (r + 49, -.066), (o - 1, -.030), (o + 8, .048), (o + 20, .040), (o + 50, -.012), (o + 72, -.040)],
        hz=[(r - 12, 0), (r + 32, -.012), (r + 50, -.034), (o - 2, -.004), (o + 7, -.050), (o + 22, -.036), (o + 72, -.030)],
        # arah pandang di dunia: menoleh ke peti, mengikuti tangan, terkejut, lalu menatap cahaya
        yaw=[(100, 0), (150, -5), (stop - 18, -12), (stop - 2, -34), (r, -41), (r + 38, -35), (o - 3, -37), (o + 6, -27), (o + 19, -36), (o + 50, -40), (o + 72, -41)],
        nod=[(100, 8), (150, 7), (stop - 18, 10), (stop, 17), (r, 20), (r + 38, 25), (o - 3, 22), (o + 6, 5), (o + 19, 17), (o + 48, 22), (o + 72, 19)],
        clav=[(r - 2, 0), (r + 30, 9), (o - 4, 8), (o + 8, 5), (o + 72, 9)])
    ch = lambda n, g: float(track(CH[n], g)[0])
    for f in range(pre + 1 + 100, total + 1):
        g = f - pre - 1
        q, l = P[f - 1]
        H0 = sk.fk((q, l))[1]
        ankles = {s: H0[s + "Foot"].copy() for s, _ in SIDES}
        toes = {s: sk.fk((q, l))[0][s + "Foot"].copy() for s, _ in SIDES}
        shake = .5 * ss(g, o + 3, o + 20)          # getaran halus karena tarikan cahaya
        l = l + RI @ Vector((ch("hx", g), ch("hy", g), ch("hz", g)))
        lean, turn = ch("lean", g) + shake * .5 * noise(f, 2, 9), ch("turn", g)
        add = {"Hips": rot("Z", ch("hyaw", g)) @ rot("X", lean * .22),
               "LowerBack": rot("X", lean * .30) @ rot("Z", turn * .25), "Spine": rot("X", lean * .28) @ rot("Z", turn * .35) @ rot("Y", ch("side", g) * .5),
               "Spine1": rot("X", lean * .20) @ rot("Z", turn * .40) @ rot("Y", ch("side", g) * .5)}
        c = ch("clav", g)
        add["RightShoulder"] = rot("Z", c) @ rot("Y", c * .45)
        P[f - 1] = (q, l)
        sk.fk(P[f - 1], add)
        gaze(sk, P[f - 1], ch("yaw", g) + .8 * noise(f, 13), ch("nod", g) + .6 * noise(f, 14) + shake * noise(f, 4, 8), .88 * ss(g, 100, 145))
        for s, _ in SIDES:                          # telapak tetap di tempat walau pinggul berpindah
            sk.leg(P[f - 1], s, ankles[s])
            W, _ = sk.fk(P[f - 1])
            sk.set(P[f - 1], W, s + "Foot", toes[s])
    n = lock_feet(sk, P)
    write(rig, P)
    HANDS.settle(rig, total)
    P = grab(rig, total)

    # ---- tangan kanan membuka tutup ----
    side = "Right"
    along, palm = HANDS.AXES[side]
    tip = HANDS.TIPS[side]["grip"] - sk.head["RightHand"]        # dari pergelangan ke ujung jari saat mencengkeram
    pole = Vector((-.62, .40, -1))
    V = Vector
    grip_dir = V((.04, -1, .16)), V((.34, .10, 1))               # jari ke depan, telapak menghadap atas

    def hand(d, up):
        return HANDS.orient(side, sk.rest["RightHand"], d, up)

    def wrist_for(point, m):
        return point - m @ sk.rest["RightHand"].inverted() @ tip

    def held(g):
        p, deg = lid(g)
        m = rot("X", -deg * .75) @ hand(*grip_dir)
        return wrist_for(p - O, m), m
    w0, m0 = held(o)
    vel = (w0 - held(o - 1)[0])
    after = [(o, w0), (o + 3, w0 + vel * 2.2 + V((0, .03, .02))), (o + 9, V((-.40, -8.27, 1.56)) - O), (o + 16, V((-.39, -8.25, 1.57)) - O),
             (o + 30, V((-.37, -8.33, 1.53)) - O), (o + 50, V((-.38, -8.44, 1.48)) - O), (o + 72, V((-.40, -8.52, 1.45)) - O)]
    shield, call = hand(V((.10, -.50, 1)), V((-.10, -1, -.35))), hand(V((.05, -1, .42)), V((.10, -.25, -1)))
    t0, t1 = r - 1, r + 37
    for f in range(pre + 1 + t0 - 4, total + 1):
        g = f - pre - 1
        p = P[f - 1]
        W, H = sk.fk(p)
        k = reach_curve(g, t0, t1)
        if g <= o:
            pt, m = held(g)
            m1 = m.to_quaternion()
            pt = pt + m @ sk.rest["RightHand"].inverted() @ (-along * .028 * (1 - ss(g, t1 - 7, t1 + 7))) + V((0, 0, -.012 * (1 - ss(g, t1 - 2, t1 + 9))))
            arc = math.sin(math.pi * min(1, k)) if k < 1 else 0
            pt = H["RightHand"].lerp(pt, k) + V((-.050, .015, .045)) * arc
            # pergelangan menyusul: menggantung di awal, lalu terbuka saat mendekat
            h = reach_curve(g, t0 + 7, t1 + 2)
            q0 = W["RightHand"].to_quaternion()
            if q0.dot(m1) < 0:
                m1.negate()
            m = (Matrix.Rotation(math.radians(24 * math.sin(math.pi * k) * (1 - h)), 3, "X") @ q0.slerp(m1, h).to_matrix())
            press = .010 * math.sin(math.pi * ss(g, t1 + 5, o - 22)) if g < o - 22 else 0
            pt.z -= press
        else:
            pt = V(track([(a, b[:]) for a, b in after], g))
            q = m0.to_quaternion()
            for tgt, a, b in ((shield, o + 1, o + 13), (call, o + 26, o + 58)):
                u = tgt.to_quaternion()
                q = q.slerp(u if q.dot(u) >= 0 else -u, reach_curve(g, a, b))
            m = q.to_matrix()
            sh = .5 * ss(g, o + 6, o + 24)
            pt += V((noise(f, 21, 9), noise(f, 22, 8), noise(f, 23, 10))) * .007 * sh
            m = rot("X", 2.4 * sh * noise(f, 24, 9)) @ m
        sk.arm(p, side, pt, m, pole, ss(g, t0 - 4, t0 + 10))
    # ---- tangan kiri: penyeimbang, lalu terangkat menahan silau ----
    lift = [(r, (0, 0, 0)), (r + 34, (.03, .05, .02)), (o, (.02, .02, .01)), (o + 9, (-.02, -.24, .33)), (o + 18, (-.02, -.22, .31)), (o + 45, (.03, -.15, .19)), (o + 72, (.05, -.16, .16))]
    for f in range(pre + 1 + r, total + 1):
        g = f - pre - 1
        p = P[f - 1]
        W, H = sk.fk(p)
        u = ss(g, o, o + 11)
        q0, q1 = W["LeftHand"].to_quaternion(), HANDS.orient("Left", sk.rest["LeftHand"], V((-.35, -.75, .75)), V((-.25, -1, -.4))).to_quaternion()
        m = q0.slerp(q1 if q0.dot(q1) >= 0 else -q1, u * .75).to_matrix()
        sk.arm(p, "Left", H["LeftHand"] + V(track(lift, g)), m, V((.62, .45, -1)), ss(g, r, r + 14))
    P2 = smooth(P, lambda n: .8 if any(k in n for k in ("Arm", "Hand", "Shoulder", "Neck", "Head", "Spine", "Back")) else .3)
    for f in range(pre + 1 + r - 8, total + 1):      # kaki tidak dihaluskan supaya tetap terkunci
        for m in P[f - 1][0]:
            if not any(k in m for k in ("Leg", "Foot", "Toe", "Hip")):
                P[f - 1][0][m] = P2[f - 1][0][m]
    write(rig, P)

    for f in range(1, total + 1):
        g = f - pre - 1
        ph = 2 * math.pi * X[f - 1] / L * (1 - ss(g, stop - 20, stop))
        still = ss(g, stop - 10, stop + 10)
        FINGERS[f] = dict(open_L=.14 + .12 * noise(f, 11, 1.6) + .10 * math.sin(ph) * (1 - still) + .55 * ss(g, o, o + 9) - .2 * ss(g, o + 25, o + 60),
                          open_R=(.14 + .10 * noise(f, 12, 1.6) - .10 * math.sin(ph) * (1 - still)) * (1 - ss(g, t0, t0 + 10))
                          + .85 * ss(g, t0 + 4, t0 + 27) * (1 - ss(g, t1 - 5, t1 + 6)) + .95 * ss(g, o, o + 7) - .30 * ss(g, o + 24, o + 55),
                          grip_R=ss(g, t1 - 5, t1 + 7) * (1 - ss(g, o - 1, o + 5)))
    print("GERAK pembuka, tapakan terkunci", n)
    return L
