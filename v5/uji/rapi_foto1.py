R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/"
U = {
"kenangan.py": [
('''    """Arus foto (meter): mengalir terus, ditambah dorongan di setiap ketukan."""
    b = q / 9
    n = math.floor(b)
    return q * .095 + .62 * (n + out(b - n))
''', '''    """Arus foto (meter): mengalir terus dan mengalun mengikuti ketukan; lajunya berubah halus, tidak melompat."""
    b = q / 9
    return q * .095 + .62 * (b - .75 * math.sin(2 * math.pi * (b + .35)) / (2 * math.pi))
'''),
('''    d = min(d, 2.25 / max(.01, abs(math.sin(a))))      # kamera tetap di antara dua baris tiang batu
''', '''    batas = 2.25 / max(.01, abs(math.sin(a)))          # kamera tetap di antara dua baris tiang batu
    d = min(d, batas) - .12 * math.log(1 + math.exp(-abs(d - batas) / .12))      # peralihan halus, selalu di bawah batas
'''),
],
"dinding.py": [
('''            e = out((q - (2 if tengah else 3 + 1.1 * (i % 9) + 1.4 * abs(c))) / 34)
''', '''            x = min(1., max(0., (q - (2 if tengah else 3 + 1.1 * (i % 9) + 1.4 * abs(c))) / 36))
            e = out(x * x * 1.18 / (x + .18))       # berangkat dari diam, bukan langsung melesat
'''),
],
"tangkap.py": [
("getar * (.16 + .10 * math.sin(q * 1.9))", "getar * (.16 + .08 * math.sin(q * 1.15))"),
("+ .14 * getar * math.sin(q * 1.5)", "+ .10 * getar * math.sin(q * .95)"),
],
}
T = {}
for f, L in U.items():
    t = open(R + f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:80])
        t = t.replace(a, b)
    T[f] = t
for f, t in T.items():
    open(R + f, "w", encoding="utf8", newline="\n").write(t)
print("DIUBAH", list(T))
