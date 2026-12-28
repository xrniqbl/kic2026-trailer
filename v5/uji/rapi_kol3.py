F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_kolosal.py"
t = open(F, encoding="utf8").read()
a = "    burung, stadion = cari(BURUNG), cari(STADION)\n"
assert t.count(a) == 1
t = t.replace(a, a + "    bpy.context.view_layer.update()                                  # objek yang baru dibuat belum punya matriks dunia\n")
open(F, "w", encoding="utf8").write(t)
