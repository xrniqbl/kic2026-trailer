p = "v5/PLANNING.md"
s = open(p, encoding="utf8").read()
def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70])
    s = s.replace(a, b)
r("# Planning trailer KIC 2026 versi 5: Kongming di dunia kertas", "# Planning trailer KIC 2026 versi 5: Lentera Kongming")
i = s.index("## 4. Cerita dan storyboard"); j = s.index("Foto komunitas tetap foto asli yang tajam")
s = s[:i] + '''## 4. Konsep, cerita, dan storyboard

**Konsep sendiri: lentera Kongming di atas awan megamendung.** Lentera terbang dalam bahasa Mandarin disebut 孔明灯, "lentera Kongming". Jadi benda yang membawa kenangan komunitas memang milik tokohnya. Awannya memakai pola megamendung, motif batik Cirebon, Jawa Barat, yang dibuat dari kertas berlapis. Tidak ada buku, laut, atau lorong lingkaran seperti di video referensi. Yang ditiru hanya rasanya: kertas berlapis, cahaya hangat dari belakang, bayangan biru-ungu, dan fokus dangkal.

**Cerita:** Kongming menerbangkan satu lentera. Lentera itu membuka peti di samping piala KIC, dan dari dalamnya terbang ratusan lentera berisi kenangan HOK Bandung. Ia berjalan bersama lentera-lentera itu sampai semuanya berkumpul di atas Jakarta.

Lagu dan waktunya sama dengan versi 4 (98 detik), supaya potongan gambar tetap jatuh di ketukan.

| # | Waktu | Gambar | Teks |
|---|---|---|---|
| 1 | 0:00-0:03 | Awan megamendung kertas terbuka lapis demi lapis, bulan besar di belakangnya | - |
| 2 | 0:03-0:06 | Kongming berjalan di jalan awan menuju peti dan piala, terlihat dari belakang | Ada yang belum selesai |
| 3 | 0:06-0:08 | Wajahnya dari dekat, api lentera kecil di tangannya memantul di mata | - |
| 4 | 0:08-0:12 | Ia membuka peti berlogo Honor of Kings di samping piala | - |
| 5 | 0:12-0:15 | Cahaya keluar, awan kertas berputar dan tersedot, lalu lentera menyembur keluar | - |
| 6 | 0:15-0:26 | Ia berjalan di atas awan malam, foto KIS4 menyala di lentera di sekelilingnya | Kita pernah nonton bareng |
| 7 | 0:26-0:36 | Awan berubah biru dini hari, kamera di depannya, foto KCT | Kita pernah bertanding bareng |
| 8 | 0:36-0:47 | Awan berubah emas pagi, kamera mengitarinya, foto BKC 2026 | Kita pernah merayakan bareng |
| 9 | 0:47-0:53 | Semua lentera berkumpul membentuk satu dinding foto, lalu terbang searah | Sekarang, giliran Jakarta |
| 10 | 0:53-0:59 | Awan tersibak, kota kertas Jakarta dan Tennis Indoor Senayan di bawahnya | Tennis Indoor Senayan |
| 11 | 0:59-1:03 | Lorong 16 panji kertas | 16 tim |
| 12 | 1:03-1:12 | Piala emas dikelilingi awan kertas dan lentera kecil | 1.000.000 USD, lalu Satu piala |
| 13 | 1:12-1:20 | Stage KIC versi kertas berlapis, Kongming memandang piala | Ours to take |
| 14 | 1:20-1:38 | Ajakan nonton, piala di kanan, lentera naik pelan | Grand Final KIC 2026, Minggu 10 Januari 2027, Tennis Indoor Senayan |

''' + s[j:]
r("hanya bingkainya yang bergaya kertas", "hanya lentera pembawanya yang bergaya kertas")
r("| 1 | Satu contoh adegan: lorong kertas dengan siluet pengganti |", "| 1 | Satu contoh adegan: lentera di atas awan kertas dengan tokoh pengganti |")
r("| 2 | Dunia kertas lain: buku, hutan, peti, kota, stage |", "| 2 | Dunia kertas lain: awan pembuka, peti, kota, stage |")
r("| Gaya terlalu mirip karya UoU Studio | Komposisi, buku, foto, dan cerita dibuat sendiri |", "| Gaya terlalu mirip karya UoU Studio | Dunia, benda, dan cerita berbeda: lentera dan awan megamendung, bukan buku, laut, atau lorong lingkaran |")
r("- Logo HOK Bandung pindah ke sampul buku dan panji,", "- Logo HOK Bandung pindah ke lentera utama dan panji,")
r("Angka ini bisa berubah kalau model Kongming sangat berat, karena laptop memakai grafis bawaan.", "Render penuh direncanakan di GPU G4 Google Colab (`v5/colab`). Kecepatan dan pemakaian unitnya belum diukur, jadi angka tahap 6 di atas masih memakai kecepatan laptop.")
open(p, "w", encoding="utf8").write(s)
