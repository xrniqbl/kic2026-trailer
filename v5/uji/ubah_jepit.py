def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)
edit("v5/scripts/tangkap.py", [
    # lengkung kertas dihitung dari titik jepit, jadi titik itu tidak pernah lepas dari jari
    ("        key(main_sheet, f, c, r)\n        fl = math.sin(q * .55)\n", "        fl = math.sin(q * .55)\n"),
    ("        curl(main_sheet, f, lengkung=(1 - hold) * .55 * fl + hold * (.35 + .12 * math.sin(q * .8)) * (1 - flat) + .06 * flat, gulung=(1 - hold) * .8 * math.sin(q * .38) + .10 * hold * math.sin(q * .9) * (1 - flat), lipat=.35 * (1 - flat) * hold)\n",
     '''        bend = dict(lengkung=(1 - hold) * .55 * fl + hold * (.22 + .10 * math.sin(q * .5)) * (1 - flat) + .03 * flat,
                    gulung=(1 - hold) * .8 * math.sin(q * .38) + .08 * hold * math.sin(q * .6) * (1 - flat), lipat=.15 * (1 - flat) * hold)
        curl(main_sheet, f, **bend)
        px, pz = w * .5 - .034, -(h0 * .5 - .022)
        push = (bend["lengkung"] * .30 * h0 * (px / (w / 2)) ** 2 + bend["gulung"] * .22 * h0 * math.sin(px / w * 5 + pz / h0 * 3)
                + bend["lipat"] * .20 * h0 * ((px / w + pz / h0) * 1.1) ** 2)
        c = c - r.to_matrix() @ V((0, push, 0)) * (hold if q < CATCH else 1)
        key(main_sheet, f, c, r)
'''),
    ("(V((-.25, .62, .22)) if q % 2 == 0 else V((-.60, -.42, .16)))", "(V((-.12, .50, .10)) if q % 2 == 0 else V((.50, -.30, .10)))"),
])
edit("v5/scripts/kotak.py", [("cam.location = t + V((.62, .34, .26))", "cam.location = t + (V((-.50, .42, .10)) if g % 2 == 0 else V((-.30, .30, -.42)))")])
