# Planning trailer KIC 2026 versi 5: Kongming di reruntuhan malam

Versi 4 tidak diubah. Semua pekerjaan baru ada di folder `v5`, render di `renders/v5`, hasil di `out/trailer-kic2026-v5.mp4`.

## 1. Sasaran

1. Hero memakai model Kongming buatan MeshTintArt, sama persis: rambut biru pendek, mantel putih-biru, permata di dada, sarung tangan putih, bot biru.
2. Tanpa jubah. Belahan mantel putih yang menjuntai sampai betis tetap ada karena bagian dari baju aslinya.
3. Gerakannya mulus seperti manusia.
4. Gambarnya seperti film "520" Honor of Kings karya UoU Studio: lembut seperti ilustrasi, tidak terasa seperti 3D polos.

## 2. Hasil pengecekan referensi

### Kongming (DeviantArt)

- Yang bisa diunduh di halaman itu hanya **gambar PNG**, bukan file 3D.
- Senimannya menulis "Feel free to hit me up if you're interested in a discussion". Harga dan lisensi tidak dicantumkan.
- Salah satu gambarnya memperlihatkan model di Blender lengkap dengan tulang badan, jari, wajah, rambut, dan belahan mantel. Jadi file aslinya kemungkinan besar siap digerakkan.
- Nama file gambarnya "王者荣耀世界——诸葛亮" (Honor of Kings: World, Zhuge Liang). Desain tokohnya milik pihak Honor of Kings, jadi izin dari seniman saja belum tentu cukup.
- Pencarian di Sketchfab tidak menemukan model Kongming Honor of Kings yang bisa diunduh.

### Gaya gambar (Behance, UoU Studio, dibuat dengan Blender dan After Effects)

| Ciri | Cara menirunya |
|---|---|
| Latar berlapis dari dekat ke jauh | Gapura, balai, puing, lalu empat lapis gunung yang makin pudar |
| Tokoh berupa siluet di depan cahaya terang | Bulan besar di belakang tokoh sebagai cahaya utama |
| Bayangan biru-ungu, cahaya kuning-oranye, hampir tidak ada hitam | Palet warna dikunci per adegan |
| Latar kabur, tokoh tajam | Kedalaman fokus dangkal, seperti memotret miniatur |
| Benda kecil melintas di depan kamera | Kertas foto dan daun merah yang terbawa angin |

Referensinya dipakai untuk gaya, bukan untuk menjiplak adegannya.

### Uji yang sudah dilakukan

Saya mencoba memberi efek lukisan pada frame versi 4 (`v5/ref/uji_gaya.jpg`). **Hasilnya tidak layak:** wajah, teks, dan logo hancur, dan bentuknya tetap terlihat 3D. Kesimpulannya, gaya ini harus dibangun dari bahan, lapisan, dan cahaya di dalam adegan, bukan filter di akhir.

## 3. Yang dibutuhkan: file 3D Kongming

"Sama persis" hanya bisa dicapai dengan file aslinya. Yang perlu diminta ke MeshTintArt:

- File `.blend` atau `.fbx` lengkap dengan tekstur dan tulang.
- Izin tertulis untuk video promosi acara komunitas yang diunggah ke media sosial.
- Harga dan cara mencantumkan kredit.

Pesan siap kirim:

> Hi MeshTintArt, I'm from HOK Bandung, an Honor of Kings community in Indonesia. We're making a short, non-profit trailer inviting members to watch the KIC 2026 Grand Final, and we'd love to use your Kongming 3D model as the main character. Could you share or sell the rigged file (.blend or .fbx with textures), and may we animate it and post the video on our social media with credit to you? Please let us know the price and any conditions. Thank you!
>
> 你好，我们是印尼的王者荣耀社区 HOK Bandung。我们正在制作一支非营利的短片，邀请成员观看 KIC 2026 总决赛，希望使用你的诸葛亮 3D 模型作为主角。请问可以分享或出售带骨骼和贴图的文件（.blend 或 .fbx）吗？我们可以制作动画并在社交媒体发布，同时注明你的名字吗？请告诉我们价格和条件，谢谢！

Setelah dapat, simpan filenya di `v5/model/`.

### Kalau filenya tidak didapat

| Pilihan | Hasil | Catatan |
|---|---|---|
| A. File asli | Sama persis | Pilihan utama |
| B. Saya modelkan ulang dari gambar | Mirip, tidak sama persis | Tidak ada gambar tampak belakang. Wajah dan ornamen paling sulit. Tetap perlu izin |
| C. Kongming sebagai siluet dan sosok kertas | Dikenali dari rambut, mantel, dan kipasnya | Paling cocok dengan gaya referensi, tetapi wajah jarang terlihat |

Mengubah gambarnya menjadi 3D dengan AI tidak direncanakan, karena halaman itu menandai karyanya tidak boleh dipakai untuk AI.

## 4. Konsep, cerita, dan storyboard

**Konsep:** malam di pegunungan, di pelataran bangunan Tiongkok kuno yang sudah runtuh, di bawah bulan besar. Angin membawa kertas-kertas foto milik HOK Bandung. Konsep lentera sudah dibatalkan dan diarsipkan di `v5/arsip_lentera`.

**Hero:** Musashi, dari file yang dikirim pengguna (`v5/model/musashi`). Ia menggantikan Kongming karena file 3D Kongming tidak tersedia. Dua pedang di tangannya dihapus, sarung pedang di pinggang tetap ada. Bagian lain dokumen ini yang masih menyebut Kongming adalah catatan rencana lama.

**Lisensi:** zip Musashi tidak berisi keterangan lisensi. Halaman unduhannya harus dicek sebelum trailer diunggah.

**Cerita:** Musashi datang ke reruntuhan, membuka kotak di samping piala KIC, dan tersedot ke dalam foto. Ia berjalan melewati foto-foto kenangan, menangkap selembar foto yang jatuh, lalu tersedot lagi menuju Jakarta.

Lagu dan waktunya sama dengan versi 4 (98 detik), supaya potongan gambar tetap jatuh di ketukan.

| # | Waktu | Gambar | Teks | Skrip |
|---|---|---|---|---|
| 1 | 0:00-0:03 | Kamera terbang melewati gunung ke gapura HOK Bandung | - | `intro.py` |
| 2 | 0:03-0:08 | Musashi berjalan ke altar, lalu wajahnya dari dekat | Ada yang belum selesai | `kotak.py` |
| 3 | 0:08-0:15 | Ia membuka kotak di samping piala KIC, kamera tersedot ke foto di dalamnya | - | `kotak.py` |
| 4 | 0:15-0:26 | Berjalan melihat foto KIS4, kamera dari belakang | Kita pernah nonton bareng | `kenangan.py` 0 |
| 5 | 0:26-0:36 | Berjalan melihat foto KCT, kamera dari depan | Kita pernah bertanding bareng | `kenangan.py` 1 |
| 6 | 0:36-0:47 | Berjalan melihat foto BKC 2026, kamera memutar dari samping | Kita pernah merayakan bareng | `kenangan.py` 2 |
| 7 | 0:47-0:53 | Menangkap kertas foto, melihatnya, lalu tersedot | Sekarang, giliran Jakarta | `tangkap.py` |
| 8 | 0:53-0:59 | Arena: pengunjung berjalan masuk, stage terlihat di ujung lorong | Tennis Indoor Senayan | `arena.py` |
| 9 | 0:59-1:12 | Lorong panji dan piala dari versi 4 | 16 tim, 1.000.000 USD, Satu piala | versi 4 |
| 10 | 1:12-1:20 | Stage dan penonton | Ours to take | `panggung.py` |
| 11 | 1:20-1:38 | Foto berbalik, ajakan nonton di baliknya, piala di samping | Tercetak di kertas | `akhir.py` |

Penggabungan: `v5/scripts/film5.py`.

Foto komunitas tetap foto asli yang tajam di atas kertas. Wajah peserta tidak diberi efek.

### Yang diperbaiki dari versi 4

| Bagian | Versi 4 | Versi 5 |
|---|---|---|
| Intro | Langsung melihat tokoh berjalan di hutan | Pemandangan luas dulu, tokoh baru muncul lewat gapura |
| Foto | Bingkai melayang di aula | Kertas yang tertiup angin, ditangkap, dan dimasuki |
| Stage | Mengikuti klip KIC, tetapi sepi dan kaku | Bentuk sama, ditambah asap, sorot yang bergerak dengan ketukan, layar yang hidup, dan pantulan basah |
| Penonton | Siluet dengan gerakan sama | Beberapa jenis badan, pakaian, dan gerakan (bersorak, melompat, memegang ponsel), waktunya tidak serempak, cahaya stage mengenai mereka |
| Arena | Gedung dilihat dari satu sudut | Kamera mendekat ke pintu masuk, orang berjalan di dekat kamera, lampu kota di latar |
| Ending | Teks di samping piala | Teks tercetak di kertas foto yang terbalik, lalu piala dan ajakan tampil penuh |

## 5. Gerakan Kongming

1. **Dasar:** rekaman gerak orang asli untuk berjalan, berhenti, berdiri, dan meraih, dipindahkan ke tulang model Kongming.
2. **Kaki:** telapak dikunci selama menapak supaya tidak meluncur.
3. **Tangan:** jari terbuka sebelum menangkap kertas, lalu menjepitnya. Siku dan bahu ikut bergerak.
4. **Badan:** berat badan berpindah, napas terlihat, langkah melambat sebelum menangkap.
5. **Wajah:** berkedip, melirik, dan kepala mengikuti arah pandang.
6. **Rambut dan mantel:** bergerak menyusul badan dengan pegas, memakai rantai tulang yang terlihat di model.
7. **Kamera:** satu gerakan pelan per adegan, tanpa guncangan.

Syarat lulus sebelum render penuh:

- Diputar sebagai video pendek dan diperiksa dari depan, samping, dan belakang.
- Telapak yang menapak bergeser rata-rata di bawah 0,2 cm per frame.
- Tidak ada sendi yang diam total lebih dari setengah detik saat tokoh terlihat dekat.
- Rambut, mantel, dan tangan tidak menembus badan atau kertas.

## 6. Cara membuat gambarnya tidak terasa 3D

1. **Bahan:** tekstur batu, genteng, dan plester asli yang warnanya diseragamkan seperti lukisan. Tidak ada plastik mengilap.
2. **Kongming:** kulit lembut, kilau logam diturunkan, garis cahaya bulan di tepi badan.
3. **Cahaya:** bulan dari belakang, sisa api jingga kecil di dalam bangunan, kabut hanya di pelataran.
4. **Kamera:** fokus dangkal dan benda kabur di depan lensa.
5. **Akhir:** pendar di bulan dan api, butiran film halus, dan warna yang disamakan antaradegan. Tidak ada filter yang merusak wajah atau teks.

## 7. Tahap kerja

| Tahap | Isi | Hasil yang kamu lihat | Butuh file model? |
|---|---|---|---|
| 1 | Satu contoh adegan: menangkap kertas foto di reruntuhan, dengan tokoh pengganti | Video 7 detik `out/contoh-v5-tangkap-foto.mp4` | Tidak |
| 2 | Intro, bangunan yang pulih, arena, stage dengan penonton, ending | Gambar tiap adegan | Tidak |
| 3 | Pasang Kongming, cocokkan bahan dan warnanya | Gambar dari 6 arah di samping rujukan | Ya |
| 4 | Gerakan: jalan, menangkap kertas, menoleh, menaiki tangga | Video pendek tiap gerakan | Ya |
| 5 | Film kasar satu lagu penuh, gambar kecil | Video 98 detik untuk dikoreksi | Ya |
| 6 | Render penuh, gabung lagu, periksa | `trailer-kic2026-v5.mp4` dan versi share | Ya |

**Titik persetujuan:** setelah tahap 1 (gaya), tahap 4 (gerakan), dan tahap 5 (film kasar). Render penuh baru dimulai setelah film kasar disetujui, supaya revisi tidak mengulang dari awal.

**Perkiraan waktu saya**, berdasarkan pengerjaan versi 4 di laptop ini:

- Tahap 1: sekitar 1 jam.
- Tahap 2 sampai 5: sekitar 4-6 jam, di luar waktu menunggu file model dan persetujuan.
- Tahap 6: sekitar 3-5 jam render, charger harus terpasang.

Render final memakai GPU Google Colab (`v5/colab`), bukan laptop. G4 dan L4 ditolak karena tidak tersedia, jadi yang dipakai Tesla T4 (1,32 unit per jam). Hasil ukur di 1920x1080: tangkap foto dengan Cycles sekitar 22 detik per gambar, intro dengan EEVEE sekitar 8 detik, stage dengan EEVEE sekitar 5 detik. Angka EEVEE berasal dari uji 16 sampel; render final memakai 32 sampel, jadi lebih lama. Arena dan ending belum terukur.

## 8. Risiko

| Risiko | Penanganan |
|---|---|
| Seniman tidak membalas atau tidak menjual filenya | Pakai pilihan B atau C di bagian 3 |
| File didapat tanpa tulang | Tulang dipasang ulang, tahap 4 lebih lama |
| Model terlalu berat untuk laptop | Rambut dan tekstur diringankan di adegan jauh |
| Klaim hak cipta | Tokoh, logo, piala, stage, dan lagu milik pihak lain. Minta izin penyelenggara KIC sebelum tayang resmi |
| Gaya terlalu mirip karya UoU Studio | Dunia dan cerita berbeda: reruntuhan malam dan kertas foto, bukan buku, laut, atau lorong lingkaran |

## 9. Keputusan yang saya ambil, bisa diubah

- Nama HOK Bandung ada di papan gapura dan logonya di panji, bukan di baju Kongming, supaya bajunya tetap sama persis.
- Peti dari versi 4 tidak dipakai lagi. Perannya diganti kertas foto yang ditangkap.
- Lagu, durasi, foto, dan teks ajakan sama dengan versi 4.
- Kongming dipakai di adegan 2 sampai 9 dan 13.
