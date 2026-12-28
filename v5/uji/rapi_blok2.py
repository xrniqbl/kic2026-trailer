F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_blok.py"
t = open(F, encoding="utf8").read()
a = "    n2 = round(n * r.uniform(.80, .92))\n"
assert t.count(a) == 1
t = t.replace(a, "    n = max(n, LANTAI[0] + 3)\n    n2 = max(LANTAI[0], round(n * r.uniform(.80, .92)))\n")
open(F, "w", encoding="utf8").write(t)
