p = "v5/PLANNING.md"
s = open(p, encoding="utf8").read()
def cut(a, b, new):
    global s
    assert s.count(a) == 1 and s.count(b) == 1, (s.count(a), s.count(b), a, b)
    i, j = s.index(a), s.index(b)
    assert i < j
    s = s[:i] + new + s[j:]
cut("**Cerita:** tempat ini dulu", "Foto komunitas tetap foto asli", '''**Hero:** Musashi, dari file yang dikirim pengguna (`v5/model/musashi`). Ia menggantikan Kongming karena file 3D Kongming tidak tersedia. Dua pedang di tangannya dihapus, sarung pedang di pinggang tetap ada. Bagian lain dokumen ini yang masih menyebut Kongming adalah catatan rencana lama.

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

''')
open(p, "w", encoding="utf8", newline="\n").write(s)
print("planning diperbarui")
