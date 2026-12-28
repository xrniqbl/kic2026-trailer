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
