"""Tangan santai: jari dirapatkan dan ditekuk satu per satu di mesh, telapak diputar menghadap paha saat berjalan."""
import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

GRIP = None      # fungsi frame -> 0..1 untuk tangan kanan; 0 = tangan sedang dipakai meraih
AXES = {}        # sisi -> (arah tangan, arah telapak) dari bentuk mesh; arah tulangnya tidak bisa dipakai
CURL = {2: (20, 28, 16), 3: (25, 33, 20), 4: (30, 38, 22), 5: (34, 40, 24)}      # telunjuk paling lurus


def turn(p, c, axis, deg):
    k = axis / np.linalg.norm(axis)
    a = math.radians(deg)
    d = p - c
    return c + d * math.cos(a) + np.cross(k, d) * math.sin(a) + np.outer(d @ k, k) * (1 - math.cos(a))


def curl(body, data):
    """Tekuk jari pada mesh diam. Letak sendi diambil dari titik yang bobotnya terbagi antara dua ruas."""
    W = json.load(open(f"{data}/rigs/standard/weights.default.json"))["weights"]
    n = len(body.data.vertices)
    P = np.empty(n * 3)
    body.data.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)

    def weight(b):
        w = np.zeros(n)
        for i, v in W.get(b, ()):
            if i < n:
                w[i] = v
        return w
    for s, sx in ((".L", 1), (".R", -1)):
        F = {(f, k): weight(f"finger{f}-{k}{s}") for f in range(1, 6) for k in (1, 2, 3)}
        center = lambda w: (P * w[:, None]).sum(0) / w.sum()
        joint = lambda a, b: center(np.minimum(a, b))
        J = {}
        for f in range(2, 6):
            rest = np.clip(1 - sum(F[f, k] for k in (1, 2, 3)), 0, 1)
            J[f] = [joint(F[f, 1], rest * (F[f, 1] > .02)), joint(F[f, 1], F[f, 2]), joint(F[f, 2], F[f, 3])]
        mid = center(F[3, 3]) - J[3][0]
        mid /= np.linalg.norm(mid)
        across = J[2][0] - J[5][0]                  # dari kelingking ke telunjuk
        across -= mid * (across @ mid)
        across /= np.linalg.norm(across)
        palm = np.cross(mid, across) * sx
        wrist = joint(weight("wrist" + s), weight("lowerarm02" + s))
        along = J[3][0] - wrist
        along /= np.linalg.norm(along)
        flat = palm - along * (palm @ along)
        AXES["Left" if sx > 0 else "Right"] = Vector(along), Vector(flat / np.linalg.norm(flat))
        Q = P.copy()
        for f in range(2, 6):
            d = center(F[f, 3]) - J[f][0]
            d -= palm * (d @ palm)
            d /= np.linalg.norm(d)
            fan = math.degrees(math.atan2(np.cross(d, mid) @ palm, d @ mid)) * .85
            w = [F[f, 1] + F[f, 2] + F[f, 3], F[f, 2] + F[f, 3], F[f, 3]]
            j = [c.copy() for c in J[f]]
            axis = np.cross(mid, palm)
            q = Q.copy()
            q = q + (turn(q, j[0], palm, fan) - q) * w[0][:, None]
            for m in (1, 2):
                j[m] = turn(j[m][None], j[0], palm, fan)[0]
            for m in range(3):
                q = q + (turn(q, j[m], axis, CURL[f][m]) - q) * w[m][:, None]
                for o in range(m + 1, 3):
                    j[o] = turn(j[o][None], j[m], axis, CURL[f][m])[0]
            Q = q
        P = Q
    body.data.vertices.foreach_set("co", P.ravel())
    body.data.update()


def orient(side, rest, tip, face):
    """Rotasi global tulang tangan supaya jari mengarah ke tip dan telapak ke face."""
    along, palm = AXES[side]
    tip = tip.normalized()
    face = (face - tip * face.dot(tip)).normalized()
    a = Matrix((along, palm, along.cross(palm))).transposed()
    return Matrix((tip, face, tip.cross(face))).transposed() @ a.inverted() @ rest


def settle(rig, total):
    """Putar lengan bawah dan pergelangan supaya telapak menghadap paha, tiap frame."""
    sc = bpy.context.scene
    B = rig.data.bones
    for side, sx in (("Left", 1), ("Right", -1)):
        arm, hand = B[side + "ForeArm"], B[side + "Hand"]
        along, palm = AXES[side]
        for pb in (rig.pose.bones[arm.name], rig.pose.bones[hand.name]):
            pb.rotation_mode = "QUATERNION"
        prev = {}
        still = [rig.pose.bones[k] for k in (side + "FingerBase", side + "HandFinger1", side[0] + "Thumb")]
        for f in range(1, total + 1):
            sc.frame_set(f)
            for pb in still:      # tekukan jari sudah ada di mesh
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = (1, 0, 0, 0)
                pb.keyframe_insert("rotation_quaternion", frame=f)
            pa, ph = rig.pose.bones[arm.name], rig.pose.bones[hand.name]
            k = 1. if GRIP is None or sx > 0 else GRIP(f)
            ma, mh, par = pa.matrix.to_3x3().normalized(), ph.matrix.to_3x3().normalized(), pa.parent.matrix.to_3x3().normalized()
            ra, rh, rp = (x.matrix_local.to_3x3().normalized() for x in (arm, hand, pa.parent.bone))
            d = (ph.head - pa.head).normalized()
            want = Vector((-sx, .30, 0))
            want = (want - d * want.dot(d)).normalized()
            now = ma @ ra.inverted() @ palm
            now = (now - d * now.dot(d)).normalized()
            tw = math.atan2(now.cross(want).dot(d), now.dot(want))
            na = Matrix.Rotation(tw * .6, 3, d) @ ma
            nh = orient(side, rh, d + Vector((-sx * .08, -.04, -.14)), want)      # pergelangan sedikit menekuk
            qa0, qh0 = pa.rotation_quaternion.copy(), ph.rotation_quaternion.copy()
            qa = ((par @ rp.inverted() @ ra).inverted() @ na).to_quaternion()
            qh = ((na @ ra.inverted() @ rh).inverted() @ nh).to_quaternion()
            for pb, a, b in ((pa, qa0, qa), (ph, qh0, qh)):
                if a.dot(b) < 0:
                    b.negate()
                q = a.slerp(b, k)
                if pb.name in prev and prev[pb.name].dot(q) < 0:
                    q.negate()
                prev[pb.name] = q
                pb.rotation_quaternion = q
                pb.keyframe_insert("rotation_quaternion", frame=f)
