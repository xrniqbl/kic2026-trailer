"""Lengan hero menggantung dekat badan dan mengayun dari bahu; tangan kanan tidak lagi ditarik ke pose memegang pedang."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/musashi.py", [
    ("def lift(sk, P, height=.045):\n", '''BUKA = dict(Left=11., Right=8.)         # derajat lengan atas dari badan; secukupnya supaya tangan tidak menyentuh celana lebar


def ayun_lengan(sk, P, bobot=None):
    """Lengan tergantung dari bahu dan mengayun berlawanan dengan kaki, seperti orang berjalan biasa.

    Siku lebih menekuk saat tangan di depan, lengan bawah menyusul lengan atas, dan tangan masuk sedikit ke depan paha.
    bobot(S, f) -> 0..1: seberapa kuat menggantikan gerak lengan yang sudah ada."""
    import hands
    import numpy as np
    n = len(P)
    if not n:
        return P
    H = [sk.fk(p)[1] for p in P]
    r = np.arange(-6, 7)
    w = np.exp(-.5 * (r / 2.) ** 2)
    halus = lambda a: np.convolve(np.pad(a, 6, mode="edge"), w / w.sum(), "valid")
    for S, O, sx in (("Left", "Right", 1), ("Right", "Left", -1)):
        A = halus(np.array([h["Hips"].y - h[O + "Foot"].y for h in H]))
        A = np.where(A > 0, A * .95, A * (.80 if S == "Left" else .42)) + .05      # sarung pedang ada di belakang tangan kanan
        A = np.clip(halus(A), -.34, .46)
        L1, L2 = (sk.head[S + "ForeArm"] - sk.head[S + "Arm"]).length, (sk.head[S + "Hand"] - sk.head[S + "ForeArm"]).length
        for f, p in enumerate(P):
            k = bobot(S, f) if bobot else 1.
            if k <= 0:
                continue
            a, lag = A[f], A[max(0, f - 2)]
            maju = max(0., lag)
            b, c = math.radians(BUKA[S]), math.radians(21) + .55 * maju
            b2 = b - .42 * maju
            q = p[0][S + "Shoulder"]
            q0 = q.copy()
            q0.identity()
            p[0][S + "Shoulder"] = q.slerp(q0 if q.dot(q0) >= 0 else -q0, .75 * k)     # bahu turun, tidak terangkat
            h = sk.fk(p)[1]
            u = V((sx * math.sin(b), -math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b)))
            d = V((sx * math.sin(b2), -math.sin(lag + c) * math.cos(b2), -math.cos(lag + c) * math.cos(b2)))
            siku = h[S + "Arm"] + u * L1
            tangan = siku + d * L2
            lurus = (tangan - h[S + "Arm"]).normalized()
            pole = siku - h[S + "Arm"]
            pole = pole - lurus * pole.dot(lurus)
            tip = d + V((-sx * .10, .02, -.34)) + V((0, .45 * (a - lag), 0))           # pergelangan lemas, jatuh oleh beratnya
            m = hands.orient(S, sk.rest[S + "Hand"], tip, V((-sx, .30, 0)))
            sk.arm(p, S, tangan, m, pole, k)
    return P


def lift(sk, P, height=.045):
'''),
    ("        arms(sk, p)\n        P.append(p)\n", "        P.append(p)\n    ayun_lengan(sk, P)\n"),
])
s = open("v5/scripts/pisah.py", encoding="utf8").read()
i, j = s.index('                if S == "Right":                          # di kanan'), s.index("        haluskan_siku(sk, P)\n        MO.write_from(rig, P, start)")
s = s[:i] + '''                maju = -.010 * g if S == "Right" else 0          # kanan: ke depan, menjauh dari sarung pedang di belakang tangan
                sk.arm(P[f], S, w + V((sx * .009 * g, maju, .002 * g)) * (1 - tetap), W[S + "Hand"].copy(), pole)
''' + s[j:]
a = "min(.95, g * .14) * tetap + min(.45, g * .05) * (1 - tetap)"
assert s.count(a) == 1
s = s.replace(a, "min(.95, g * .14) * tetap + min(.20, g * .02) * (1 - tetap)")
a = "luar = V((.35 if S == \"Left\" else -.35, 1, .05))"
assert s.count(a) == 1
s = s.replace(a, "luar = V((.12 if S == \"Left\" else -.12, 1, .05))")
open("v5/scripts/pisah.py", "w", encoding="utf8", newline="\n").write(s)
s = open("v5/scripts/gerak.py", encoding="utf8").read()
a = "        P = MO.smooth(MO.grab(rig, total), lambda n: 1.7 if any(k in n for k in (\"Arm\", \"Hand\", \"Shoulder\")) else 1.1)\n"
assert s.count(a) == 1
s = s.replace(a, '''        P = MO.grab(rig, total)
        import intro3d as I
        ujung = dict(Left=(I.OPEN - 34, I.OPEN - 8), Right=(I.REACH - 14, I.REACH + 4))      # sesudah ini lengan memakai gerak membuka peti
        M.ayun_lengan(sk, P, lambda S, f: 1 - MO.ss(f - I.PRE, *ujung[S]))
        P = MO.smooth(P, lambda n: 1.7 if any(k in n for k in ("Arm", "Hand", "Shoulder")) else 1.1)
''')
s = s.replace('{"santai": .85, "buka": .15 + .12 * MO.noise(', '{"santai": .97, "buka": .03 + .05 * MO.noise(')
open("v5/scripts/gerak.py", "w", encoding="utf8", newline="\n").write(s)
print("rapi30 ok")
