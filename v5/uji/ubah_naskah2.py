p = "v5/PLANNING.md"
s = open(p, encoding="utf8").read()


def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70])
    s = s.replace(a, b)


def cut(a, b, new):
    global s
    i = s.index(a)
    j = s.index(b, i)
    s = s[:i] + new + s[j:]


r("versi 5: Lentera Kongming", "versi 5: Kongming di reruntuhan malam")
r("lembut, seperti ilustrasi dan kerajinan kertas, tidak terasa seperti 3D polos.", "lembut seperti ilustrasi, tidak terasa seperti 3D polos.")
r("| Cerita keluar dari buku yang dibuka | Adegan awal memakai buku pop-up |\n", "")
r("| Latar berupa lapisan kertas bertumpuk, tepinya menyala | Potongan kertas 3D berlapis dengan serat, ketebalan, dan garis emas |",
  "| Latar berlapis dari dekat ke jauh | Gapura, balai, puing, lalu empat lapis gunung yang makin pudar |")
r("| Tokoh berupa siluet di depan cahaya terang | Cahaya utama dari belakang, terutama di lorong |", "| Tokoh berupa siluet di depan cahaya terang | Bulan besar di belakang tokoh sebagai cahaya utama |")
r("| Pita emas, bintang, dan gelembung melintas di depan kamera | Elemen depan yang bergerak pelan |", "| Benda kecil melintas di depan kamera | Kertas foto dan daun merah yang terbawa angin |")
cut("## 4. Konsep, cerita, dan storyboard", "## 5. Gerakan Kongming", '''## 4. Konsep, cerita, dan storyboard

**Konsep:** malam di pegunungan, di pelataran bangunan Tiongkok kuno yang sudah runtuh, di bawah bulan besar. Angin membawa kertas-kertas foto milik HOK Bandung. Konsep lentera sudah dibatalkan dan diarsipkan di `v5/arsip_lentera`.

**Cerita:** tempat ini dulu arena para juara dan sekarang sepi. Kongming datang, menangkap selembar foto yang terbang, dan masuk ke kenangan di dalamnya. Setiap kenangan membangunkan kembali bangunan itu: genteng naik ke atap, tiang berdiri, dan lampu menyala. Di akhir, reruntuhan sudah menjadi stage grand final yang penuh orang.

Lagu dan waktunya sama dengan versi 4 (98 detik), supaya potongan gambar tetap jatuh di ketukan.

| # | Waktu | Gambar | Teks |
|---|---|---|---|
| 1 | 0:00-0:03 | **Intro.** Kamera terbang rendah melewati gunung berlapis dan kabut, lalu turun ke reruntuhan di depan bulan | - |
| 2 | 0:03-0:06 | Kongming melewati gapura rusak berpapan "HOK BANDUNG", terlihat dari belakang, kertas mulai beterbangan | Ada yang belum selesai |
| 3 | 0:06-0:08 | Wajahnya dari dekat, cahaya bulan di tepi rambut, matanya mengikuti selembar kertas | - |
| 4 | 0:08-0:12 | Tangannya terangkat dan **menangkap kertas foto** | - |
| 5 | 0:12-0:15 | Kamera melewati bahunya dan masuk ke dalam foto | - |
| 6 | 0:15-0:26 | Foto KIS4 satu per satu. Kamera mundur dari foto terakhir: foto itu ada di tangannya, dan di belakangnya satu balai sudah utuh kembali | Kita pernah nonton bareng |
| 7 | 0:26-0:36 | Ia melepas kertas itu, lalu kertas-kertas berputar mengelilinginya. Foto KCT muncul di kertas yang lewat dekat kamera | Kita pernah bertanding bareng |
| 8 | 0:36-0:47 | Ia berlari kecil menaiki tangga, foto BKC 2026 terbang searah dengannya, genteng dan tiang naik ke tempatnya | Kita pernah merayakan bareng |
| 9 | 0:47-0:53 | Semua kertas menempel di dinding balai menjadi satu foto besar, lalu dinding itu terbuka seperti pintu | Sekarang, giliran Jakarta |
| 10 | 0:53-0:59 | **Arena.** Di balik pintu: Tennis Indoor Senayan malam hari, orang berdatangan, foto ikut terbang masuk | Tennis Indoor Senayan |
| 11 | 0:59-1:03 | Lorong 16 panji kain yang tertiup angin, tiap panji menyala saat dilewati | 16 tim |
| 12 | 1:03-1:12 | Piala dari dekat, cahaya stage bergerak di permukaan emasnya | 1.000.000 USD, lalu Satu piala |
| 13 | 1:12-1:20 | **Stage dan penonton.** Kamera terbang dari tengah penonton ke stage KIC, Kongming berdiri memandang piala | Ours to take |
| 14 | 1:20-1:38 | **Ending.** Kertas foto berjatuhan di stage. Satu lembar mendekat ke kamera, terbalik, dan di baliknya tertulis ajakan nonton | Grand Final KIC 2026, Minggu 10 Januari 2027, Tennis Indoor Senayan |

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

''')
r("jari terbuka sebelum menyentuh peti, lalu menggenggam. Siku dan bahu ikut bergerak.", "jari terbuka sebelum menangkap kertas, lalu menjepitnya. Siku dan bahu ikut bergerak.")
r("badan condong saat meraih.", "langkah melambat sebelum menangkap.")
r("tidak menembus badan atau peti.", "tidak menembus badan atau kertas.")
cut("1. **Bahan:** serat kertas", "4. **Kamera:**", '''1. **Bahan:** tekstur batu, genteng, dan plester asli yang warnanya diseragamkan seperti lukisan. Tidak ada plastik mengilap.
2. **Kongming:** kulit lembut, kilau logam diturunkan, garis cahaya bulan di tepi badan.
3. **Cahaya:** bulan dari belakang, sisa api jingga kecil di dalam bangunan, kabut hanya di pelataran.
''')
r("serat kertas halus, pendar di bagian terang,", "pendar di bulan dan api, butiran film halus,")
r("lentera di atas awan kertas dengan tokoh pengganti | 1 gambar jadi dan video 5 detik", "menangkap kertas foto di reruntuhan, dengan tokoh pengganti | Video 7 detik `out/contoh-v5-tangkap-foto.mp4`")
r("| 2 | Dunia kertas lain: awan pembuka, peti, kota, stage | Gambar tiap adegan | Tidak |", "| 2 | Intro, bangunan yang pulih, arena, stage dengan penonton, ending | Gambar tiap adegan | Tidak |")
r("jalan, berhenti, buka peti, menoleh |", "jalan, menangkap kertas, menoleh, menaiki tangga |")
r("Dunia, benda, dan cerita berbeda: lentera dan awan megamendung, bukan buku, laut, atau lorong lingkaran |", "Dunia dan cerita berbeda: reruntuhan malam dan kertas foto, bukan buku, laut, atau lorong lingkaran |")
r("- Logo HOK Bandung pindah ke lentera utama dan panji, bukan di baju Kongming, supaya bajunya tetap sama persis.", "- Nama HOK Bandung ada di papan gapura dan logonya di panji, bukan di baju Kongming, supaya bajunya tetap sama persis.\n- Peti dari versi 4 tidak dipakai lagi. Perannya diganti kertas foto yang ditangkap.")
r("Kongming dipakai di adegan 2 sampai 9 dan 13. Sebagian besar di lorong ia membelakangi cahaya, sesuai gaya referensi.", "Kongming dipakai di adegan 2 sampai 9 dan 13.")
i = s.index("Render penuh direncanakan di GPU G4")
j = s.index("\n", i)
s = s[:i] + "Render penuh direncanakan di GPU G4 Google Colab (`v5/colab`). Laptop sudah tersambung, tetapi permintaan G4 pertama ditolak Colab 7 kali, jadi kecepatannya belum terukur. Kalau G4 tetap tidak tersedia, pilihannya GPU Colab lain atau render di laptop." + s[j:]
open(p, "w", encoding="utf8").write(s)
print("ok", [w for w in ("lentera", "megamendung", "buku", "peti") if w in s.lower()])
