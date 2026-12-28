"""Garuda lebih bercahaya dan melayang bebas di atas logo."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/garuda.py", [
    ("(.0, .35, 6.95), (.0, .0, 7.75)]", "(.0, .35, 7.25), (.0, .0, 8.15)]"),
    # badan bulu gelap, urat dan tepi jauh lebih terang: tampak menyala dari dalam
    ("campur(2.6, 1., ss(x, .1, 1.7))", "campur(5.0, 2.9, ss(x, .1, 1.7))"),
    ('hitung("MULTIPLY", hitung("POWER", gel, 3.), .30), .05)', 'hitung("MULTIPLY", hitung("POWER", gel, 3.), .22), .022)'),
    ("dasar=(.10, .030, .004)", "dasar=(.035, .010, .001)"),
    ('hitung("MULTIPLY", lw.outputs["Facing"], .16)', 'hitung("MULTIPLY", hitung("POWER", lw.outputs["Facing"], 2.), .40)'),
    ("campur(.60, .17, ss(x, .2, 1.8)) + .20", "campur(.85, .42, ss(x, .2, 1.8)) + .30"),
    ('np.repeat((g["besar"] * 3.9)[:, None], 3, 1)', 'np.repeat((g["besar"] * 4.6)[:, None], 3, 1)'),
])
edit("v5/scripts/panggung.py", [("1.35 * ss(u, .52, .72)))", "1.55 * ss(u, .52, .72)))")])
print("rapi41 ok")
