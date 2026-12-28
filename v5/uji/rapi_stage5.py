R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/"


def ubah(f, L):
    t = open(R + f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:80])
        t = t.replace(a, b)
    open(R + f, "w", encoding="utf8").write(t)


ubah("scripts/v5l/kic_stage.py", [
    ("        H = Halangan(R.dg, np.array(tuju))\n", '''        H = Halangan(R.dg, np.array(tuju))
        W = np.array([tuple(o.matrix_world @ V(b)) for o in anak(piala) if o.type in ("MESH", "CURVE") for b in o.bound_box])
        H.lo, H.hi = np.vstack([H.lo, W.min(0) - .35 * METER]), np.vstack([H.hi, W.max(0) + .35 * METER])      # piala ikut dihindari
'''),
])
ubah("uji/cek_stage.py", [("    if f % 3 == 1:\n", "    if True:\n")])
print("DIUBAH")
