import json, os, shutil, zipfile
R = "C:/Users/Iqbal/Documents/kic2026-trailer/"
S = R + "v5/scripts/v5l/"
with zipfile.ZipFile(R + "v5/hasil/v5l/skrip.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in ("kic_blok.py", "kic_scbd.py", "kic_landmark.py", "kic_lookdev.py", "rakit.py", "lukis.py", "lukis_blok.py", "aset_mesin.py", "menara_scbd.json"):
        z.write(S + f, f)
p = R + "v5/uji/tugas/uji1.json"
T = json.load(open(p, encoding="utf8"))
if "lukis_blok" not in T["perintah"]:
    a = "python3 aset_mesin.py"
    assert T["perintah"].count(a) == 1
    T["perintah"] = T["perintah"].replace(a, "/content/blender45/blender -b --python-exit-code 1 --python lukis_blok.py -- /content/uji1 64 || echo BLOK GAGAL\n" + a)
    T["batas"] = 4200
    json.dump(T, open(p, "w", encoding="utf8"), indent=1)
print(T["perintah"])
K = R + "out/Jakarta-Blok-SCBD/"
os.makedirs(K, exist_ok=True)
shutil.copy(S + "kic_blok.py", K)
open(K + "BACA-DULU.txt", "w", encoding="utf8").write("""BLOK KOTA JAKARTA (gaya SCBD - Sudirman), Blender 4.2 - 4.5, Cycles

1. Buka Blender, tab Scripting > Open > kic_blok.py > Run Script (Alt+P).
2. Kota muncul di koleksi "KIC | Blok Jakarta", skala meter. Skrip tidak memulai render.
3. Boleh dijalankan ulang: isi koleksi lama diganti, objek lain tidak disentuh.
   Kamera aktif, langit, dan pengaturan render scene ikut diganti. Pakai berkas baru bila scene Anda sudah berisi.

PENGATURAN DI ATAS SKRIP
BENIH    susunan kota; ganti angkanya untuk kota yang lain
BLOK     jumlah blok sepanjang jalan
BARIS    deret blok di tiap sisi jalan
LANTAI   lantai terendah dan tertinggi (15, 50)
NYALA    bagian ruangan yang lampunya menyala
KABUT    kerapatan kabut
ELEVASI, ARAH    posisi matahari

SATU GEDUNG SAJA (dari skrip lain di folder yang sama)
import random, kic_blok
kic_blok.gedung("podium", random.Random(5), lantai=40)
Pilihan: bertingkat, lengkung, kembar, podium
""")
with zipfile.ZipFile(R + "out/Jakarta-Blok-SCBD.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in os.listdir(K):
        z.write(K + f, "Jakarta-Blok-SCBD/" + f)
print(os.listdir(K))
