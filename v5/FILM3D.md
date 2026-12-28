# KIC 2026 • Garuda v5e

[Trailer penuh](../out/trailer-kic2026-v5e-cinema.mp4) · [Dua adegan Garuda](../out/garuda-cinema-v5e.mp4) · [Gambar dari video](../out/garuda-cinema-v5e.jpg)

Output 1920 × 1080, 60 fps, H.264 Rec.709, AAC stereo. Versi terdahulu tetap tersimpan. Durasi dan penyuntingan audio mengikuti v5d. Render v5e tidak membaca foto SCBD dari v5d atau aset percobaan di folder cinema.

| Posisi dalam trailer | Adegan | Cara pembuatan |
|---|---|---|
| 00:58,80–01:01,80 | Menukik dari atas awan | Volume 3D dengan turbulensi periodik, hamburan dan transmisi cahaya sepanjang sinar kamera. |
| 01:01,80–01:04,80 | Mengitari Monas | Tugu, pelataran, taman, bangunan dan jalan dimodelkan sebagai mesh. |
| 01:04,80–01:07,80 | Melintasi SCBD | Kamera bergerak di antara gedung. Fasad dan cahaya kantor dihitung dari koordinat lokal tiap gedung. |
| 01:07,80–01:10,80 | Melayang di atas Tennis Indoor Senayan | Fasad melengkung dengan 144 sirip, papan nama berelief, lobi, tangga dan lampu. |
| 01:24,30–01:37,80 | Memutari panggung | Model burung yang sama di atas render animasi 3D panggung asli. Gerakan kamera latar diperlambat dan bingkai digeser ke atas seperti v5d. |

## Model dan batas rekonstruksi

- Geometri Garuda berasal dari rig proyek. Rentang sayap di luar sekitar 66 m. Skala setelah muncul di panggung tetap 1,06. Pergerakan leher, kepala, cakar, jambul, kepakan, dan ujung bulu mengikuti tulang. Cahaya dihitung dengan peta bayangan 2048 × 2048, antialiasing 4 sampel dan 3 sampel waktu pada burung.
- Blender membangun mesh dan menghitung pose. ModernGL merender kota dan Garuda di lapisan 3D terpisah dengan kamera yang diselaraskan per adegan. Awan pembuka dirender dengan ray marching. Pantulan langit dan pencahayaan jendela bersifat prosedural. Tidak ada simulasi pantulan atau bayangan timbal balik penuh antara Garuda dan kota.
- Denah berdasarkan data lokal di `v5/dl/jakarta` © [kontributor OpenStreetMap](https://www.openstreetmap.org/copyright), ODbL. Sejumlah tinggi gedung diestimasi dari luas tapak. Desain tampak, taman, pohon, cahaya, arus kendaraan, Monas dan arena adalah interpretasi artistik. Waktu terbang dipadatkan lewat potongan kamera.
- [Video acuan](https://www.tiktok.com/@honorofkings.og.id/video/7563970524523597077) dipakai untuk arah gerak dan pencahayaan. Materi di luar dua bagian Garuda berasal dari master v5c termasuk dokumentasi komunitas. Audio dari `audio/film_v5d.wav` milik proyek.

## Render ulang

Jalankan dari folder utama proyek. Python sistem memerlukan NumPy, SciPy dan OpenCV. Lingkungan tools/venv memakai ModernGL, Pillow, NumPy dan OpenCV. Pastikan Blender 5.3, OpenGL 4.3, FFmpeg dan FFprobe tersedia.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$dir = 'v5/scripts/film3d'
& $blender -b --factory-startup --python-exit-code 1 -P "$dir/gerak_garuda.py"
& $blender -b --factory-startup --python-exit-code 1 -P "$dir/cek_ruang.py" -- 0 810 1
& $blender -b --factory-startup --python-exit-code 1 -P "$dir/kota.py"
python "$dir/uap.py"
tools/venv/Scripts/python.exe "$dir/terbang.py" render
python "$dir/pratinjau_garuda.py"
python "$dir/rakit_garuda.py"
python "$dir/verifikasi_garuda.py"
python "$dir/inspeksi.py"
```

Untuk uji gambar, jalankan `terbang.py` tanpa argumen. Tambahkan `render luar` atau `render dalam` untuk memproses salah satu klip. File antara tersimpan di `v5/film3d`. Uji ruang mengecek geometri panggung terpilih di semua frame. Penonton, piala, lantai, lampu sorot dan kabut dikecualikan dari uji ini.

