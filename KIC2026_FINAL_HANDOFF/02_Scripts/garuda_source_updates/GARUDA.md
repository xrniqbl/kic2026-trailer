# Edisi Garuda • KIC 2026

Master baru ada di `out/trailer-kic2026-v5d-garuda.mp4`. Potongan dua adegan ada di `out/garuda-jakarta-panggung.mp4`. Format keduanya 1920 × 1080, 60 fps, H.264, audio stereo. Master v5c dan WAV v5d tetap tersedia di tempat semula.

| Waktu trailer | Adegan |
|---|---|
| 00:58,80–01:01,80 | Garuda menukik dan menembus awan. |
| 01:01,80–01:04,80 | Kamera bergerak mengitari Monas. |
| 01:04,80–01:07,80 | Kamera mengikuti kepakan dari samping di depan gedung SCBD. |
| 01:07,80–01:10,80 | Garuda melambat dan melayang di atas Tennis Indoor Senayan. |
| 01:24,30–01:37,80 | Garuda keluar dari arah piala, memutari panggung dan merentangkan sayap. |

Adegan terbang luar memakai waktu adegan perjalanan ke dalam gedung pada v5c. Gambar fasad memakai hasil render arena milik proyek. Adegan panggung diperpanjang enam detik mengikuti audio `audio/film_v5d.wav`. Kamera panggung mengolah kembali bagian awal render bersih v5c dengan gerakan lebih lambat dan tambahan ruang di atas layar. Model Garuda bergerak dalam ruang 3D melalui 206 tulang. Skala panggung tetap 1,06. Adegan luar memakai satuan 10 meter, dengan rentang sayap terbuka sekitar 65–67 meter.

## Garuda dan Jakarta saat senja

Paket ini memakai Blender Cycles. Uji dilakukan dengan Blender 4.3.2. Jalankan perintah dari akar repo dalam proses Blender terpisah. Pilih folder keluaran baru agar hasil terdahulu tetap tersedia.

```bash
blender -b --factory-startup --python-exit-code 1 -P v5/uji/rakit_senja.py -- ./hasil
blender -b ./hasil/Garuda-Jakarta-Detail.blend --python-exit-code 1 -P v5/uji/cek_senja.py
```

Buka `hasil/Garuda-Jakarta-Detail.blend`, pilih scene lalu tekan F12. Adegan 01–03 adalah potret terbang, sayap dan wajah. Adegan 04 memperlihatkan gerakan kamera melewati kota selama 96 frame. Adegan 05 berisi rig Garuda dengan 206 tulang dan kamera pengikut selama 324 frame pada 24 fps. Jejak cahaya disembunyikan agar siluet sayap terbaca.

Adegan 06 memperlihatkan Monas dengan lensa 87 mm, menggunakan objek yang sama dengan adegan 04. Jika mengubah geometri Monas di salah satu adegan, perubahan ikut terlihat di adegan lainnya. Kamera adegan 06 terpisah sehingga komposisinya bisa disesuaikan tanpa memengaruhi gerakan kamera kota. Untuk melihat perubahan bentuk dari dekat, pilih objek yang namanya diawali `Monas | marmer` dan aktifkan tampilan lokal.

Versi detail menambahkan dek pengamatan dengan pagar, api emas beralur, permukaan marmer, pelataran, pencahayaan tugu, pohon, teras, balkon, dan kisi per lantai. Posisi tugu diperbarui untuk menampakkan dasarnya. Gambar ini merupakan interpretasi artistik. Keterangan bentuk umum bisa dilihat di [Cagar Budaya Jakarta](https://dinaskebudayaan.jakarta.go.id/cagar-budaya/bangunan/monumen-nasional/).

`v5/scripts/kota_senja.py` membangun menara, fasad, Monas, jalan dan lanskap dalam beberapa lapisan jarak. Langit prosedural ikut dipantulkan oleh kaca. Tata letaknya dirancang untuk setiap sudut kamera. Kendaraan dan lampu jalan bersifat statis. Pembuatan potret ini memakai kelas Simpul dari `v5/scripts/jakarta.py` dan tidak memerlukan unduhan peta. Rangkaian render film berbasis peta di bawah tetap memakai lingkungan aslinya. Merakit paket senja tidak menimpa video master.

Untuk merender PNG secara terpisah, tentukan folder, lebar dalam piksel, batas sampel dan nama bidikan. Untuk uji cepat, gunakan `800 8`. Opsi `--simpan` menyertakan berkas Blender per bidikan dan `--blend` hanya menghasilkan berkas Blender.

```bash
blender -b --factory-startup --python-exit-code 1 -P v5/uji/potret_senja.py -- ./potret 1920 72 terbang
blender -b --factory-startup --python-exit-code 1 -P v5/uji/potret_senja.py -- ./potret 1920 64 sayap
blender -b --factory-startup --python-exit-code 1 -P v5/uji/potret_senja.py -- ./potret 1920 32 kota
blender -b --factory-startup --python-exit-code 1 -P v5/uji/potret_senja.py -- ./potret 1280 36 dekat
blender -b --factory-startup --python-exit-code 1 -P v5/uji/ukur_mata_baru.py
```

Pemeriksa mata memakai `v5/cycles_v5k` secara bawaan. Gunakan variabel lingkungan `SUMBER=scripts` untuk memeriksa versi panggung.

Kedua sumber `garuda.py` menggunakan bentuk wajah yang sama. Radius kornea tersimpan di komponen merah atribut `sifat` untuk bahan mata. Jalankan ulang `gerak_garuda.py` sebelum komposit GPU dengan `terbang.py` agar mesh dan atribut baru ikut diekspor. Berkas Blender dan hasil render lama perlu dibuat ulang untuk menampilkan perubahan ini.

## Sumber visual

- [Referensi gerak dan cahaya](https://www.tiktok.com/@honorofkings.og.id/video/7563970524523597077) dari Honor of Kings Indonesia. Tidak ada cuplikan video atau suara TikTok di dalam edit ini.
- Denah kota, gedung dan jalan © [kontributor OpenStreetMap](https://www.openstreetmap.org/copyright), ODbL. Data lokal ada di `v5/dl/jakarta`. Tinggi yang belum tercatat ditaksir. Monas, taman, pencahayaan, lalu lintas, dan Tennis Indoor merupakan rekonstruksi artistik. Gerakan berpindah melalui potongan kamera sehingga jarak tempuh tidak berskala waktu nyata.
- [SCBD at night](https://commons.wikimedia.org/wiki/File:SCBD_at_night.jpg), Pemerintah Jakarta, 22 April 2019. Foto dipotong, diberi gerak kamera dan disesuaikan warnanya. Tampilan gedung mengikuti tahun foto.
- Audio, materi acara, dan izin publikasi mengikuti proyek awal. Lihat `NASKAH.md` untuk daftar pemilik materi. Audio pratinjau berupa dua cuplikan WAV yang sudah disediakan proyek.

## Render ulang

Jalankan di direktori utama `kic2026-trailer`. Gunakan Blender 5.3, Python dengan paket dari `tools/venv`, FFmpeg, dan OpenGL 4.3. Jalur ini memakai render kamera yang sudah ada di `v5/hasil_final`, master v5c dan audio v5d. Masukan dan hasil antara tersimpan di `v5/garuda_cut`. Cadangan skrip sebelum revisi bernama `garuda_awal.py` dan `jakarta_awal.py` di sana.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P v5/scripts/orbit_monas.py
& $blender -b --factory-startup --python-exit-code 1 -P v5/scripts/detail_monas.py
& $blender -b --factory-startup --python-exit-code 1 -P v5/scripts/gerak_garuda.py
& $blender -b --factory-startup --python-exit-code 1 -P v5/scripts/cek_ruang.py -- 0 810 1
tools/venv/Scripts/python.exe v5/scripts/terbang.py render
python v5/scripts/rakit_garuda.py
python v5/scripts/pratinjau_garuda.py
```

Dua skrip Monas melewati frame yang sudah ada. Jika mengubah model, cahaya atau kamera Monas, arsipkan folder `merdeka` dan `cawan` sebelum render ulang. Untuk memeriksa gambar kunci saja, jalankan `terbang.py` tanpa argumen. Skrip `terbang.py render dalam` merender ulang panggung saja, dan `terbang.py render luar` merender perjalanan Jakarta saja. Setelah mengubah salah satu bagian, rakit lagi kedua MP4.

Pemeriksaan ruang membandingkan mesh terdeformasi dengan geometri panggung pada setiap frame. Daftar benda yang dikecualikan mengikuti uji proyek, termasuk sorot, kabut, lantai dan objek bernama trophy.
