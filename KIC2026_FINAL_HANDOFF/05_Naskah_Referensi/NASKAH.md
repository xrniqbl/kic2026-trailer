# Trailer undangan KIC 2026: HOK Bandung (versi 4)

- Format: 1920x1080 (16:9), 24 fps, sekitar 98 detik
- Lagu: "Ours To Take", KIC2026 Theme Song (JKT48), 160 BPM (1 bar = 1,5 detik)
- Potongan lagu: 0:00-1:09,3 lalu 2:09,3-2:36,5, disambung di ketukan dan berakhir di penutup asli lagu
- Tanpa narator. Cerita dibawa gambar, teks singkat, dan lagu.
- Tidak ada potongan video dari Honor of Kings, klip lagu, atau YouTube. Semua adegan dibuat di Blender.

## Gagasan

Seorang pengembara laki-laki, berjubah biru sebatas lutut dengan logo HOK Bandung di punggungnya, berjalan di hutan dan menemukan kotak di samping
piala KIC 2026. Saat kotak dibuka, semuanya tersedot ke dalam kenangan komunitas
HOK Bandung. Kenangan itu berakhir di Jakarta, tempat grand final digelar.

Pengembara ini karakter orisinal, bukan hero Honor of Kings.

## Storyboard

| # | Waktu | Gambar | Teks |
|---|---|---|---|
| 1 | 0:00-0:03 | Pengembara berjalan di hutan pagi | - |
| 2 | 0:03-0:06 | Dari belakang, altar dengan kotak dan piala terlihat di depan | Ada yang belum selesai |
| 3 | 0:06-0:08 | Wajah pengembara dari dekat | - |
| 4 | 0:08-0:12 | Ia berhenti di altar, tangannya meraih tutup kotak berlogo Honor of Kings | - |
| 5 | 0:12-0:15 | Kotak terbuka di ketukan, semua berpusar tersedot ke dalam | - |
| 6 | 0:15-0:26 | Ia berjalan di aula kenangan, kamera dari belakang memperlihatkan logo di jubah, foto KIS4 Watch Party beterbangan | Kita pernah nonton bareng |
| 7 | 0:26-0:36 | Aula yang sama bercahaya biru, kamera di depannya, foto KCT Region Bandung | Kita pernah bertanding bareng |
| 8 | 0:36-0:47 | Aula yang sama bercahaya emas, kamera mengitarinya, foto BKC 2026 | Kita pernah merayakan bareng |
| 9 | 0:47-0:53 | Dinding foto, lalu terbakar jadi bara emas | Sekarang, giliran Jakarta |
| 10 | 0:53-0:59 | Gedung Tennis Indoor Senayan malam hari, orang berdatangan | Tennis Indoor Senayan |
| 11 | 0:59-1:03 | Lorong 16 panji menuju panggung | 16 tim |
| 12 | 1:03-1:08 | Kamera mengitari piala | 1.000.000 USD |
| 13 | 1:08-1:12 | Piala berputar | Satu piala |
| 14 | 1:12-1:20 | Panggung grand final dan penonton | Ours to take |
| 15 | 1:20-1:38 | Ajakan nonton, piala berputar di kanan | lihat di bawah |

## Ajakan

> (logo Honor of Kings) Nonton bareng HOK Bandung
> **GRAND FINAL KIC 2026**
> Minggu, 10 Januari 2027
> Tennis Indoor Senayan, GBK, Jakarta
> Gratis masuk
> hokbandung.id

"Gratis masuk", "16 tim", dan "1.000.000 USD" mengikuti poster resmi KIC2026. Cek lagi ke panitia sebelum tayang.

## Cara pembuatan

1. Pengembara: `v3/scripts/hero.py`, dengan tubuh dan wajah di `man.py`, rambut di `locks.py`, tangan di `hands.py`, jubah di `cape.py`. Gerak di `motion.py` dan `hero_base.py`, dasarnya rekaman gerak manusia. Logo jubah: `assets/logo/hokbdg_white.png`, dibuat oleh `crest.py`.
2. Hutan, altar, kotak: `v3/scripts/forest.py`, `chest.py`. Adegan pembuka: `intro3d.py`.
3. Aula kenangan, tempat foto komunitas beterbangan: `v3/scripts/memory.py`.
4. Gedung, panggung, penonton: `v3/scripts/venue3d.py`, `people.py`. Panggung ditiru dari klip lagu, gambar layarnya dibuat oleh `ledart.py`. Bentuk gedung hanya pendekatan.
5. Piala: `blender/trophy3d.py`, dibuat mengikuti foto resmi, jadi mirip tetapi tidak identik.
6. Render semua adegan 3D: `v3/render_all.sh` (aman diulang, frame yang sudah ada dilewati).
7. Dinding foto, pusaran, partikel, teks, warna: `tools/film.py`.

## Sumber dan izin

Milik pihak lain, minta izin sebelum dipakai untuk publikasi resmi:

| Bahan | Pemilik |
|---|---|
| Lagu "Ours To Take" (youtu.be/g9dP2Nn8nNU) | HoK Esports. Paling mungkin kena klaim hak cipta. |
| Logo Honor of Kings, lambang KIC, desain piala | Penyelenggara KIC |
| Rancangan stage KIC 2026, ditiru dalam 3D dari klip "Ours To Take"; tulisan logo di papan nama dijiplak dari klip itu | Penyelenggara KIC |
| Logo HOK Bandung di jubah | Komunitas HOK Bandung |
| Foto acara | Dokumentasi KIS4 Bandung, KCT Bandung, BKC 2026. Wajah peserta terlihat jelas. |

Bebas dipakai:

| Bahan | Lisensi |
|---|---|
| Pohon, tanaman, batu, tekstur, langit | Poly Haven, CC0 |
| Tubuh, kulit, mata, alis, rambut dasar, sepatu | MPFB / MakeHuman, CC0 |
| Rekaman gerak jalan | CMU Motion Capture Database, bebas dipakai |
| Font Anton dan Poppins | SIL Open Font License |
