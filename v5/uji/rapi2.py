def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline=chr(10)).write(s)
edit("v5/scripts/gerak.py", [("jepit = T.ss(q, T.CATCH - 5, T.CATCH + 3)", "jepit = T.ss(q, T.CATCH - 9, T.CATCH - 1)"),
                             ("(1 - T.ss(q, T.CATCH - 5, T.CATCH + 3))", "(1 - T.ss(q, T.CATCH - 9, T.CATCH - 1))")])
# ujung celana mengikuti betis lebih lembut
edit("v5/scripts/musashi.py", [("= k * (1 - .92 * low), k * .92 * low", "= k * (1 - .80 * low), k * .80 * low"), ("low = 1 - ss(p.z, .30, .58)", "low = 1 - ss(p.z, .22, .66)")])
# bahan mantel tetap asli; cahaya tepinya yang diredupkan dan dilebarkan
edit("v5/scripts/tangkap.py", [("(.62, .78, 1), 190, 1.0)", "(.62, .78, 1), 70, 2.4)")])
edit("v5/scripts/kenangan.py", [("((.55, .72, 1), 170, 1.), ((.60, .76, 1), 90, 1.)", "((.55, .72, 1), 80, 2.2), ((.60, .76, 1), 45, 2.2)")])
edit("v5/scripts/kotak.py", [("((.55, .72, 1), 105, 1.)", "((.55, .72, 1), 55, 2.2)")])
