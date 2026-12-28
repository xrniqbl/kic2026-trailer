# KIC 2026 Trailer — HOK Bandung

Bahan produksi trailer *Grand Final KIC 2026* (Minggu, 10 Januari 2027, Tennis
Indoor Senayan). Semua gambar dibuat di Blender; tidak ada potongan video atau
audio pihak lain di repo ini.

Repo ini **hanya berisi kode, skrip, dan catatan**. Berkas berat (`.blend`,
video, tekstur, foto komunitas, hasil render) sengaja tidak diikutkan — lihat
[`.gitignore`](.gitignore).

- Format film: 1920×1080, 24 fps, ±98 detik
- Lagu: "Ours To Take" (KIC2026 Theme Song) — **tidak** disertakan di repo
- Cerita dan storyboard lengkap: [`NASKAH.md`](NASKAH.md)

---

## Isi repo

```
NASKAH.md              naskah, storyboard, dan daftar sumber
blender/               skrip kecil: piala, altar, uji render
v3/scripts/            generasi pertama: hero, hutan, aula kenangan, venue
v5/scripts/            generasi kedua: Jakarta, Garuda, stadion, malam, grading
  v5l/                 skrip mandiri (satu berkas, jalankan di scene kosong)
    sumber/            sumber + alat bersama; dijahit oleh bangun.py
v5/uji/                pemeriksa dan audit (kontak kaki, tabrakan, kamera)
  tugas/               definisi tugas render untuk Colab (JSON)
v5/colab/              skrip kendali mesin Colab (unggah, render, unduh)
out/<nama-proyek>/     versi skrip yang sudah dikemas + BACA-DULU
```

### `v5/scripts/v5l/` — skrip mandiri

Semua berkas di sini bisa dibuka langsung di Blender: **Scripting → Open →
Run Script**. Tidak ada yang memulai render sendiri, dan semuanya aman
dijalankan ulang.

| Skrip | Membuat |
|---|---|
| `kic_blok.py` | Blok kota SCBD: 4 tipe menara, fasad 3D, atap, jalan, videotron |
| `kic_kolosal.py` | Garuda raksasa: terbang, menukik, mendarat di GBK |
| `kic_gbk.py` | Suasana Stadion GBK: atap, plaza, lampu pilar, *searchlight* |
| `kic_stage.py` | Terbang spiral menuju piala + kamera pengejar |
| `kic_grading.py` | *Color grading* Teal & Golden Hour + compositor |
| `kic_tennis_indoor.py` | Model Tennis Indoor Senayan + plaza + senja |
| `kic_terbang_garuda.py` | Animasi terbang 240 frame untuk rig berhierarki |
| `kic_malam_scbd.py` | SCBD malam: jendela mikro, kaca, lampu, aspal basah |
| `kic_lookdev.py` | Uji *lookdev* dan probe GPU/denoiser |
| `kic_landmark.py`, `kic_scbd.py` | Monas dan menara SCBD |

Contoh:

```bash
blender -b --python v5/scripts/v5l/kic_tennis_indoor.py
```

`kic_terbang_garuda.py` butuh scene yang sudah berisi rig bernama `Garuda_Rig`.
Nama tulang diatur di daftar `TULANG` di bagian atas skrip.

### `v5/scripts/v5l/sumber/`

Sumber tiap skrip mandiri beserta `alat.py` (pembangun node, compositor,
pengaturan Cycles). Setelah mengubah berkas di `sumber/`, jahit ulang:

```bash
python v5/scripts/v5l/sumber/bangun.py
```

Perintah itu menulis ulang `kic_*.py` di folder induknya. Jangan mengedit
hasil jahitan secara langsung — perubahannya akan hilang.

### `v5/uji/`

Pemeriksa yang dipakai untuk mengaudit gerak sebelum render. Semuanya membaca
`v5/*.blend` dan mencetak angka, bukan gambar:

- `ukur_kaki.py`, `ukur_sepatu.py`, `cek_melayang.py` — kaki menapak atau melayang
- `cek_pinggul.py` — tinggi pinggul dan lonjakan vertikal
- `cek_tembus3.py` — tabrakan antarobjek (BVH)
- `audit_adegan.py`, `audit_layar.py` — lonjakan kamera dan objek di layar
- `cek_tennis.py`, `cek_malam.py`, `cek_look.py` — uji tampilan per adegan

```bash
blender -b v5/film.blend --python v5/uji/cek_melayang.py
```

### `v5/colab/`

Skrip kendali untuk mesin Google Colab (A100/L4). Alur umumnya:
bungkus skrip → unggah → render → unduh per frame → matikan mesin.

Titik masuk yang paling sering dipakai:

| Berkas | Guna |
|---|---|
| `v5l_rantai.sh` | Kirim paket, jalankan, ambil hasil |
| `film_ulang.sh` | Render ulang beberapa adegan lalu matikan mesin |
| `final_root.sh` | Render film penuh, lewati frame yang sudah ada |
| `lihat_film.sh` | Pantau progres tanpa mengubah apa pun |
| `jaga_baterai.sh` | Hentikan render bila baterai laptop kritis |

`v5/uji/tugas/*.json` mendefinisikan tugas: berkas yang dikirim, perintah
yang dijalankan, dan pola berkas hasil yang diunduh.

---

## Yang perlu disesuaikan

Skrip ditulis di mesin pengembang, jadi beberapa path masih absolut:

- `C:/Users/Iqbal/Documents/kic2026-trailer/...` di skrip `v5/uji/rapi_*.py`,
  `v5/uji/kemas_*.py`, dan `v5/scripts/film5.py`
- `/home/iqbal/...` dan `/content/...` di skrip Colab

Ganti dengan path Anda sendiri. Skrip di `v5/scripts/v5l/` yang berdiri sendiri
tidak menyimpan path apa pun dan bisa dijalankan dari mana saja.

## Menjalankan pemeriksaan

Butuh Blender 4.5 atau 5.x. Repo ini diuji pada keduanya; perbedaan API
(compositor, Glare, denoiser) ditangani di `v5/scripts/v5l/sumber/alat.py`.

Denoiser: OptiX gagal di A100 Colab. `kic_lookdev.py` mendeteksi ini dan
jatuh ke OpenImageDenoise.

## Sumber dan izin

Lagu, logo Honor of Kings, logo KIC, dan foto komunitas **tidak** ada di repo
ini dan tetap milik pemiliknya masing-masing. Minta izin sebelum memakai
materi itu untuk publikasi resmi. Daftar lengkap ada di
[`NASKAH.md`](NASKAH.md) bagian *Sumber dan izin*.

Model dan tekstur yang diunduh (Poly Haven, ambientCG, dan sejenisnya) tidak
disertakan; unduh ulang sesuai lisensinya.
