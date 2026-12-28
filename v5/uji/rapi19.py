"""Foto dan kertas juga menghindari benda pindai, dan paket Colab memuat aset nyata serta intro."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/kenangan.py", [
    ('nama = ("tiang", "gapura", "balai", "kiri", "kanan", "kiri2", "menara", "puing")', 'nama = ("tiang", "gapura", "balai", "kiri", "kanan", "kiri2", "menara", "puing", "batu", "bongkah", "tebing", "semak")'),
])
edit("v5/uji/tembus_dunia.py", [
    ('"menara", "puing", "lantai")', '"menara", "puing", "lantai", "batu", "bongkah", "tebing", "semak", "ranting", "gulma")'),
])
edit("v5/colab/kemas_hero.py", [
    ("shutil.rmtree(P", '''F += ["v5/scripts/intro.py", "v5/scripts/nyata.py", "v5/aset/layar_ponsel.jpg"]
A = [f"v5/dl/nyata/{n}" for n in ("kloppenheim_07_puresky", "bulan", "gunung", "mountainside", "namaqualand_cliff_02", "rock_face_01", "rock_face_02", "namaqualand_boulders_01",
                                   "rock_moss_set_02", "shrub_04", "weed_plant_02", "dry_branches_medium_01", "namaqualand_stones_01", "asphalt_02")] + ["v3/dl/polyhaven/grass_medium_01"]
for d in A:                                                  # langit, bulan, gunung, batu, dan tanaman nyata
    q = [f.replace("\\\\", "/") for f in glob.glob(d + "/**/*", recursive=True) if os.path.isfile(f)]
    assert q, "ASET KOSONG " + d
    F += q
shutil.rmtree(P'''),
])
edit("v5/colab/pratinjau_mesin.py", [('"lorong": 108,', '"lorong": 108, "intro": 84,')])
edit("v5/colab/pratinjau.sh", [
    ("for a in lorong arena tangkap", "for a in intro lorong arena tangkap"),
    ("[ $a = lorong ] ||", "[ $a = lorong ] || [ $a = intro ] ||"),
])
edit("v5/pratinjau.sh", [
    ("arena lorong akhir0 akhir1; do", "arena lorong intro akhir0 akhir1; do"),
    ("lorong:108 akhir:432; do", "lorong:108 intro:84 akhir:432; do"),
])
print("rapi19 ok")
