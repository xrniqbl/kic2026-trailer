"""Tambahkan skrip look ke paket Colab dan ke uji1, lalu buat paket untuk pengguna."""
import json
import os
import shutil
import zipfile

R = "C:/Users/Iqbal/Documents/kic2026-trailer/"
f = R + "v5/uji/kemas_stage.py"
t = open(f, encoding="utf8").read()
if "kic_look_garuda.py" not in t:
    a = '"kic_stage.py", "rakit.py"'
    assert t.count(a) == 1
    open(f, "w", encoding="utf8").write(t.replace(a, '"kic_stage.py", "kic_look_garuda.py", "lukis_look.py", "rakit.py"'))
S = R + "v5/scripts/v5l/"
Z = R + "v5/hasil/v5l/skrip.zip"
with zipfile.ZipFile(Z) as z:
    isi = z.namelist()
with zipfile.ZipFile(Z + ".baru", "w", zipfile.ZIP_DEFLATED) as z:
    for n in sorted({*isi, "kic_look_garuda.py", "lukis_look.py"}):
        z.write(S + n, n)
os.replace(Z + ".baru", Z)
p = R + "v5/uji/tugas/uji1.json"
T = json.load(open(p, encoding="utf8"))
if "lukis_look" not in T["perintah"]:
    T["perintah"] = T["perintah"].replace("\n$B -b Garuda-v5l.blend --python-exit-code 1 --python lukis.py", "\n$B -b Garuda-v5l.blend --python-exit-code 1 --python lukis_look.py -- /content/uji1 96 436,444,503 || echo LOOK GAGAL\n$B -b Garuda-v5l.blend --python-exit-code 1 --python lukis.py")
    assert "lukis_look" in T["perintah"]
    json.dump(T, open(p, "w", encoding="utf8"), indent=1)
K = R + "out/Garuda-Look/"
os.makedirs(K, exist_ok=True)
shutil.copy(S + "kic_look_garuda.py", K)
open(K + "BACA-DULU.txt", "w", encoding="utf8").write("""LOOK SINEMATIK GARUDA (Blender 4.2 ke atas, Cycles)

SIMPAN SALINAN SCENE DULU. Bahan burung, langit, kamera aktif, pengaturan render, dan compositor diganti. Kabut lama disembunyikan.

1. Buka scene berisi "Hero_Garuda" dan "Tennis_Indoor_Senayan".
2. Pindah ke frame saat burung sudah bertengger.
3. Scripting > Open > kic_look_garuda.py > Run Script. Skrip tidak memulai render dan boleh dijalankan ulang.
4. Baca baris "BAHAN" di konsol. Bila mata atau paruh tidak dikenali, tambahkan namanya di daftar BAGIAN.

Cara mengganti nama objek dan mengatur terang-gelap tertulis di baris paling atas skrip.

Skrip mengubah tampilan, bukan bentuk. Ukiran mahkota, jumlah bulu, dan pose tetap mengikuti model Anda.
""")
with zipfile.ZipFile(R + "out/Garuda-Look.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for n in sorted(os.listdir(K)):
        z.write(K + n, "Garuda-Look/" + n)
print("SIAP", len(isi), "->", len(zipfile.ZipFile(Z).namelist()), T["perintah"].count("lukis_look"))
