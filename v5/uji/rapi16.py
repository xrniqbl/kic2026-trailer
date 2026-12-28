"""Hero: arah siku dihaluskan sepanjang waktu supaya lengan tidak tersentak, dan kaki terangkat lebih cepat supaya tidak terseret."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/pisah.py", [
    ("        MO.write_from(rig, P, start)\n    return P\n\n\ndef ayun_aman(", "        haluskan_siku(sk, P)\n        MO.write_from(rig, P, start)\n    return P\n\n\ndef ayun_aman("),
    ("def lengan(rig, sk, P, start=1,", '''def haluskan_siku(sk, P, sigma=3.):
    """Letak pergelangan dan arah tangan tetap; hanya arah siku yang dibuat berubah pelan, jadi lengan tidak tersentak."""
    n, r = len(P), int(3 * sigma)
    w = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    for S in ("Left", "Right"):
        T, A = [], np.zeros((n, 3))
        for f, p in enumerate(P):
            W, H = sk.fk(p)
            a, e, h = (H[S + b] for b in ("Arm", "ForeArm", "Hand"))
            v = (h - a).normalized()
            q = (e - a) - v * (e - a).dot(v)              # makin lurus lengannya, makin kecil suaranya dalam rata-rata
            A[f] = q[:]
            T.append((h.copy(), W[S + "Hand"].copy()))
        B = np.pad(A, ((r, r), (0, 0)), mode="edge")
        B = np.stack([np.convolve(B[:, k], w / w.sum(), "valid") for k in range(3)], 1)
        for f, p in enumerate(P):
            if np.linalg.norm(B[f]) > 1e-4:
                sk.arm(p, S, *T[f], V(B[f]))


def lengan(rig, sk, P, start=1,'''),
])
edit("v5/scripts/musashi.py", [
    ("            if v[i] < .022:\n", "            if v[i] < .014:\n"),
    ("v[j + 1] >= .022:\n", "v[j + 1] >= .014:\n"),
    ("(j - i + 2)) ** 1.3\n", "(j - i + 2)) ** .85\n"),
])
print("rapi16 ok")
