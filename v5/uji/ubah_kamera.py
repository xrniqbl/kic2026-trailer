p = "v5/scripts/tangkap.py"
s = open(p, encoding="utf8").read()
def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:90])
    s = s.replace(a, b)
r("        near = V((-.13, -.36, -.02)) + h\n", "        near = V((-.27, -.40, .0)) + h          # foto di samping kanan wajah, tidak tertutup kepala\n")
r("        look = (h[\"Neck\"] + V((.10, -.60, .22)))", '''        for mid, rad in ((h["Head"] + V((0, 0, .08)), .27), (h["Head"] + V((0, .06, .26)), .27)):      # kepala dan kuncir tidak boleh ditembus kamera
            d = pos - mid
            if d.length < rad:
                pos = mid + (d + V((-.25, 0, 0)) * (1 - d.length / rad)).normalized() * rad
        look = (h["Neck"] + V((.10, -.60, .22)))''')
r("V((-.26, .02, .12)) * math.sin(math.pi * k2)", "V((-.34, .02, .06)) * math.sin(math.pi * k2)")
open(p, "w", encoding="utf8", newline="\n").write(s)
