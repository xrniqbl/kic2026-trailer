"""Daun pohon stadion lebih kecil, lebih banyak, dan berujung lancip."""
F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/sumber/kic_tennis_indoor.py"
t = open(F, encoding="utf8").read()
L = [
    ("            for _ in range(115):\n", "            for _ in range(300):\n"),
    ("r.uniform(.09, .15), r.uniform(.15, .27)", "r.uniform(.045, .080), r.uniform(.10, .17)"),
    ("j.tambah([p - w * x - g * y, p + w * x - g * y, p + w * x * .6 + g * y, p - w * x * .6 + g * y], [(0, 1, 2, 3)], 1)", "j.tambah([p - g * y, p + w * x - g * y * .15, p + g * y, p - w * x - g * y * .15], [(0, 1, 2, 3)], 1)"),
]
for a, b in L:
    assert t.count(a) == 1, (t.count(a), a[:90])
    t = t.replace(a, b)
open(F, "w", encoding="utf8", newline="\n").write(t)
print("DIUBAH")
