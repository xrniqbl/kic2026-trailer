# Planning visual: trailer KIC 2026 lebih nyata seperti film

Berlaku untuk versi 5. Alur, lagu, durasi, dan model Musashi tidak berubah. Rencana cerita tetap di `PLANNING.md`.

## 1. Jawaban singkat

Bisa dibuat jauh lebih dekat ke film: cahaya, kulit, kain, kamera, latar, dan penonton. Ada satu batas. Musashi adalah model game dengan tekstur lukisan, dan bentuk serta teksturnya tidak boleh diubah. Jadi sasarannya **film animasi CG sinematik**, bukan rekaman kamera orang sungguhan.

## 2. Hasil uji

Uji pada gambar yang sama, `kenangan` bab 1 frame 120, di `v5/uji/nyata/banding.jpg`:

| | EEVEE (dipakai sekarang) | Cycles (menghitung pantulan cahaya) |
|---|---|---|
| Bayangan dan cahaya di kulit | Berbintik pada setelan lama | Halus |
| Kedalaman kabut | Datar | Lebih berlapis |
| Kontras | Kuat | Lebih pucat, perlu diatur ulang |
| Waktu di laptop | 23-27 detik per gambar | 631 detik per gambar |

**Kesimpulan:** mengganti mesin render saja tidak cukup. Perbedaan terbesar datang dari pencahayaan, isi latar, dan kamera. Cycles dipakai di adegan yang memperlihatkan hero dari dekat.

## 3. Penyebab gambar buram

| Penyebab | Perbaikan | Status |
|---|---|---|
| Pratinjau dirender 1280x720 lalu dibesarkan ke 1920x1080 | Render langsung 1920x1080 | Dipakai di pratinjau v5d |
| Pergeseran warna di tepi gambar menyala terus | Dikurangi dari 0,0022 ke 0,0002; hanya muncul saat hentakan dan sedotan | Selesai |
| Lensa terlalu terbuka, banyak bagian di luar fokus | Bukaan diperkecil di adegan kotak, kenangan, tangkap, arena, lorong, dan stage. Adegan hadiah dan piala masih gambar versi 4 | Selesai |
| Butiran film dan pendar terlalu kuat | Butiran 0,030 ke 0,014; pendar 0,95 ke 0,70 | Selesai |
| Gambar arena, kenangan, dan piala ikut diperbesar | Pembesaran dihapus atau dikecilkan | Selesai |
| Bitrate video 8 Mbps | Mengikuti kualitas, sampai 30 Mbps | Selesai |

Ketajaman terukur pada gambar gabungan (makin besar makin tajam): lorong 230 ke 617, stage 103 ke 486, arena 318 ke 331. Sebagian kenaikan di lorong berasal dari gambar panji yang lebih ramai.

## 4. Rencana per bagian

### A. Cahaya

1. Satu sumber utama per adegan: bulan di reruntuhan, layar LED di stage, lampu gedung di arena. Lampu tambahan hanya mengisi bayangan.
2. Rasio terang-gelap wajah sekitar 4:1, supaya bentuk wajah terbaca tanpa terlihat rata.
3. Cahaya api jingga dari balai ikut mengenai mantel dan kulit saat hero lewat.
4. Cahaya dari foto kenangan mengenai sisi tubuh yang menghadap foto.

### B. Hero

1. Bentuk, warna, dan tekstur asli tetap. Yang diatur hanya cahaya yang jatuh padanya.
2. Kedipan mata dan napas halus bila model punya titik yang bisa digerakkan tanpa mengubah bentuk diamnya. Ini harus diuji dulu.
3. Kaki dikunci lebih rapat. Sekarang masih bergeser sampai sekitar 3 cm sesekali.
4. Kain bergerak dengan berat yang berbeda: mantel berat, pita dan rambut ringan.

### C. Reruntuhan

1. Batu lantai basah tidak merata, lumut di celah, retakan, dan pecahan genteng dengan ukuran beragam.
2. Rumput dan daun kering di tepi jalan yang bergerak pelan.
3. Gunung diberi tekstur dan lereng yang terbaca. Sekarang masih seperti potongan kertas polos.
4. Debu di berkas cahaya, dan kabut tipis yang bergerak di lantai.

### D. Arena

1. Orang di dekat kamera diberi pakaian dan rambut yang lebih rinci; yang jauh tetap ringan.
2. Pantulan lampu gedung di lantai basah.
3. Kaca lobi, antrean, dan petugas supaya pintu masuk terasa ramai.
4. Panji KIC memakai desain stage (sudah selesai).

### E. Stage dan penonton

1. Kulit dan baju penonton menerima warna layar dan sorot lampu.
2. Penonton terdepan memakai mesh lebih rinci, terutama tangan.
3. Asap tipis di berkas lampu, pantulan stage di lantai.
4. Lorong 16 panji memakai logo tim (sudah selesai).

### F. Kamera

1. Gerakan berbobot: mulai pelan, berhenti pelan, dengan goyangan tangan yang sangat kecil.
2. Panjang lensa tetap dalam satu adegan, kecuali saat tersedot.
3. Fokus berpindah hanya bila ada alasan cerita, misalnya dari wajah hero ke foto.
4. Buram gerak mengikuti kamera film (setengah lama tiap gambar). Setelan sekarang lebih pendek supaya tajam, jadi keduanya dibandingkan dulu.

### G. Warna akhir

1. Reruntuhan: biru dingin dengan jingga api. Arena: biru dan magenta. Stage: biru KIC dan emas.
2. Bagian paling gelap tidak hitam mati, bagian paling terang tidak putih rata.
3. Warna kulit disamakan di semua adegan hero.
4. Wajah peserta, logo, dan teks tidak diberi efek.

## 5. Mesin render dan biaya

GPU dicoba dari yang terkuat pada 24-25 Desember 2026, tanpa mesin lain yang menyala:

| GPU | Hasil |
|---|---|
| H100 | Ditolak: akun tidak punya jatah untuk GPU ini |
| A100 | Tidak tersedia saat dicoba (dua kali, kode 503) |
| G4 | Tidak tersedia saat dicoba (dua kali, kode 503) |
| L4 | Tidak tersedia saat dicoba (dua kali, kode 503) |
| T4 | Bisa disewa, 1,32 unit per jam |

Skrip pratinjau sekarang selalu mencoba A100, G4, dan L4 lebih dulu, baru T4. Saldo terakhir 188,80 unit.

Perkiraan untuk T4 di 1920x1080. Dasarnya adegan tangkap yang pernah dirender dengan Cycles: 168 gambar dalam 4.216 detik, sekitar 25 detik per gambar.

| Bagian | Gambar | Mesin | Waktu T4 | Unit |
|---|---|---|---|---|
| Kotak, kenangan, tangkap | 1.309 | Cycles | sekitar 9 jam | sekitar 12 |
| Intro | 84 | EEVEE | sekitar 25 menit (terukur) | di bawah 1 |
| Stage | 180 | EEVEE | sekitar 25 menit (terukur) | di bawah 1 |
| Arena dan ending | 576 | EEVEE | sekitar 30 menit (terukur) | di bawah 1 |
| Lorong | 108 | EEVEE | belum terukur | - |

Waktu akan bertambah bila rumput, lumut, dan mesh penonton sudah masuk. Angkanya diukur ulang di tahap 2.

## 6. Urutan kerja

| Tahap | Isi | Yang Anda lihat |
|---|---|---|
| 1 | Pratinjau v5d ukuran penuh: panji baru, logo tim, tanpa kertas di arena dan stage, gambar lebih tajam | Video 98 detik |
| 2 | Tiga gambar contoh bergaya film: wajah hero, reruntuhan, stage | Gambar sebelum dan sesudah |
| 3 | Setelah gaya disetujui: cahaya dan latar semua adegan | Satu gambar per adegan |
| 4 | Gerak kecil: kaki, kain, kamera, penonton | Video pendek |
| 5 | Render penuh, gabung lagu, periksa | `trailer-kic2026-v5.mp4` |

**Titik persetujuan:** setelah tahap 1, tahap 2, dan tahap 4. Render penuh tidak dimulai sebelum disetujui.

## 7. Tim dan logo

Enam belas tim dari halaman KIC 2026 di Liquipedia: Influence Rage, LOS, Dominator by Nemesis, Kagendra, Bigetron by Vitality, Rex Regum Qeon, BOOM Esports, JGame Esports, TNT Tropang Alab, Geekay Esports, Aurora Gaming, ROC Esports, Natus Vincere, Nongshim RedForce, Team Stallions, S8UL Esports.

- Empat wakil Indonesia cocok dengan berita esports.id. Nongshim RedForce cocok dengan jadwal di situs Bigetron. Sebelas tim lain baru punya satu sumber.
- Logo diambil dari server gambar yang dipakai situs Bigetron. Untuk LOS dan Geekay dipakai berkas lebih besar dari situs mereka sendiri.
- Sebagian besar logo asalnya hanya sekitar 192 piksel, lalu dirapikan. Berkas asli dari tim akan lebih tajam di panji terdekat.

## 8. Risiko

| Risiko | Penanganan |
|---|---|
| Lisensi model Musashi belum jelas | Link halaman unduhannya diperlukan sebelum trailer diunggah |
| Logo tim, HoK, KIC, dan piala milik pihak lain | Minta izin penyelenggara atau tim sebelum tayang resmi |
| Tim gugur sebelum Grand Final | Teks "16 tim" tetap benar karena menyebut peserta turnamen |
| GPU kuat tetap tidak tersedia | Render di T4, dibagi per adegan supaya bisa dilanjutkan |
