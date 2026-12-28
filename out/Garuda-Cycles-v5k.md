# Garuda • Jakarta • Blender 4.5

Gunakan Garuda-Cycles-v5k.ipynb dengan GPU yang dihosting Colab. Notebook membawa semua modul pembentuk scene. Keluaran disimpan di /content/kic-v5k selama runtime hidup. Unduh arsip berisi Garuda.blend dan PNG sebelum runtime berakhir. Jalankan sel Animasi hanya saat siap merender 240 frame. Tidak ada perintah mount Drive atau akses folder pribadi.

## Berkas

- Garuda-Cycles-v5k.py merupakan satu skrip mandiri. Jalankan lewat Scripting > Text Editor > Open > Run Script di Blender 4.5 pada mesin render. Skrip membuat scene tanpa memulai render.
- Garuda-Cycles-v5k.zip berisi modul terpisah. scene.py membangun scene, flight.py mengatur lintasan dan kamera, hero.py mengatur deformasi serta lipatan sayap, garuda.py dan anatomi.py membentuk rig dan bulu. gpu.py khusus untuk GPU Colab.
- Garuda-Cycles-v5k.ipynb berisi paket yang sama. Mode uji menghasilkan enam PNG 1920 × 1080 pada frame 10, 78, 157, 201, 220, dan 240 dengan 10 sampel. Mode gerak membuat video 960 × 540 untuk evaluasi waktu. Mode hd dan master menghasilkan 1920 × 1080 dengan 12 dan 32 sampel sebelum denoising.

## Meninjau scene

Buka Garuda.blend di Blender 4.5 LTS. Untuk melihat gerak tanpa menjalankan Cycles, pilih Solid dan masuk ke tampilan kamera dengan Numpad 0. Dalam berkas ini, arah kamera dan jarak fokus mengikuti Hero_Bird. Kamera memakai lensa 35 mm, f/3.8 yang terbuka hingga f/1.15 untuk potret akhir, shutter 0,31 frame dan sembilan bilah diafragma. Kabut global berada di Atmosfer dan tiga volume Cumulus mengatur kabut lokal. Ubah Density di material Kabut Jakarta untuk memisahkan lapisan kota. Nilai awal adalah 0,00165.

Untuk render di Colab, unggah notebook mandiri ke colab.research.google.com lalu pilih GPU di Runtime. Jalankan sel persiapan, sel uji, dan sel unduh ZIP secara berurutan. Jika perlu video, pilih mode di sel Animasi dan jalankan sel itu lalu sel Unduh hasil. Mode hd memakai 12 sampel. Mode master menyimpan PNG 16-bit dengan 32 sampel, sedangkan MP4 untuk peninjauan memakai H.264 8-bit. Keluaran sementara hilang saat runtime dihapus. Notebook memisahkan keluaran berdasarkan isi paket sumber. Jika Anda menyunting file di runtime setelah mengekstrak paket, gunakan folder baru agar PNG lama tidak tercampur.

## Penanda animasi

| Frame | Gerak |
|---|---|
| 1–48 | Menukik hingga masuk dan keluar lapisan awan |
| 49–118 | Orbit menuju putaran penuh, pita Geometry Nodes di sekitar nyala Monas |
| 119–181 | Keluar dari orbit dan melintas di antara menara |
| 182–206 | Mengurangi kecepatan dan membuka cakar |
| 207–240 | Mendarat, menutup sayap lalu bertengger. Kamera mendekat mulai frame 218 |

Untuk mengganti model, aktifkan KIC_PLACEHOLDER = 1 dalam skrip mandiri. Ganti tiga mesh proxy dengan aset sendiri di bawah Hero_Bird. Gunakan sumbu +Y untuk arah kepala dan +Z untuk atas. Titik terendah cakar harus berada 1,98 unit di bawah origin saat bertengger. Kamera tetap mengikuti Hero_Bird. Ganti model di bawah LOC_Monas, LOC_SCBD dan LOC_TennisIndoor untuk memperoleh bentuk arsitektur yang lebih presisi. Posisi lokasi dan skala pada scene ini mengikuti tata letak sinematik 10 detik.

## Finishing

Gunakan AgX dengan kontras menengah tinggi. Lihat detail pada kepala dan sayap sebelum mengubah Exposure. Jika cahaya pita mendominasi, kurangi Emission Strength pada material Pita | inti pijar. Ketebalan ditentukan oleh Radius pada Curve Circle di grup Garuda | Pita surya. Atur sebaran cahaya melalui Glare sebelum menaikkan intensitas lampu. Untuk meringankan pratinjau, turunkan jumlah sampel lebih dahulu agar gerak tetap 24 fps.


## Batas penggunaan dan waktu

Versi ini khusus perjalanan luar ruang. Seluruh lingkungan dibentuk di Blender tanpa foto latar. Posisi landmark mengikuti koordinat untuk animasi 10 detik. Rumah, menara, jalan, taman dan arena adalah interpretasi prosedural. Bentuk ini tidak memodelkan peta Jakarta secara presisi. Untuk produksi, ganti menara yang paling dekat dengan kamera dan bentuk arena memakai model yang dimensi serta denahnya sudah diverifikasi.

Dalam uji versi sebelumnya dengan geometri kota yang sama pada Full HD dengan 10 sampel di Tesla T4, frame 10 dan 78 perlu 55,3 dan 51,8 detik. Jika semua frame berkecepatan sama, durasi render 240 frame kira-kira 3 jam 34 menit. Waktu sesungguhnya bergantung pada kepadatan volume, jumlah sampel, pilihan GPU, dan ketersediaan runtime. Periksa kuota sebelum render panjang. Mode gerak dipakai untuk meninjau kepakan, perubahan arah, dan kontak cakar tanpa menghabiskan banyak waktu untuk detail setiap frame. Pertahankan frame rate saat meninjau kecepatan. Untuk warna akhir, gunakan urutan PNG 16-bit dari mode master agar tidak menambah artefak kompresi saat grading ulang.
