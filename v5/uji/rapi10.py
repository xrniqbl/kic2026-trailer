"""Reruntuhan memakai langit foto, bulan NASA, gunung nyata, dan benda hasil pindai."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/reruntuhan.py", [
    ("import bpy\nfrom mathutils", "import bpy\nimport nyata\nfrom mathutils"),
    ('''    for i, (dy, h, c) in enumerate(((26, 13, (.012, .024, .060)), (44, 23, (.022, .045, .105)), (66, 34, (.040, .080, .170)), (92, 31, (.070, .130, .250)))):
        mountains(y1 - dy, 90 + 45 * i, h, c, 40 + i, -3)
''', ""),
    ('''    sky(far - 10, (.16, .24, .42), (.050, .10, .26), (.008, .014, .055))
    stars(far - 9, 420, 95, (18, 86))
    moon((-15, far, 57), 18)
''', '''    bulan = V((-15, far, 57))
    nyata.langit(root, bulan - V((0, mid, 0)))
    nyata.gunung(root, (0, mid))
    nyata.bulan(root, bulan, 7.5, (0, mid, 1.5))
    nyata.hiasi(root, y0, y1)
'''),
])
s = open("v5/scripts/kenangan.py", encoding="utf8").read()
i, j = s.index("def around("), s.index("def singkirkan(")
s = s[:i] + '''def around(RU, c, r):
    """Langit dan gunung dari nyata.py sudah mengelilingi pelataran, jadi tidak ada yang perlu ditambah."""


''' + s[j:]
open("v5/scripts/kenangan.py", "w", encoding="utf8", newline="\n").write(s)
print("rapi10 ok")
