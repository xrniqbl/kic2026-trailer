# Garuda KIC 2026 • Revisi visual

Buka dengan Blender 5.3.0. Kedua berkas merupakan salinan mandiri dari 01_Blender_Scene. Berkas asli dan ekspor FBX terdahulu tidak berubah.

## Pilihan adegan

- Garuda-Jakarta-Film.blend memuat keenam scene senja. Gunakan 01 | Terbang untuk gambar lebar, 03 | Dekat untuk wajah dan 05 | Gerak untuk 324 frame pada 24 fps.
- Garuda-Senayan-Film.blend memuat perjalanan 503 frame pada 24 fps. Kamera aktif berpindah dari Shot Awan ke Shot Kota pada frame 83 dan ke Shot Stadion pada frame 347. Tekan Numpad 0 untuk tampilan kamera dan F12 untuk render satu frame.
- Perbandingan.jpg memuat empat pasangan. Gunakan Banding-*.png untuk melihat tiap pasangan pada ukuran pratinjau aslinya. Gerak.png memperlihatkan delapan momen terpilih.

## Pilihan visual

Garuda tetap bergaya fantasi. Permukaan bulu menggunakan pola batang dan serat untuk mengatur kilau. Adegan senja mendapat tekstur tambahan pada paruh dan kulit. Grading AgX mempertahankan warna hangat pada bulu dan memberi warna lebih dingin pada bayangan. Garuda sedikit naik dan turun mengikuti kepakan. Ujung bulu bergerak dengan jeda singkat. Perubahan ini mempertahankan jalur dasar serta waktu pendaratan.

Di Senayan, kamera memakai orientasi quaternion, jarak fokus mengikuti kepala dan komposisi berubah bertahap untuk memberi ruang bagi ujung sayap. Pita emas lama disembunyikan karena tampak terputus dan menghasilkan peringatan motion blur. Percikan kecil tetap aktif. Batas volume awan memudar ke nol. Detail tambahan pada 170 menara mengikuti kontur atap. Lampu lis baru membingkai stadion. Bentuk kota dan venue tetap berupa interpretasi artistik.

## Cakupan pemeriksaan

Foto dibuat langsung dari Cycles dengan denoise yang sama dalam setiap pasangan. Terbang memakai 1152 × 648 pada 20 sampel, Dekat 960 × 540 pada 16 sampel, sedangkan frame 250 dan 440 memakai 960 × 540 pada 12 sampel. Foto kecil lain di Gerak.png memakai 480 × 270 pada 4 sampel untuk membaca pose. Noise, tepi dan detail halus bisa berbeda pada render akhir.

Berkas Blender disimpan pada 1920 × 1080, PNG 16-bit, dengan batas 128 sampel untuk senja dan 192 untuk Senayan. Render animasi penuh belum dibuat. Periksa kedipan lampu, pantulan, kontak kaki dan konsistensi detail halus saat meninjau animasi penuh sebelum publikasi.

cek.py memproyeksikan semua 261.066 vertex Garuda yang sudah dideformasi ke kamera aktif pada setiap frame bulat. Data tersimpan di work/S.csv dan work/J.csv. Pemeriksaan ini menguji batas bingkai, bukan tabrakan atau oklusi. revisi.py berisi perubahan untuk diterapkan pada berkas asli pada proses Blender terpisah. Menjalankannya ulang akan menimpa salinan revisi. render.py menghasilkan foto uji tanpa menyimpan ulang setelan Blender.


## Hasil pemeriksaan kamera

Pada file asli Senayan, sebagian geometri Garuda keluar dari bingkai di 118 dari 503 frame. Setelah revisi, 0 dari 503 frame Senayan dan 0 dari 324 frame Gerak keluar bingkai. Jarak minimum dari sisi atas bingkai adalah 3,94% tinggi gambar untuk Senayan dan 3,38% untuk Gerak. Data awal Senayan tersedia di work/original-S.csv. Banding-Sayap.png menunjukkan tiga contoh dengan setelan 480 × 270, 4 sampel pada kedua sisi.
