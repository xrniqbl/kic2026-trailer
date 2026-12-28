R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/"


def ubah(f, L):
    t = open(R + f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:80])
        t = t.replace(a, b)
    open(R + f, "w", encoding="utf8").write(t)


ubah("uji/cek_stage2.py", [("import bmesh\nimport bpy\n", "import bpy\nimport bmesh\n")])
ubah("uji/cek_stage.py", [("GA.atur(LAHIR=False)", "GA.atur(LAHIR=False, TIBA=7.5, DURASI=10.0)")])
ubah("scripts/v5l/rakit.py", [
    ("import kic_gbk as GB\n", "import kic_gbk as GB\nimport kic_grading as GR\n"),
    ("LD.compositor(s)\n", "GR.warna(s)                                                       # grading yang sama dari awan sampai Senayan\nGR.grading(s)\n"),
])
print("DIUBAH")
