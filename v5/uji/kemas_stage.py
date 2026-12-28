"""Kemas kic_stage + kic_grading untuk pengguna, perbarui LookDev yang sudah diserahkan, dan buat paket Colab."""
import glob
import json
import os
import shutil
import zipfile

R = "C:/Users/Iqbal/Documents/kic2026-trailer/"
S = R + "v5/scripts/v5l/"


def zipkan(folder, nama):
    with zipfile.ZipFile(R + "out/" + nama + ".zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(folder)):
            if os.path.isfile(folder + f):
                z.write(folder + f, nama + "/" + f)


K = R + "out/Garuda-Stage-Grading/"
os.makedirs(K, exist_ok=True)
for f in ("kic_stage.py", "kic_grading.py", "kic_kolosal.py"):
    shutil.copy(S + f, K)
open(K + "BACA-DULU.txt", "w", encoding="utf8").write("""GARUDA DI STAGE KIC DAN COLOR GRADING (Blender 4.2 ke atas)

SIMPAN SALINAN SCENE DULU. Kedua skrip tidak memulai render dan boleh dijalankan ulang.

A. kic_stage.py - terbang, kamera, lampu (240 frame, 24 fps)
1. Simpan ketiga berkas .py di folder yang sama.
2. Buka scene stage yang berisi "Hero_Garuda" dan "Piala_KIC".
3. Scripting > Open > kic_stage.py > Run Script.
Kepakan sayap datang dari animasi rangka model Anda; skrip ini hanya menggerakkan badannya.
kic_kolosal.py jangan dijalankan di scene stage. Berkas itu hanya dipakai untuk membuat pita emas dan bara.

Yang bisa digeser, ada di atas skrip:
RADIUS, GESER, PUTARAN   lebar, pusat, dan jumlah putaran terbang
TINGGI                   tinggi awal dan tinggi saat memutar
MELAYANG                 jarak burung dari puncak piala (4 meter)
MODEL_MENGHADAP          ganti bila burung terbang mundur atau menyamping
PENONTON                 arah penonton dari piala
LENSA, ORBIT, MIRING     lensa, putaran akhir, kemiringan kamera
GETAR                    kuat guncangan; 0 = tanpa guncangan

B. kic_grading.py - warna Teal & Golden Hour
Jalankan paling akhir di setiap scene, supaya semua adegan memakai warna yang sama. Compositor lama diganti.
Buka tab Compositing, lalu render satu gambar untuk melihat hasilnya di Backdrop.
Lebih gelap atau terang: ubah EKSPOSUR. Petunjuk lain ada di baris paling atas skrip.
""")
zipkan(K, "Garuda-Stage-Grading")
for folder, L in (("Jakarta-CGI-v5l", ("kic_lookdev.py", "kic_scbd.py", "kic_landmark.py")), ("Garuda-Kolosal-GBK", ("kic_kolosal.py", "kic_gbk.py"))):
    for f in L:
        shutil.copy(S + f, R + "out/" + folder + "/")
    zipkan(R + "out/" + folder + "/", folder)

SKRIP = ("kic_blok.py", "kic_scbd.py", "kic_landmark.py", "kic_lookdev.py", "kic_kolosal.py", "kic_gbk.py", "kic_grading.py", "kic_stage.py", "kic_look_garuda.py", "lukis_look.py", "rakit.py", "lukis.py", "lukis_blok.py", "lukis_stage.py", "aset_mesin.py", "menara_scbd.json")
with zipfile.ZipFile(R + "v5/hasil/v5l/skrip.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in SKRIP:
        z.write(S + f, f)
L = [p for g in ("v5/scripts/*.py", "v3/scripts/*.py", "blender/*.py", "assets/stage/*", "assets/fonts/*", "assets/logo/*", "v5/aset/baju/*", "v5/orang.blend") for p in glob.glob(R + g) if os.path.isfile(p)]
with zipfile.ZipFile(R + "v5/hasil/v5l/stage.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for p in L:
        z.write(p, os.path.relpath(p, R).replace("\\", "/"))
    for f in SKRIP:
        z.write(S + f, "v5/scripts/v5l/" + f)
json.dump({
    "nama": "uji2",
    "kirim": {"v5/hasil/v5l/stage.zip": "/content/stage.zip"},
    "perintah": "set -e\nmkdir -p /content/stage /content/uji2 /content/b53\ncd /content/stage\npython3 -c \"import zipfile; zipfile.ZipFile('/content/stage.zip').extractall('.')\"\n"
                "[ -x /content/b53/blender ] || (curl -sSL -o /content/b53.tar.xz https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz && tar -xf /content/b53.tar.xz -C /content/b53 --strip-components=1)\n"
                "/content/b53/blender -b --factory-startup --python-exit-code 1 --python v5/scripts/v5l/lukis_stage.py -- /content/stage /content/uji2 64 14,60,100,124,146,172,205,238",
    "ambil": ["/content/uji2/*.png"], "batas": 3600}, open(R + "v5/uji/tugas/uji2.json", "w", encoding="utf8"), indent=1)
open(R + "v5/colab/v5l_rantai2.sh", "w", encoding="utf8", newline="\n").write("""# Git Bash: sesudah uji1 berakhir di mesin yang sama, jalankan uji2 (stage).
L=/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l.log
until grep -qE "kicfin (HASIL|TIDAK DAPAT)" $L; do sleep 5; done
bash /c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l_rantai.sh uji2
""")
print("STAGE.ZIP", round(os.path.getsize(R + "v5/hasil/v5l/stage.zip") / 1e6, 1), "MB", len(L), "berkas |", sorted(os.listdir(K)))
