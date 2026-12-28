def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)

edit("v5/scripts/tangan.py", [
    ("    jepit=(((44, 38, 14), (50, 42, 18), (56, 54, 28), (58, 58, 32)), None))\n",
     "    angkat=(((22, 40, 22), (24, 42, 24), (28, 44, 24), (32, 46, 26)), ((.80, .38, .46), (.90, .40, .16), (.93, .36, .04))),      # mengait tutup peti dari bawah\n"
     "    pegang=(((30, 22, 8), (33, 25, 10), (40, 34, 16), (46, 40, 20)), None))      # foto dijepit: jari di belakang, jempol di depan\n"),
    ("SPLAY = dict(santai=.05, buka=.13, kait=.02, jepit=.03)", "SPLAY = dict(santai=.05, buka=.13, kait=.02, angkat=.04, pegang=.05)"),
    ("    else:                                                # jempol mencari ujung telunjuk dan jari tengah\n"
     "        tips = [chain(H[\"joint\"][n], want[n]) for n in (\"telunjuk\", \"tengah\")]\n"
     "        goal = (tips[0][3] * .62 + tips[1][3] * .38) + palm * .010 - along * .004\n",
     "    else:                                                # jempol menekan bantalan telunjuk, kertas di antaranya\n"
     "        Q, e = chain(H[\"joint\"][\"telunjuk\"], want[\"telunjuk\"]), want[\"telunjuk\"][2]\n"
     "        n = (palm - e * palm.dot(e)).normalized()\n"
     "        hold = Q[2].lerp(Q[3], .55) + n * .008\n"
     "        H[\"pegang\"], goal = (hold, e, n), hold + n * .009\n"),
    ("        print(\"JEPIT\", S,", "        print(\"PEGANG\", S,"),
    ("    out = {}\n    for n, D in want.items():\n",
     "    H.setdefault(\"tips\", {})[name] = sum((chain(H[\"joint\"][n], want[n])[3] for n in NAMES[:3]), V()) / 3\n    out = {}\n    for n, D in want.items():\n"),
    ('for p in ("santai", "buka", "kait", "jepit"):', 'for p in ("santai", "buka", "angkat", "pegang"):'),
])
edit("v5/scripts/musashi.py", [
    ('(("Part1_Mat", .62, .30), ("Part2_Mat", .58, .35), ("Part3_Mat", .82, .18))', '(("Part1_Mat", .5, 1.), ("Part2_Mat", .5, 1.), ("Part3_Mat", .66, .45))'),
    ('        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = rough, spec\n',
     '        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = rough, spec\n'
     '        if n == "Part2_Mat":                    # kulit wajah tembus cahaya sedikit, tidak kering\n'
     '            b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value = .18, .006\n'
     '            b.inputs["Subsurface Radius"].default_value = (1, .4, .25)\n'),
    ('    import hands\n    for S, s, sx in (("Left", "L", 1), ("Right", "R", -1)):\n        a = (J[s + "knu"]',
     '    import hands\n    import tangan\n    for S, s, sx in (("Left", "L", 1), ("Right", "R", -1)):\n        if S in tangan.HAND:\n            hands.AXES[S] = tuple(x.copy() for x in tangan.HAND[S]["axes"][:2])\n            continue\n        a = (J[s + "knu"]'),
])
print("ok")
