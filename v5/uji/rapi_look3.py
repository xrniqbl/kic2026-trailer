"""Pita emas lebih halus dan tidak memutih, lampu pilar stadion lebih terang, lalu tugas uji3 untuk melihat hasilnya."""
import json

R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/"
U = {
    "scripts/v5l/kic_kolosal.py": [
        ('(1.0, .66, .22), (1.0, .24, .03), 9.0)', '(1.0, .60, .18), (1.0, .24, .03), 3.6)'),
        ('"Scale": 1.1 / jari, "Detail": 3.0}).outputs[1]', '"Scale": .55 / jari, "Detail": 1.0}).outputs[1]'),
        ('g.h("POWER", u, .8), jari * .85)', 'g.h("POWER", u, 1.2), jari * .55)'),
        ('lembut(r.normal(0, 1, X.shape), 9) * jari * (.05 + .16 * j)', 'lembut(r.normal(0, 1, X.shape), 34) * jari * (.08 + .26 * j)'),
    ],
    "scripts/v5l/kic_gbk.py": [("WATT_PILAR = 4200.0 ", "WATT_PILAR = 16000.0")],
}
T = {}
for f, L in U.items():
    t = open(R + f, encoding="utf8").read()
    for a, b in L:
        assert t.count(a) == 1, (f, t.count(a), a[:90])
        t = t.replace(a, b)
    T[f] = t
for f, t in T.items():
    open(R + f, "w", encoding="utf8", newline="\n").write(t)
json.dump({
    "nama": "uji3",
    "kirim": {"v5/hasil/v5l/skrip.zip": "/content/skrip3.zip"},
    "perintah": "set -e\nmkdir -p /content/uji3\ncd /content/v5l\npython3 -c \"import zipfile; zipfile.ZipFile('/content/skrip3.zip').extractall('.')\"\nB=/content/blender45/blender\n"
                "$B -b --disable-autoexec Garuda.blend --python-exit-code 1 --python rakit.py -- /content/v5l/Garuda-uji3.blend\n"
                "$B -b Garuda-uji3.blend --python-exit-code 1 --python lukis_look.py -- /content/uji3 96 444,503 || echo LOOK GAGAL\n"
                "$B -b Garuda-uji3.blend --python-exit-code 1 --python lukis.py -- /content/uji3 48 100 46,110,385,416,440,500",
    "ambil": ["/content/uji3/*.png"], "batas": 4000}, open(R + "uji/tugas/uji3.json", "w", encoding="utf8"), indent=1)
print("DIUBAH", list(T))
