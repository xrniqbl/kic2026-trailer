p = "v5/scripts/pisah.py"
s = open(p, encoding="utf8").read()
def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:90])
    s = s.replace(a, b)
r("                sk.arm(P[f], S, w + V((sx * .019 * g, 0, .002 * g)) * (1 - tetap), W[S + \"Hand\"].copy(), pole)\n",
'''                if S == "Right":                          # di kanan ada sarung pedang di dalam dan mantel di luar: menuju letak asli model, yang bebas tembusan
                    k = min(1, g / 5) * (1 - tetap)
                    aman = sum((H[b] + W[b] @ sk.rest[b].inverted() @ (sk.head["RightHand"] - sk.head[b]) for b in ("Hips", "Spine1")), V()) / 2
                    siku = sum((H[b] + W[b] @ sk.rest[b].inverted() @ (sk.head["RightForeArm"] - sk.head[b]) for b in ("Hips", "Spine1")), V()) / 2
                    arah = siku - a
                    pole = pole.lerp((arah - v * arah.dot(v)).normalized(), k).normalized()
                    q0, q1 = W["RightHand"].to_quaternion(), (W["Spine1"] @ sk.rest["Spine1"].inverted() @ sk.rest["RightHand"]).to_quaternion()
                    m = q0.slerp(q1 if q0.dot(q1) >= 0 else -q1, k * .8).to_matrix()
                    sk.arm(P[f], S, w.lerp(aman, k), m, pole)
                else:
                    sk.arm(P[f], S, w + V((sx * .019 * g, 0, .002 * g)) * (1 - tetap), W[S + "Hand"].copy(), pole)
''')
# catat benda mana yang disentuh, supaya jelas penyebabnya
r("        bad = {S: 0 for S in K}\n", "        bad, sebab = {S: 0 for S in K}, {}\n")
r("                    bad[S] += 1\n", '''                    bad[S] += 1
                    for b in ("badan", "sarung", "mantel"):
                        t = {i for i, _ in BVHTree.FromPolygons(pts, low).overlap(BVHTree.FromPolygons(pts, F[b]))}
                        if t:
                            sebab.setdefault((S, b), []).append((f, len(t)))
''')
r('"dari", len(range(0, n, step)), flush=True)', '"dari", len(range(0, n, step)), {f"{a} x {b}": (len(q), q[0][0], q[-1][0]) for (a, b), q in sebab.items()}, flush=True)')
open(p, "w", encoding="utf8", newline=chr(10)).write(s)
