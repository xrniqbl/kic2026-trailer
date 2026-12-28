def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8").write(s)
edit("v5/scripts/reruntuhan.py", [
("        if hole < .55 or sx > 0:\n", "        if alive(sx * W * .97, 1, .05):      # ujung bubungan hanya ada bila atap di bawahnya masih ada\n"),
])
edit("v5/scripts/tangkap.py", [
("into = c + n * (.62 - .455 * ss(q, CATCH + 46, N - 6))", "into = c + n * (.31 - .150 * ss(q, CATCH + 50, N - 6))"),
("pos = orbit.lerp(into, k2)", "pos = orbit.lerp(into, k2) + V((-.26, .02, .12)) * math.sin(math.pi * k2)      # lewat samping kepala, tidak menembusnya"),
("(.60, .76, 1), 95, 1.0)", "(.62, .78, 1), 190, 1.0)"),
])
