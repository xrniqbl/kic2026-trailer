"""Celana lebar mengikuti garis pinggul ke pergelangan kaki, dan foto menempel ke tangan yang sedang bergerak saat ditangkap."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline=chr(10)).write(s)


edit("v5/scripts/musashi.py", [
    ('    BONES += [(s + "HipJoint", "Hips", "hips", s + "hip"),', '    BONES += [(S + "Kain", "Hips", s + "hip", s + "ank"), (s + "HipJoint", "Hips", "hips", s + "hip"),'),
    ('        low = 1 - ss(p.z, .26, .64)\n        legs[S + "UpLeg"], legs[S + "Leg"] = k * (1 - .97 * low), k * .97 * low\n', '        legs[S + "Kain"] = k\n'),
])
edit("v5/scripts/pisah.py", [("def write_from(rig, P, start=1):", '''def celana(rig, sk, P, start=1):
    """Tulang kain tiap kaki menunjuk dari pinggul ke pergelangan kaki dan memanjang seperlunya."""
    last = {}
    for f, p in enumerate(P):
        W, H = sk.fk(p)
        for S in ("Left", "Right"):
            n = S + "Kain"
            b = sk.base(W, n)
            a, c = H[S + "UpLeg"], H[S + "Foot"]
            rest = (b @ V((0, 1, 0))).normalized()
            m = rest.rotation_difference((c - a).normalized()).to_matrix() @ b
            q = (b.inverted() @ m).to_quaternion()
            if n in last and last[n].dot(q) < 0:
                q.negate()
            last[n] = q
            p[0][n] = q
            pb = rig.pose.bones[n]
            pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", q
            pb.scale = (1, (c - a).length / pb.bone.length, 1)
            pb.keyframe_insert("rotation_quaternion", frame=start + f)
            pb.keyframe_insert("scale", frame=start + f)
    return P


def write_from(rig, P, start=1):''')])
s = open("v5/scripts/gerak.py", encoding="utf8").read()
assert s.count("pisah.lengan(") == 3
s = s.replace("    pisah.lengan(rig, MO.Skel(rig), P, T.F0,", "    pisah.celana(rig, MO.Skel(rig), P, T.F0)\n    pisah.lengan(rig, MO.Skel(rig), P, T.F0,")
s = s.replace("    pisah.lengan(rig, MO.Skel(rig), P)\n", "    pisah.celana(rig, MO.Skel(rig), P)\n    pisah.lengan(rig, MO.Skel(rig), P)\n")
s = s.replace("        pisah.lengan(rig, sk, P, 1,", "        pisah.celana(rig, sk, P)\n        pisah.lengan(rig, sk, P, 1,")
assert s.count("pisah.celana(") == 3
open("v5/scripts/gerak.py", "w", encoding="utf8", newline=chr(10)).write(s)

edit("v5/scripts/tangkap.py", [
    ("            t, r1 = held(CATCH)\n", "            t, r1 = held(CATCH)\n            ikut = ss(q, CATCH - 14, CATCH - 5)          # di akhir, foto mengikuti tangan yang masih bergerak\n            t, r1 = t.lerp(held(p)[0], ikut), r1.slerp(held(p)[1], ikut)\n"),
    ("r = (spin @ held(CATCH)[1].to_matrix()).to_quaternion()", "r = (spin @ r1.to_matrix()).to_quaternion()"),
])
print("rapi5 ok")
