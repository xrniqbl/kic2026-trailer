"""Kertas melayang hanya boleh ada di bagian kenangan: hapus dari stage, arena, dan ending. Kertas ajakan di ending tetap ada."""
def load(p): return open(p, encoding="utf8").read()
def save(p, s): open(p, "w", encoding="utf8", newline=chr(10)).write(s)
def cut(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:80])
    i = s.index(a); j = s.index(b, i)
    return s[:i] + s[j:]
p = "v5/scripts/panggung.py"; s = load(p)
s = cut(s, '    files = sorted(glob.glob(ROOT + "/assets/photos/*.jpg"))', "    def frame(f):")
s = cut(s, "        for o, c, ax, sp, ph in papers:", "        u = f / N")
save(p, s)
p = "v5/scripts/arena.py"; s = load(p)
a = "steps = [flags(A, VN), visitors(), papers()]"
assert s.count(a) == 1
save(p, s.replace(a, "steps = [flags(A, VN), visitors()]"))
p = "v5/scripts/akhir.py"; s = load(p)
s = cut(s, "    P = []", "    def frame(f):")
s = cut(s, "        for o, c, ax, sp, ph, fall in P:", "    k = time.time()")
save(p, s)
print("kertas dihapus")
