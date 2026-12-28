"""Garuda terbaca di malam hari: cahaya tepi biru dan isi hangat yang hanya mengenai burung; langit sedikit lebih terang. Lalu paket dan tugas uji5."""
import json
import os
import zipfile

R = "C:/Users/Iqbal/Documents/kic2026-trailer/"
F = R + "v5/scripts/v5l/sumber/kic_malam_scbd.py"
t = open(F, encoding="utf8").read()
L = [
("LANGIT = 1.0\n", "LANGIT = 1.8\nCAHAYA_BURUNG = 1.0          # cahaya tepi dan isi yang hanya mengenai Garuda; 0 = mati\n"),
("  langit malam      LANGIT     kabut: KABUT\n", "  langit malam      LANGIT     kabut: KABUT\n  Garuda saja       CAHAYA_BURUNG\n"),
("def bulan(s, pusat, S):", "def bulan(s, pusat, S, burung):"),
("l.energy, l.color, l.angle = .55,", "l.energy, l.color, l.angle = .9,"),
('''    o.rotation_euler = (-(a + V((0, 0, .62)))).to_track_quat("-Z", "Y").to_euler()
''', '''    o.rotation_euler = (-(a + V((0, 0, .62)))).to_track_quat("-Z", "Y").to_euler()
    L = keluarga(burung) if burung else []
    if CAHAYA_BURUNG <= 0 or not L:
        return
    k = bpy.data.collections.get("Malam | Hanya burung") or bpy.data.collections.new("Malam | Hanya burung")
    for x in L:
        if x.name not in k.objects:
            k.objects.link(x)
    samping = V((-a.y, a.x, 0))
    for nama, arah, kuat, warna in (("Malam tepi burung", a + V((0, 0, .45)), 5.0, (.50, .68, 1.0)), ("Malam isi burung", -a * .8 - samping * .5 + V((0, 0, .55)), 2.4, (1.0, .74, .48))):
        l = bpy.data.lights.new(nama, "SUN")
        l.energy, l.color, l.angle, l.volume_factor = kuat * CAHAYA_BURUNG, warna, math.radians(6), 0.0
        o = taruh(nama, l, None, pusat + V((0, 0, 210 * S)))
        o.rotation_euler = (-arah).to_track_quat("-Z", "Y").to_euler()
        o.light_linking.receiver_collection = k
'''),
("    bulan(s, pusat, S)\n", "    bulan(s, pusat, S, burung)\n"),
]
for a, b in L:
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, b)
open(F, "w", encoding="utf8", newline="\n").write(t)
B = R + "v5/scripts/v5l/sumber/bangun.py"
exec(compile(open(B, encoding="utf8").read(), B, "exec"), {"__file__": B, "__name__": "__main__"})
f = R + "v5/scripts/v5l/lukis_baru.py"
t = open(f, encoding="utf8").read()
if "FRAME_MALAM" not in t:
    t = t.replace("    for f in (385, 440, 500):\n", "    for f in map(int, os.environ.get(\"FRAME_MALAM\", \"385,440,500\").split(\",\")):\n")
    open(f, "w", encoding="utf8", newline="\n").write(t)
S = R + "v5/scripts/v5l/"
with zipfile.ZipFile(R + "v5/hasil/v5l/baru5.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(S)):
        if f.endswith((".py", ".json")) and f != "minta.py":
            z.write(S + f, f)
json.dump({"nama": "uji5", "kirim": {"v5/hasil/v5l/baru5.zip": "/content/baru5.zip"},
           "perintah": "set -e\nmkdir -p /content/uji5 /content/v5l5\ncd /content/v5l5\npython3 -c \"import zipfile; zipfile.ZipFile('/content/baru5.zip').extractall('.')\"\nB=/content/blender45/blender\n"
                       "$B -b --python-exit-code 1 --python lukis_baru.py -- tennis /content/uji5 40 || echo TENNIS GAGAL\n"
                       "FRAME_MALAM=385,500 $B -b /content/v5l/Garuda-uji4.blend --python-exit-code 1 --python lukis_baru.py -- malam /content/uji5 40",
           "ambil": ["/content/uji5/*.png"], "batas": 3000}, open(R + "v5/uji/tugas/uji5.json", "w", encoding="utf8"), indent=1)
print("SIAP")
