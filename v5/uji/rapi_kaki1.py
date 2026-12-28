R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/"


def ubah(f, L):
    t = open(R + f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:80])
        t = t.replace(a, b)
    open(R + f, "w", encoding="utf8").write(t)


ubah("musashi.py", [
    ("def stroll(rig, root, total, clip=\"07_01\", look=None):", "def stroll(rig, root, total, clip=\"07_01\", look=None, lantai=.005):"),
    ("    k = MO.lock_feet(sk, P)\n    lift(sk, P)\n    MO.write(rig, P)\n    print(\"JALAN siklus\"", "    k = MO.lock_feet(sk, P)\n    import kaki\n    kaki.lurus(sk, P, lantai)\n    MO.write(rig, P)\n    print(\"JALAN siklus\""),
])
ubah("gerak.py", [
    ("lambda f: Q.look(ch, f + 1 - Q.F0))\n", "lambda f: Q.look(ch, f + 1 - Q.F0), (.005, -.011, .005)[ch])      # tinggi lantai = lantai adegan setelah rangka diturunkan\n"),
])
print("DIUBAH")
