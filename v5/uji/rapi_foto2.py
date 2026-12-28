F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/dinding.py"
t = open(F, encoding="utf8").read()
a = "            pos.z = max(.45, pos.z)\n"
assert t.count(a) == 1
t = t.replace(a, "            pos.z = .45 + .10 * math.log(1 + math.exp(min(60, (pos.z - .45) / .10)))      # menjauh dari lantai dengan halus, tidak membentur batas\n")
open(F, "w", encoding="utf8", newline="\n").write(t)
