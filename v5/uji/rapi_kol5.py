F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_kolosal.py"
t = open(F, encoding="utf8").read()
a = "    burung.location = (burung.location.x, burung.location.y, 0)\n"
assert t.count(a) == 1
t = t.replace(a, '    if "kic_lokasi" not in burung:                                   # lokasi asli, supaya pengulangan tidak menumpuk geseran\n        burung["kic_lokasi"] = tuple(burung.location)\n    burung.location = (burung["kic_lokasi"][0], burung["kic_lokasi"][1], 0)\n')
# geseran dihitung dari lokasi dasar, bukan dari kunci yang sedang ditulis
b = "V((burung.location.x, burung.location.y, 0))"
assert t.count(b) == 1
t = t.replace(b, 'V((burung["kic_lokasi"][0], burung["kic_lokasi"][1], 0))')
open(F, "w", encoding="utf8").write(t)
G = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/uji/cek_tembus3.py"
t = open(G, encoding="utf8").read()
i = t.index("    k = [min("); j = t.index("    dekat[c.name]")
t = t[:i] + '''    k = [(99, "")]
    for x, y, z in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,-1),(0,0,1),(.7,.7,0),(-.7,.7,0),(.7,-.7,0),(-.7,-.7,0)):
        ok, q, _, _, o, _ = s.ray_cast(dg, e, V((x, y, z)).normalized(), distance=30)
        if ok: k.append(((q - e).length, o.name))
''' + t[j:]
open(G, "w", encoding="utf8").write(t)
