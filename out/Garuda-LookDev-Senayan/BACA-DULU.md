# Garuda di atas Tennis Indoor Senayan

**Untuk langsung melihat susunan scene**, buka `Garuda-Senayan-LookDev.blend` di Blender 4.5 LTS. Berkas berasal dari salinan v5k. Frame 225 menunjukkan sayap setengah terbuka dan frame 240 menunjukkan sayap terlipat. Kamera lama aktif hingga frame 224. Numpad 0 membuka tampilan kamera. Pilih Solid jika hanya ingin memeriksa framing tanpa membebani GPU dengan Cycles. Skrip ada di Text Editor.

**Untuk scene sendiri**, simpan duplikat dengan Save As, pilih frame tempat Garuda sudah bertengger, lalu buka Scripting → Text Editor → Open → `garuda_lookdev.py` → Run Script. Skrip tidak menjalankan render dan tidak menyimpan file secara otomatis. Ia mengganti compositor aktif, world, pengaturan render, kamera aktif, slot material yang dikenali, serta menyembunyikan objek lama yang terdaftar di `REPLACE` dari render. Perubahan cahaya, material dan warna berlaku pada seluruh scene termasuk frame sebelumnya. Animasi rig dan bentuk mesh dipertahankan.

## Penyesuaian utama

- Sesuaikan nama induk di `HERO`, nama atap di `ROOF`, dan bagian terpisah di `PARTS`. Letakkan mesh di bawah Hero_Garuda atau isi nama bagian terpisah. Untuk objek tanpa induk gunakan nama unik agar tidak tertukar dengan arsitektur. Periksa hasil pemetaan pada konsol.
- Untuk mesh gabungan, tentukan indeks di `SLOTS`. Contoh untuk susunan v5k adalah `{"Garuda": {0:"bulu", 2:"tanduk", 3:"mata", 4:"bulu", 5:"emas"}}`. Kulit dan pupil tetap memakai material lama. Skrip tidak bisa memisahkan mata dari bulu jika semua bidang memakai satu slot. Pisahkan dahulu bidang iris dari pupil, paruh serta ornamen di Edit Mode jika perlu.
- Fokus mengikuti vertex di iris terdekat pada mesh dengan topologi tetap. Bila memakai modifier yang mengubah jumlah vertex atau mata tanpa slot iris, parent Empty bernama `Garuda_Focus` pada tulang kepala di posisi mata. Periksa arah kamera dan ubah `FRONT` sesuai arah dada dalam koordinat dunia. Z harus mengarah ke atas.
- V pada UV bulu harus berjalan dari 0 di pangkal ke 1 di ujung, U melintasi lebarnya. Bila UV memakai atlas, ubah `UV_TIPS = False` untuk memakai variasi spasial. Penempatan warna emas pada ujung yang presisi memerlukan UV bulu tersendiri. Relief mikro memakai shader. Skrip tidak membuat helai baru, mengukir ornamen baru atau merombak anatomi.
- `EXPOSURE` mengatur kecerahan keseluruhan. Tambah 0,3 jika terlalu gelap atau kurangi 0,3 jika sorotan kehilangan detail. `FILL` mengatur wajah dan mahkota. `SUN` mengatur kuat cahaya tepi, `SUN_SIDE` menggeser arahnya, dan `SKY` mengatur cahaya langit. Periksa lampu serta volume dari scene lain agar tidak berlipat. Untuk skala fisik berbeda, sesuaikan jarak AO, bump dan `DENSITY`.
- Bayangan kontak memakai geometri dan ray tracing Cycles. Jika model lain melayang, rapatkan ujung cakar ke permukaan atap pada rig. Skrip tidak memindahkan kaki secara otomatis. Kamera baru memakai 34 mm f/2.8 dan shutter 0,5. Gunakan `DISTANCE` untuk menyisakan ruang lebih banyak bagi sayap.
- Di Blender 4.4–4.5, Fog Glow memakai Strength 0,4 dan Size 129/1920 untuk padanan Mix -0,6 dan Size 7 pada Full HD. Rumus mengikuti [konversi resmi Blender](https://github.com/blender/blender/blob/v4.5.3/source/blender/blenloader/intern/versioning_440.cc#L107-L132).

## Render di Google Colab

Buka [Colab](https://colab.research.google.com/), unggah `Senayan-GPU.ipynb`, pilih runtime GPU yang dihosting Google dan jalankan sel dari atas. Notebook berisi sumber 3D **v5k dan lookdev ini**. Hasil perubahan manual pada berkas lokal tidak masuk secara otomatis. Pilih frame 225–240 dan 16 sampel untuk uji awal atau 48 untuk hasil lebih bersih. Unduh PNG 16-bit sebelum sesi dihentikan. Notebook berhenti bila GPU Cycles tidak tersedia. Sesi memakai kuota GPU akun Colab.

## Pemeriksaan

Skrip telah dijalankan dua kali pada v5k dan scene uji dengan mesh terpisah memakai bpy 4.5.4. Pemeriksaan mencakup bahan, input node, gerak 145 instans bara, letak mata, pergantian kamera, jalur cahaya serta proyeksi mesh pada frame 225–240. Salinan .blend telah dibuka ulang. Belum ada render warna untuk revisi ini. Blender 4.0–4.4 belum diuji langsung.
