def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline=chr(10)).write(s)
# sarung pedang punya tulang sendiri di pinggang, jadi seluruhnya bisa miring kaku saat ia membungkuk, seperti pedang asli yang diselipkan
edit("v5/scripts/musashi.py", [
    ('BONES = [("Hips", None, "hips", "back"),', 'J["obi"], J["obi1"] = V((-.10, -.12, 1.03)), V((-.10, -.12, 1.13))\nBONES = [("Hips", None, "hips", "back"), ("Sarung", "LowerBack", "obi", "obi1"),'),
    ('                    f = lambda p: {"Hips": .5, "LowerBack": .5}     # sarung pedang, sabuk, jimat\n',
     '                    f = (lambda p: {"Sarung": 1}) if c.x < -.04 else (lambda p: {"Hips": .5, "LowerBack": .5})     # sarung pedang dan jimatnya; ikatan sabuk\n'),
])
edit("v5/scripts/pisah.py", [("def write_from(rig, P, start=1):", '''def sarung(rig, sk, P, start=1, putaran=9, step=3):
    """Miringkan sarung pedang ke depan-bawah di frame yang gagangnya menyentuh kerah mantel."""
    o = bpy.data.objects["Part3"]
    F = bagian(o)
    n = len(P)
    K = np.zeros(n)
    w = np.exp(-.5 * (np.arange(-15, 16) / 6.) ** 2)
    halus = lambda a: np.convolve(np.pad(a, 15, mode="edge"), w / w.sum(), "valid")
    for it in range(putaran):
        G = halus(K)
        for f in range(n):
            W, _ = sk.fk(P[f])
            b = sk.base(W, "Sarung")
            q = (b.inverted() @ MO.rot("X", 2.6 * G[f]) @ b).to_quaternion()
            P[f][0]["Sarung"] = q
            pb = rig.pose.bones["Sarung"]
            pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", q
            pb.keyframe_insert("rotation_quaternion", frame=start + f)
        bad, naik = [], np.zeros(n)
        for f in range(0, n, step):
            bpy.context.scene.frame_set(start + f)
            pts = [V(x) for x in titik(o)]
            if BVHTree.FromPolygons(pts, F["mantel"]).overlap(BVHTree.FromPolygons(pts, F["sarung"])):
                bad.append(f)
                naik[f:f + step] = 1
        print("SARUNG putaran", it, "frame menyentuh mantel", len(bad), "dari", len(range(0, n, step)), "miring maks %.1f derajat" % (2.6 * G.max()), flush=True)
        if not bad:
            break
        K = K + np.array([naik[max(0, i - 8):i + 9].max() for i in range(n)])
    return P


def write_from(rig, P, start=1):''')])
s = open("v5/scripts/gerak.py", encoding="utf8").read()
import re
n = s.count("pisah.ayun_aman(")
assert n == 3
s = s.replace("    pisah.ayun_aman(rig, MO.Skel(rig), P, start=T.F0)", "    pisah.sarung(rig, MO.Skel(rig), P, T.F0)\n    pisah.ayun_aman(rig, MO.Skel(rig), P, start=T.F0)")
s = s.replace("    pisah.ayun_aman(rig, MO.Skel(rig), P)\n", "    pisah.sarung(rig, MO.Skel(rig), P)\n    pisah.ayun_aman(rig, MO.Skel(rig), P)\n")
s = s.replace("        pisah.ayun_aman(rig, sk, P, tarik=tarik)", "        pisah.sarung(rig, sk, P)\n        pisah.ayun_aman(rig, sk, P, tarik=tarik)")
assert s.count("pisah.sarung(") == 3
open("v5/scripts/gerak.py", "w", encoding="utf8", newline=chr(10)).write(s)
# jari berhenti di permukaan foto: menutup sedikit lebih awal, foto masuk dari depan jari
edit("v5/scripts/gerak.py", [("jepit = T.ss(q, T.CATCH - 9, T.CATCH - 1)", "jepit = T.ss(q, T.CATCH - 11, T.CATCH - 3)"), ("(1 - T.ss(q, T.CATCH - 9, T.CATCH - 1))", "(1 - T.ss(q, T.CATCH - 11, T.CATCH - 3))")])
edit("v5/scripts/tangkap.py", [
    ("            t = held(CATCH)[0]\n", "            t, r1 = held(CATCH)\n            t = t + r1.to_matrix() @ V((-.05, 0, .10)) * min(1, u * 9)      # geser masuk lewat celah jempol, searah bidang kertas\n"),
    ("Matrix.Rotation(7.5 * u ** 1.2, 3,", "Matrix.Rotation(7.5 * max(0, u - .05) ** 1.2, 3,"),
    ("Matrix.Rotation(3.2 * u * math.sin(u * 4), 3, \"X\")", "Matrix.Rotation(3.2 * max(0, u - .05) * math.sin(u * 4), 3, \"X\")"),
])
# betis mengikuti kain celana pada langkah besar: tekukan kain di lutut lebih dekat ke tekukan kaki di bagian bawah
edit("v5/scripts/musashi.py", [("= k * (1 - .80 * low), k * .80 * low", "= k * (1 - .97 * low), k * .97 * low"), ("low = 1 - ss(p.z, .22, .66)", "low = 1 - ss(p.z, .26, .64)")])
print("rapi4 ok")
