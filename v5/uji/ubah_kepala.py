def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)
edit("v5/scripts/musashi.py", [
    ('ladder(v.co.z, [("Neck", 1.50), ("Neck1", 1.525), ("Head", 9)]) if o.name == "Part2"', 'w_head(v.co) if o.name == "Part2"'),
    ("def w_coat(p):", '''def w_head(p):
    """Rahang dan dagu ikut kepala, bukan leher; batasnya garis miring dari bawah dagu ke tengkuk. Tanpa ini wajah tertarik memanjang saat kepala diputar."""
    k = ss(p.z - (1.492 + .52 * (p.y + .085)), -.014, .004)
    return mix(ladder(p.z, [("Neck", 1.485), ("Neck1", 9)]), {"Head": 1}, k)


def w_coat(p):'''),
])
edit("v5/scripts/gerak.py", [
    ("lurus(sk, p, yaw, down - 9, k)      # kepala model aslinya menunduk, jadi wajah selalu tertutup rambut", "lurus(sk, p, yaw, down - TUNDUK, k)      # down = 0 berarti wajah benar-benar lurus ke depan"),
    ('SOLE = M.J["Lball"].z ', 'TUNDUK = 19                    # derajat wajah menunduk pada pose asli model, diukur dari profilnya\nSOLE = M.J["Lball"].z '),
])
