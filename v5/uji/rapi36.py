"""Batang di dinding lorong, orang terdekat kamera, dan pembagian render ke dua mesin."""


def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\n").write(s)


edit("v5/scripts/arena.py", [
    ('A.cube("dinding", (17, .2, 3.4), (sx * 11.9,', 'A.cube("dinding", (17, .2, 3.4), (sx * 12.2,'),
    ("    jalur = []\n    for x, y in want:\n", '''    def polos_dekat(x, y, k):
        """Baju polos tidak dipakai orang yang lewat dekat di depan kamera; di sana dipilih yang berbaju HOK Bandung atau bermotif."""
        if not k.name.startswith("jln_4"):
            return False
        for f in range(0, N + 1, 12):
            (a, b), (kx, ky) = tempat(x, y, k["laju"], f), kamera(f)[:2]
            if 0 < b - ky < 5.5 and abs(a - kx) < 3:
                return True
        return False
    jalur = []
    for x, y in want:
'''),
    ('if bebas(x, y, k["laju"])), None)', 'if bebas(x, y, k["laju"]) and not polos_dekat(x, y, k)), None)'),
])
edit("v5/scripts/simpan_scene.py", [("tangkap=(60, 30, 178), arena", "tangkap=(60, 30, 178), dinding=(10, 0, 144), arena"), ('    if skrip == "panggung":\n', '    if skrip in ("panggung", "arena"):\n')])
edit("v5/scripts/kumpulkan.py", [('"tangkap", "arena",', '"tangkap", "dinding", "arena",'), ('"baju", "altar"', '"baju", "baju_4b", "altar"')])
# paket
edit("v5/colab/kemas_hero.py", [
    ('F += ["v5/scripts/intro.py",', 'F += ["v5/scripts/dinding.py", "v5/scripts/penonton.py", "v3/scripts/venue3d.py", "v5/aset/baju/4b.png"] + [f.replace("\\\\", "/") for f in sorted(glob.glob("assets/stage/*.png") + glob.glob("assets/photos/*.jpg"))]\nF += ["v5/scripts/intro.py",'),
    ("audio/film_v5b.wav", "audio/film_v5c.wav"),
])
# pekerja: scene baru, bagian per mesin
edit("v5/colab/final_kerja.py", [
    ('("tangkap", "tangkap", "", [], 30, 178), ', '("tangkap", "tangkap", "", [], 30, 178), ("dinding", "dinding", "", [], 0, 144), '),
    ("os.makedirs(KIRIM, exist_ok=True)\n", "BAGIAN = os.environ.get(\"BAGIAN\", \"\").split()\nif BAGIAN:\n    KERJA = sorted((k for k in KERJA if k[0] in BAGIAN), key=lambda k: BAGIAN.index(k[0]))\nos.makedirs(KIRIM, exist_ok=True)\n"),
])
edit("v5/colab/final_perintah.py", [('"SAMPEL": os.environ.get("SAMPEL", "32")}', '"SAMPEL": os.environ.get("SAMPEL", "32"), "BAGIAN": os.environ.get("BAGIAN", "").replace("+", " ")}')])
edit("v5/colab/final_kendali.py", [
    ('UNDUH = D + "/final"\nS, FASE, BIARKAN = "kicfin", sys.argv[1], "biarkan" in sys.argv\n', 'S, FASE, BIARKAN = os.environ.get("SESI", "kicfin"), sys.argv[1], "biarkan" in sys.argv\nUNDUH, SUDAH = f"{D}/final/{S}", f"{D}/sudah_{S}.txt"\n'),
    ('    print(time.strftime("%H:%M:%S"), *(', '    print(time.strftime("%H:%M:%S"), S, *('),
    ('open(D + "/sudah.txt", "w")', 'open(SUDAH, "w")'), ('kirim(D + "/sudah.txt", "/content/sudah.txt")', 'kirim(SUDAH, "/content/sudah.txt")'),
    ('"--env", f"FASE={FASE}",', '"--env", f"FASE={FASE}", "--env", "BAGIAN=" + os.environ.get("BAGIAN", ""),'),
])
s = open("v5/colab/final_kendali.py", encoding="utf8").read()
s = s.replace('"/tmp/buat.py"', 'f"/tmp/buat_{S}.py"')
open("v5/colab/final_kendali.py", "w", encoding="utf8", newline="\n").write(s)
edit("v5/colab/final_akhir.py", [('"tangkap": (30, 178),', '"tangkap": (30, 178), "dinding": (0, 144),'), ("trailer-kic2026-v5b.mp4", "trailer-kic2026-v5c.mp4"), ("trailer-kic2026-v5b-share.mp4", "trailer-kic2026-v5c-share.mp4")])
edit("v5/colab/final_rakit.py", [('"103.95"', '"109.95"'), ("/audio/film_v5b.wav", "/audio/film_v5c.wav")])
s = open("v5/colab/final_root.sh", encoding="utf8").read()
s = s.replace("PYTHONUNBUFFERED=1 python3", 'PYTHONUNBUFFERED=1 SESI="${SESI:-kicfin}" BAGIAN="$BAGIAN" GPU="${GPU:-A100 G4 L4 T4+ T4}" python3')
open("v5/colab/final_root.sh", "w", encoding="utf8", newline="\n").write(s)
print("rapi36 ok")
