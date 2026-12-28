# Garuda Surya • Potret Senayan

Buka **Garuda-Surya.blend** di Blender 4.5 LTS. File disimpan pada frame 229, dengan kamera potret mengarah ke Garuda di atas atap. Untuk meninjau bentuk tanpa merender, gunakan Solid dan Numpad 0. Tampilan warna Solid hanya mewakili warna dasar material.

## Isi scene

- Frame 1–224 memakai model terbang v5k dan jalur kamera sebelumnya. Saat kamera berganti pada frame 225, koleksi **Surya · Potret** mengambil alih. Model terbang tetap ada dan disembunyikan sepanjang potret.
- Frame 225–240 memakai model khusus bertengger dengan animasi bahu, bulu primer, pernapasan dada, tatapan kepala dan kamera. Kaki tidak ikut bergeser. Tidak ada gambar latar atau foto yang dipasang pada bidang 3D.
- Frame 229 adalah pose utama. Pilih objek **Surya · Kepala**, **Surya · Bahu kiri/kanan**, **Surya · Remiges kiri/kanan**, **Surya · Mantel dada** dan **Surya · Tarsus dan kuku** untuk menyunting bagian-bagian tersebut. Masing-masing bulu merupakan bagian mesh yang terpisah di dalam objek. Di Edit Mode arahkan penunjuk ke satu helai lalu tekan L untuk memilih bidang yang tersambung.
- Ukiran timbul dan patina memakai dua material. Mata terdiri dari kelopak, cincin, iris, pupil dan titik pantul. UV tiap bulu bergerak sepanjang batang dan melintasi helaian. Atribut variasi memberi perbedaan warna yang tetap saat kamera berpindah.
- Untuk mengubah bentuk dengan Python, jalankan **surya.py** pada salinan awal **Garuda-Senayan-LookDev.blend**. Berkas akhir sudah memuat model dan tidak perlu menjalankan skrip lagi. Skrip khusus untuk susunan objek proyek Senayan, tanpa perintah render.

## Detail potret

Koleksi potret memuat 2.015 bulu dan total 221.068 bidang poligon. Kontur dada, alis, sayap dan jambul memakai helaian bertumpuk. Detail halus di permukaan memakai pola serat dari koordinat UV, variasi per helai serta bump. Untuk cetak atau close-up, naikkan jumlah sampel karena denoising pada sampel rendah bisa menghaluskan tekstur.

Kamera **Senayan LD | Potret** memakai lensa 34 mm, f/2.8, dan fokus yang mengikuti mata. Untuk mencerahkan wajah saja, naikkan Power pada **Senayan LD | Fill** dari 535 W secara bertahap. Untuk mengurangi kilau di belakang jambul, turunkan **Surya · Semburat senja** dari 1960 W. Exposure di Color Management, Nishita dan sumber cahaya matahari memengaruhi seluruh timeline. Kota 3D dan posisi Monas ditata untuk komposisi gambar. Jarak antargedung tidak mewakili skala geografis Jakarta.

## Render cloud

Notebook berisi ketiga tahap pembentukan model dan kota sehingga tidak perlu mengunggah berkas .blend. Buka notebook di Google Colab dan gunakan runtime yang dihosting Google. Pilih satu file sesuai perangkat yang tersedia. Notebook tidak memuat perubahan manual yang dibuat setelah berkas .blend disimpan.

- **Surya-GPU.ipynb** menghasilkan PNG 16-bit 1920 × 1080. Nilai 16 sampel untuk tes. Pilih 48 sampel untuk meninjau tekstur halus.
- **Surya-Uji.ipynb** menghasilkan PNG 16-bit 1920 × 1080 dengan CPU Colab. Gambar yang disertakan menggunakan 12 sampel dan batas pantulan lebih rendah untuk menghemat waktu.
- Pilih frame 225 sampai 240. Jalankan semua sel untuk satu gambar. Render ditulis ke folder sementara di Colab dan sel terakhir mengunduhnya. Notebook tidak memasang Drive atau mengirim berkas ke orang lain.
