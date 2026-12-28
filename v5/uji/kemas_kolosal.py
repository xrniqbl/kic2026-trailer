import json, os, shutil, zipfile
R = "C:/Users/Iqbal/Documents/kic2026-trailer/"
S = R + "v5/scripts/v5l/"
t = open(S + "kic_kolosal.py", encoding="utf8").read()
if "F[0] + .87 * n" in t:
    open(S + "kic_kolosal.py", "w", encoding="utf8").write(t.replace("F[0] + .87 * n", "F[0] + .84 * n"))
with zipfile.ZipFile(R + "v5/hasil/v5l/skrip.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in ("kic_blok.py", "kic_scbd.py", "kic_landmark.py", "kic_lookdev.py", "kic_kolosal.py", "kic_gbk.py", "rakit.py", "lukis.py", "lukis_blok.py", "aset_mesin.py", "menara_scbd.json"):
        z.write(S + f, f)
p = R + "v5/uji/tugas/uji1.json"
T = json.load(open(p, encoding="utf8"))
T["perintah"] = T["perintah"].replace("48 100 10,78,157,201,220,240", "48 100 14,46,110,230,300,335,385,416,432,500")
assert "14,46,110" in T["perintah"]
T["batas"] = 6000
json.dump(T, open(p, "w", encoding="utf8"), indent=1)
K = R + "out/Garuda-Kolosal-GBK/"
os.makedirs(K, exist_ok=True)
for f in ("kic_kolosal.py", "kic_gbk.py"):
    shutil.copy(S + f, K)
open(K + "BACA-DULU.txt", "w", encoding="utf8").write("""GARUDA KOLOSAL DAN SUASANA GBK (Blender 4.2 ke atas, Cycles)

SIMPAN SALINAN SCENE DULU. Skrip mengubah skala dan waktu animasi, mengganti kamera, bahan awan, dan compositor.

1. Buka scene yang berisi "Hero_Garuda" (dengan Follow Path) dan "Tennis_Indoor_Senayan".
2. Scripting > Open > kic_kolosal.py > Run Script. Tunggu sampai muncul "GARUDA KOLOSAL selesai" di konsol.
3. Buka dan jalankan kic_gbk.py.
Keduanya boleh dijalankan ulang dan tidak memulai render. Nama objek lain bisa ditambahkan di daftar BURUNG dan STADION.

kic_kolosal.py
RASIO     bentang sayap dibanding lebar atap (1.2)
LAMBAT    pengali durasi gerak; 2 = dua kali lebih lambat
LENSA     lensa shot awan, kota, stadion (26, 24, 28 mm)
GETAR     kuat guncangan kamera
POTONG    frame pergantian shot; None = otomatis
HINDARI   nama tugu yang harus dilewati di atasnya

kic_gbk.py
WATT_PILAR, WATT_LANGIT   daya lampu
SUHU      warna lampu pilar (3200 Kelvin)
BASAH     luas genangan plaza
KABUT     tebal udara di sekitar stadion
MATAHARI  contoh (5.0, -1.5): matahari terbenam selama shot stadion; None = langit tidak diubah
""")
with zipfile.ZipFile(R + "out/Garuda-Kolosal-GBK.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(K)):
        z.write(K + f, "Garuda-Kolosal-GBK/" + f)
print(sorted(os.listdir(K)))
