"""Bab kenangan1 memakai rekaman jalan 07_01 (08_01 terlalu cepat untuk panjang kaki model), dan tapakan disambung tanpa tumpang tindih."""
R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/"
U = {
"scripts/kaki.py": [
    ("            akhir[0][1], awal[0][0] = min(n - 1, t + 1), max(0, t)\n", "            akhir[0][1], awal[0][0] = t, t + 1                  # bergantian tepat, tanpa memaksa kedua kaki menjangkau sekaligus\n"),
],
"scripts/gerak.py": [
    ('("07_01", "08_01", "07_01")[ch]', '"07_01"'),
    ("(.005, -.011, .005)[ch])", ".005)"),
],
"scripts/kenangan.py": [("rig.location.z -= (.040, .024, .040)[ch]", "rig.location.z -= .040")],
"scripts/v5l/lukis_kaki.py": [
    ("-.011 - .024)", ".005 - .040)"),
    ('rig.location.z -= .024 if nama == "kenangan1" else .040', "rig.location.z -= .040"),
],
"uji/cek_melayang.py": [('("kenangan1", 30, 282, -.011)', '("kenangan1", 30, 282, .005)')],
}
T = {}
for f, L in U.items():
    t = open(R + f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:90])
        t = t.replace(a, b)
    T[f] = t
for f, t in T.items():
    open(R + f, "w", encoding="utf8", newline="\n").write(t)
print("DIUBAH", list(T))
