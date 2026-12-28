# Garuda • Jakarta • Blender 4.5

Gunakan [notebook](https://colab.research.google.com/drive/1vlFcA-fAx6AfkZko_zEqemSDGs-Q2B34) dengan GPU yang dihosting Colab. Notebook membawa semua modul pembentuk scene. Keluaran disimpan di /content/kic-output selama runtime hidup. Notebook disimpan di Drive oleh Colab. Tidak ada perintah mount Drive atau akses folder pribadi.

## Berkas

- Garuda-Cycles-v5g.py merupakan satu skrip mandiri. Jalankan lewat Scripting > Text Editor > Open > Run Script di Blender 4.5 pada mesin render. Skrip membuat scene tanpa memulai render.
- Garuda-Cycles-v5g.zip berisi modul terpisah. scene.py membangun scene, flight.py mengatur lintasan dan kamera, hero.py mengatur deformasi serta lipatan sayap, garuda.py dan anatomi.py membentuk rig dan bulu. gpu.py khusus untuk GPU Colab.
- Garuda-Cycles-v5g.ipynb berisi paket yang sama. Mode uji memeriksa 6 frame. Mode gerak membuat video 960 × 540 untuk evaluasi waktu. Mode hd dan master menghasilkan 1920 × 1080 dengan 12 dan 32 sampel sebelum denoising.

## Penanda animasi

| Frame | Gerak |
|---|---|
| 1–48 | Menukik hingga masuk dan keluar lapisan awan |
| 49–118 | Orbit menuju putaran penuh, pita Geometry Nodes di sekitar nyala Monas |
| 119–181 | Keluar dari orbit dan melintas di antara menara |
| 182–206 | Mengurangi kecepatan dan membuka cakar |
| 207–240 | Mendarat, menutup sayap lalu bertengger |

Untuk mengganti model, aktifkan KIC_PLACEHOLDER = 1 dalam skrip mandiri. Ganti tiga mesh proxy dengan aset sendiri di bawah Hero_Bird. Gunakan sumbu +Y untuk arah kepala dan +Z untuk atas. Titik terendah cakar harus berada 1,98 unit di bawah origin saat bertengger. Kamera tetap mengikuti Hero_Bird. Ganti model di bawah LOC_Monas, LOC_SCBD dan LOC_TennisIndoor untuk memperoleh bentuk arsitektur yang lebih presisi. Posisi lokasi dan skala pada scene ini mengikuti tata letak sinematik 10 detik.

## Finishing

Gunakan AgX dengan kontras menengah tinggi. Lihat detail pada kepala dan sayap sebelum mengubah Exposure. Jika cahaya pita mendominasi, kurangi Emission Strength pada material Pita | inti pijar. Ketebalan ditentukan oleh Radius pada Curve Circle di grup Garuda | Pita surya. Atur sebaran cahaya melalui Glare sebelum menaikkan intensitas lampu. Untuk meringankan pratinjau, turunkan jumlah sampel lebih dahulu agar gerak tetap 24 fps.
