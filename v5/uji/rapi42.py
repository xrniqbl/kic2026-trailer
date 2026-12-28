"""Garuda: rona emas, jalur bebas tabrakan, sayap lebih terbentang saat diam, ruang di atas kepala."""
import re


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


p = "v5/scripts/garuda.py"
s = open(p, encoding="utf8").read()
s, n = re.subn(r"JALUR = \[.*?\]\n", '''JALUR = [(0., .10, 1.55), (.70, -.95, 1.95), (2.20, -.75, 2.50), (3.00, .70, 3.00), (1.80, 2.45, 3.45), (-1.60, 3.05, 3.80), (-5.30, 2.25, 4.05), (-7.40, -.40, 4.15), (-6.30, -3.80, 4.05), (-2.90, -5.70, 3.95),
         (1.70, -5.80, 3.95), (5.70, -4.10, 4.00), (7.30, -1.10, 4.05), (6.00, 1.20, 4.10), (3.40, 1.95, 4.20), (1.35, 1.20, 4.70), (.35, .35, 5.80), (.0, .05, 7.25), (.0, .0, 8.40)]
''', s, count=1, flags=re.S)
assert n == 1
open(p, "w", encoding="utf8", newline="\n").write(s)
edit(p, [
    ("(1, .055, .002, 1), 1, (1, .52, .10, 1)", "(1, .13, .001, 1), 1, (1, .70, .13, 1)"),
    ("= (1, .14, .006, 1)", "= (1, .27, .004, 1)"),
    ("= (1, .30, .025, 1)", "= (1, .46, .020, 1)"),
    ("campur(5.0, 2.9, ss(x, .1, 1.7))", "campur(4.6, 2.3, ss(x, .1, 1.7))"),
    ("sapu = [campur(-3, 13, H)", "sapu = [campur(-3, 5, H)"),
])
edit("v5/scripts/panggung.py", [("1.55 * ss(u, .52, .72)))", "1.85 * ss(u, .52, .72)))"), ("24 - 2 * ss(u, .1, .6)", "24 - 3 * ss(u, .1, .6)")])
print("rapi42 ok")
