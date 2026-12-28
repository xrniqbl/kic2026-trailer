"""Paket pengguna untuk tiga skrip baru."""
import os
import shutil
import zipfile

R = "C:/Users/Iqbal/Documents/kic2026-trailer/"
S = R + "v5/scripts/v5l/"
K = R + "out/Tennis-Terbang-Malam/"
os.makedirs(K, exist_ok=True)
for f in ("kic_tennis_indoor.py", "kic_terbang_garuda.py", "kic_malam_scbd.py"):
    shutil.copy(S + f, K)
open(K + "BACA-DULU.txt", "w", encoding="utf8").write("""TIGA SKRIP BLENDER 4.2 KE ATAS (Cycles)

Cara menjalankan: Scripting > Open > pilih skrip > Run Script. Tidak ada yang memulai render, dan semuanya boleh dijalankan ulang.
SIMPAN SALINAN SCENE DULU.

1. kic_tennis_indoor.py
   Jalankan di berkas Blender baru. Membuat stadion, plaza, jalan, pepohonan, cahaya senja, dan color grading.
   Hanya butuh gedungnya? Isi LINGKUNGAN = False dan PENCAHAYAAN = False.
   Lantai dasar (kaca, kolom, tangga, kanopi) adalah perkiraan.

2. kic_terbang_garuda.py
   Jalankan di scene berisi rig "Garuda_Rig". Cocokkan nama tulang di daftar TULANG di atas skrip.
   Tulang harus bertingkat (parent-child) dan sayap terbentang pada pose istirahat.
   Bila rig sudah punya jalur terbang, skrip hanya mengisi gerak tubuhnya. Isi JALUR = "BUAT" supaya skrip membuat jalurnya.
   Aksi lama tetap tersimpan di Action Editor.

3. kic_malam_scbd.py
   Jalankan di scene malam Anda. Nama koleksi gedung, stadion, dan burung ada di atas skrip.
   Baca konsol: jumlah gedung, lampu, dan lantai yang dikenali dicetak di sana.
   Gedung digeser 60 meter menjauh dari stadion. Isi MUNDUR = 0 bila tidak ingin digeser.
""")
with zipfile.ZipFile(R + "out/Tennis-Terbang-Malam.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(K)):
        z.write(K + f, "Tennis-Terbang-Malam/" + f)
print(sorted(os.listdir(K)), round(os.path.getsize(R + "out/Tennis-Terbang-Malam.zip") / 1e3), "KB")
