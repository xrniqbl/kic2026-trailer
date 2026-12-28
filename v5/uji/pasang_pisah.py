import re
def load(p): return open(p, encoding="utf8").read()
def save(p, s): open(p, "w", encoding="utf8", newline=chr(10)).write(s)
p = "v5/scripts/gerak.py"; s = load(p)
def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:90])
    s = s.replace(a, b)
r("import tangan\n", "import pisah\nimport tangan\n")
r("    kain.ayun(rig, MO.Skel(rig), P, start=T.F0)", "    pisah.lengan(rig, MO.Skel(rig), P, T.F0, lambda S, f: MO.ss(f, T.CATCH - 30, T.CATCH - 8) if S == \"Right\" else 0)\n    kain.ayun(rig, MO.Skel(rig), P, start=T.F0)")
r("    kain.ayun(rig, MO.Skel(rig), P)", "    pisah.lengan(rig, MO.Skel(rig), P)\n    kain.ayun(rig, MO.Skel(rig), P)")
r("        import intro3d as I\n\n        def tarik", "        import intro3d as I\n        pisah.lengan(rig, sk, P, 1, lambda S, f: MO.ss(f - I.PRE, I.REACH + 4, I.REACH + 26) if S == \"Right\" else 0)\n\n        def tarik")
save(p, s)
# mantel dan lengannya dibiarkan berkibar seperti di file asli; tidak jatuh menembus sarung pedang
p = "v5/scripts/kain.py"; s = load(p)
r("(-.78, .52, .68)], .34, 60, 7.5, .11)", "(-.78, .52, .68)], .05, 70, 8., .05)")
r("(-.10, .62, .56)], .30, 62, 7.5, .10)", "(-.10, .62, .56)], .05, 70, 8., .05)")
s = s.replace("], .62, 55, 7., .09)", "], .10, 65, 8., .05)")
save(p, s)
print("pisah terpasang", s.count(".10, 65, 8., .05"))
