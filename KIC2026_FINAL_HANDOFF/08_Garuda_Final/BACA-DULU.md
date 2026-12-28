# KIC 2026 • Garuda dan Senayan

**Buka Garuda-KIC-Final.blend dengan Blender 5.3**. File dibuka pada frame 32. Gunakan Numpad 0 untuk tampilan kamera. Gunakan F12 pada satu frame untuk melihat hasil Cycles. Warna langit, logo, lapisan awan, kabut dan efek kompositor terlihat saat dirender. Tampilan Solid hanya memperlihatkan geometri dan kotak pembatas volume.

## Urutan gambar

| Frame | Kamera dan perubahan |
| --- | --- |
| 1–82 | Shot Awan. Garuda menukik melewati tiga lapisan awan volumetrik. Siluet dari logohokapi.png muncul perlahan, paling jelas sekitar frame 18–37 dan memudar hingga frame 64. |
| 83–346 | Shot Kota. Orbit Monas dan penerbangan di depan SCBD dengan perspektif atmosfer dan cahaya senja. |
| 347–503 | Shot Stadion. Garuda mendekati Tennis Indoor Senayan. Lihat frame 407, 440 dan 490 untuk gerakan mengerem, bertumpu dan melipat sayap. |

Kamera tambahan Potret Garuda | 440 dibuat untuk foto jarak dekat. Kamera ini tidak memotong urutan utama.

## Gerak awan

Posisi tubuh dan kedua ujung sayap diambil dari rig serta geometri bulu yang sudah terdeformasi. Shader Cumulus | Arus sayap mengurangi kerapatan awan di sepanjang bentang sayap dan menebalkan tepinya. Pasangan pusaran terpisah muncul setiap tiga frame, bergerak searah kecepatan ujung bulu dan melebar lalu menghilang. Ini efek volumetrik prosedural dengan keyframe, bukan simulasi fluida. Jika lintasan atau animasi rig diganti, data gerak awan perlu dihitung ulang. Posisi hasil pengukuran ada di work/Sayap.csv.

Logo dari pengguna dikemas di dalam .blend dan disalin tanpa modifikasi ke folder ini. Shader World memakai alfa logo sebagai siluet tembaga yang dipengaruhi tekstur awan. Nilai HOK | Kemunculan mengatur waktu dan kekuatannya. File tidak memerlukan gambar dari folder Downloads.

## Taman, stadion dan warna

Daun majemuk, anak daun palem dan tangkai baru mengikuti bentuk pohon plaza. Sejumlah pohon lain mengisi tepi taman. Detail dekat meliputi tanaman di bak beton, bangku kayu, lampu pejalan kaki, nat lantai, kaca lobi dan lis stadion. Siluet menara dan tata kota merupakan interpretasi artistik. Warna memakai AgX, bayangan sejuk, cahaya matahari keemasan dan kabut berlapis.

## Lingkup hasil

Proyek menyimpan pengaturan Full HD 1920 × 1080, 24 fps dan batas 192 sampel. Foto uji memakai resolusi dan jumlah sampel lebih rendah. Belum ada render video penuh. Pemutaran akhir tetap diperlukan untuk memeriksa konsistensi awan, ketajaman selama gerak dan kedipan detail kecil.

File efek.py menyusun versi ini dari 07_Senayan_Golden/Garuda-Senayan-Golden.blend dan dependensi lokal di 02_Scripts. Jika dijalankan ulang, file tersebut menimpa salinan Garuda-KIC-Final.blend di folder ini. File cek.py memeriksa kamera, posisi Garuda, batas proyeksi logo serta kontrol awan saat dibuka dari Blender. render.py dipakai untuk foto uji.


## Pemeriksaan versi ini

Berkas dibuka ulang di Blender 5.3.0. Kamera aktif dan batas model diperiksa pada 503 frame. Semua vertex Garuda berada di dalam bingkai pada setiap frame bulat. Posisi pengendali awan pada frame 1–82 sesuai dengan pengukuran tubuh dan kedua ujung sayap. Proyeksi dasar logo tetap berada dalam batas kamera pada frame 1–64. Pemeriksaan ini tidak mengukur oklusi atau stabilitas temporal render.

Dua pasang foto Perbandingan.png berasal dari frame 32 (704 × 396, 6 sampel per sisi) dan 440 (960 × 540, 12 sampel per sisi). Foto Senayan-FullHD.png memakai 1920 × 1080 pada 16 sampel dengan denoise. Lembar Perjalanan.png berisi delapan foto dari render terpilih. Adegan langit lebih berat untuk dirender karena ada beberapa volume yang saling bertumpuk.

Proyek ini khusus rangkaian Garuda, tanpa audio. File FBX dalam folder 03 tidak berisi revisi ini.
