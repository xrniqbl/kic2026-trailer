"""Baju lebih berwarna, lampu di bawah kanopi."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/penonton.py", [('("Saturation", .12, 1.05), ("Value", .45, 1.35)', '("Saturation", .45, 1.15), ("Value", .50, 1.30)')])
edit("v5/scripts/baju_4b.py", [("(112, 58, 64)", "(142, 50, 38)")])
edit("v5/scripts/arena.py", [("def aula(VN, A):\n", '''def kanopi(A, VN):
    """Sisi bawah kanopi: panel logam dengan nat, lampu tanam, dan garis cahaya di tepinya."""
    z = 3.295
    panel, nat, lampu, garis = A.mat("panel kanopi", (.11, .11, .125), .6, .38), A.mat("nat", (.01, .01, .012), 0, .8), VN.glow("lampu tanam", (1, .80, .56), 9), VN.glow("garis kanopi", (.30, .62, 1), 4)
    A.cube("panel kanopi", (10.9, 4.9, .02), (0, FRONT - 1.6, z), panel, 0)
    for i in range(-4, 5):
        A.cube("nat", (.02, 4.9, .006), (i * 1.2, FRONT - 1.6, z - .012), nat, 0)
    for y in (-3.3, -2.0, -.7):
        A.cube("nat", (10.9, .02, .006), (0, FRONT + y + .65, z - .012), nat, 0)
        for i in range(-4, 4):
            A.cube("lampu tanam", (.17, .17, .012), ((i + .5) * 1.2, FRONT + y, z - .016), lampu, .03)
    A.cube("garis kanopi", (10.9, .05, .05), (0, FRONT - 4.08, z + .01), garis, 0)
    for x in (-3.4, 0, 3.4):
        d = A.light("AREA", (x, FRONT - 1.8, z - .05), (x, FRONT - 1.7, 0), (1, .84, .64), 60, 2.6).data
        d.volume_factor, d.specular_factor = .1, .3


def aula(VN, A):
'''), ("    lorong(A, VN, frame, floor)\n", "    kanopi(A, VN)\n    lorong(A, VN, frame, floor)\n")])
