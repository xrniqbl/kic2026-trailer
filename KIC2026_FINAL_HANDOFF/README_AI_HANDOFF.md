# KIC 2026 TRAILER — FINAL AI HANDOFF PACKAGE

> **★ MASTER FINAL TERBARU:** Buka **`10_Garuda_Ultra_Cinema/Garuda-KIC-Ultra-Cinema.blend`** (Blender `5.3.0`, rangkaian lengkap `503` frame @ `24 fps`: Langit & Logo HOK Api Emas → Monas/SCBD Golden-Hour → Tennis Indoor Senayan + Vegetasi & VFX Film). Lihat juga [BUKA-GARUDA-TERBARU.md](BUKA-GARUDA-TERBARU.md).
>
> **PERHATIAN UNTUK AI / EDITOR SELANJUTNYA:**
> Gunakan **file-file di dalam folder ini saja**. Folder `06_Revisi_Film`, `07_Senayan_Golden`, `08_Garuda_Final`, dan `09_Garuda_Cinema_Master` merupakan riwayat revisi bertahap menuju **`10_Garuda_Ultra_Cinema`**. Jangan mengambil versi lama di luar folder ini kecuali sengaja untuk perbandingan.

---

## 1. Struktur Folder

```text
KIC2026_FINAL_HANDOFF/
├── BUKA-GARUDA-TERBARU.md                      <- Pintasan cepat ke semua master terbaru (10 & 11)
├── README_AI_HANDOFF.md                        <- Panduan lengkap ini
├── 11_Arena_dan_Stage_Cinema/                  <- ★ MASTER ARENA MASUK & DALAM STAGE KIC (Cycles Cinema)
│   ├── Arena-Entrance-Cinema.blend             <- Pengunjung masuk Tennis Indoor Senayan (fasad metalik, beam, plaza basah)
│   ├── Stage-KIC-Cinema.blend                  <- Dalam stage sesuai foto Super Spark Day + Garuda terbang + NURBS wing trails
│   ├── build_arena_cinema.py                   <- Builder non-destruktif Arena
│   ├── build_stage_cinema.py                   <- Builder non-destruktif Stage + Garuda
│   ├── make_stage_comparisons.py               <- Generator perbandingan true-sRGB (Pillow)
│   ├── Perbandingan-Arena-dan-Stage.png        <- Gabungan 3 adegan (Arena + Stage Wide + Stage Garuda)
│   ├── Banding-Arena-Masuk.png
│   ├── Banding-Stage-Wide.png
│   └── Banding-Stage-Garuda.png
├── 10_Garuda_Ultra_Cinema/                     <- ★ MASTER RANGKAIAN LUAR (Logo HOK api, ekor 28 tulang, tekstur/vegetasi, VFX, grade)
│   ├── Garuda-KIC-Ultra-Cinema.blend           <- Scene final 503 frame (Blender 5.3.0)
│   ├── ultra_cinema_upgrade.py                 <- Script upgrade idempotent di atas 09_Garuda_Cinema_Master
│   ├── make_comparisons.py                     <- Generator perbandingan true-sRGB (Pillow)
│   ├── Perbandingan-Semua-Scene.png            <- Gabungan 4 adegan (08 vs 10)
│   ├── Banding-01-Langit.png                   <- Perbandingan Scene 1: Langit & Logo HOK (f32)
│   ├── Banding-02-Monas-Kota.png               <- Perbandingan Scene 2: Monas & SCBD Golden Hour (f250)
│   ├── Banding-03-Senayan.png                  <- Perbandingan Scene 3: Tennis Indoor Senayan (f440)
│   └── Banding-04-Potret-Garuda.png            <- Perbandingan Scene 4: Close-up Garuda (f440)
├── 09_Garuda_Cinema_Master/                    <- Sumber langsung untuk 10 (SCBD Golden-Hour glass, paruh/bulu/kornea)
├── 08_Garuda_Final/                            <- Sumber langsung untuk 09 (Garuda-KIC-Final.blend + logo + efek.py)
├── 07_Senayan_Golden/                          <- Arsip revisi golden hour Senayan
├── 06_Revisi_Film/                             <- Arsip revisi film sebelumnya
├── 01_Blender_Scene/
│   ├── Garuda-Jakarta-Detail.blend             <- Edisi Detail (Blender 4.3.2, 6 scene: Terbang/Sayap/Dekat/Kota/Gerak/Monas)
│   └── Garuda-blue-hour-v3-merged.blend        <- Arsip Blue Hour / malam (Blender 5.3.0)
├── 02_Scripts/
│   ├── kic_blue_hour_lookdev.py                <- Script LookDev Blue Hour/SCBD/Compositor (Blender 4.x & 5.x)
│   ├── export_to_ue5.py                        <- Script export FBX modular dari Blender ke UE5
│   ├── ue5_setup_blue_hour.py                  <- Script auto-import & setup Blue Hour di UE5 (siap unreal-mcp)
│   └── garuda_source_updates/                  <- 9 file pembaruan terbaru dari Garuda-Jakarta-Detail.zip + dependensi
│       ├── GARUDA.md
│       ├── scripts/
│       │   ├── garuda.py
│       │   ├── cahaya_garuda.py
│       │   └── kota_senja.py                   <- Generator Jakarta senja prosedural (menara, fasad, Monas, jalan, taman)
│       ├── cycles_v5k/
│       │   └── garuda.py
│       ├── uji/
│       │   ├── potret_senja.py
│       │   ├── ukur_mata_baru.py
│       │   ├── rakit_senja.py                  <- Builder 6 scene Garuda-Jakarta-Detail.blend
│       │   └── cek_senja.py                    <- Validator scene senja
│       └── dependensi/
│           └── jakarta.py                      <- Dependensi kelas Simpul untuk kota_senja.py
├── 03_UE5_Export/                              <- Paket FBX ringan siap import ke Unreal Engine 5 (~21.75 MB)
│   ├── Garuda_Hero_Anim.fbx                    <- Skeletal Garuda + rig 206 tulang + animasi frame 1-503
│   ├── Tennis_Indoor_Senayan.fbx               <- Stadion Tennis Indoor Senayan + papan nama + plaza
│   ├── Monas_Landmark.fbx                      <- Monas + lidah api emas (dari scene v3)
│   ├── SCBD_Skyline.fbx                        <- 508 gedung SCBD + bevel + detail atap + traffic trails
│   └── Cameras_Anim.fbx                        <- 4 kamera animasi (Shot Awan, Shot Kota, Shot Stadion, FPV 35mm)
├── 04_Previews_Terbaru/
│   ├── Garuda_Jakarta_Detail/                  <- Render kualitas tinggi dari Garuda-Jakarta-Detail.blend
│   │   ├── Perbandingan-Monas-Jakarta.jpg      <- Sebelum vs Sesudah (87 mm & 48 mm)
│   │   ├── Terbang.png                         <- Garuda terbang di atas Monas & Jakarta senja
│   │   ├── Kota.png                            <- Panorama kota Jakarta & Monas ultra-detail
│   │   ├── Monas.png                           <- Tugu Monas lengkap (pelataran s/d api emas)
│   │   └── Api-Monas.png                       <- Close-up lidah api emas Monas (430 mm)
│   ├── preview_merged_v3_f440.png              <- Preview Tennis Indoor Senayan + Garuda (Blue Hour v3)
│   └── preview_merged_v3_kota_f250.png         <- Preview Shot Kota (Blue Hour v3, sebelum fix batas kotak awan)
└── 05_Naskah_Referensi/
    ├── NASKAH.md                               <- Naskah trailer KIC 2026
    ├── BACA-DULU-Garuda-Jakarta-Detail.txt     <- Catatan asli paket Garuda-Jakarta-Detail.zip
    └── BACA-DULU-Malam.txt                     <- Catatan asli paket Tennis-Terbang-Malam
```

---

## 2. Dua File `.blend` Pelengkap (Bukan Duplikat!)

### A. `01_Blender_Scene/Garuda-Jakarta-Detail.blend` ★ (Rekomendasi Utama untuk Garuda, Monas & Jakarta Senja)
- **Versi Blender:** **`4.3.2`** *(kompatibel langsung dengan Blender 4.2–4.5 di Google Colab maupun Blender 5.x)*.
- **Isi 6 Scene (sudah lengkap geometri, lampu, material):**
  - `01 | Terbang` — Garuda melintasi panorama kota Jakarta senja & Monas
  - `02 | Sayap` — Garuda merentangkan sayap
  - `03 | Dekat` — Close-up kornea emas (`sifat`), paruh, dan serabut bulu kepala
  - `04 | Kota` — Panorama kota Jakarta prosedural + gerak kamera **96 frame**
  - `05 | Gerak` — Rig animasi Garuda **206 tulang**, **324 frame @ 24 fps** (dibuka di frame `237`)
  - `06 | Monas` — Lensa `87 mm`, Monas ultra-detail dari pelataran berpagar, pepohonan taman, jalan ramai lalu lintas hingga lidah api emas beralur
- **Dibangun dari:** `02_Scripts/garuda_source_updates/scripts/kota_senja.py` + `garuda.py` + `uji/rakit_senja.py` (cek via `uji/cek_senja.py`).

### B. `01_Blender_Scene/Garuda-blue-hour-v3-merged.blend` (Pelengkap Adegan Tennis Indoor Senayan)
- **Versi Blender:** **`5.3.0`** *(jangan dibuka langsung di Blender 4.x lama; pakai `02_Scripts/kic_blue_hour_lookdev.py` bila perlu rebuild di Blender 4.x)*.
- **Gunakan file ini untuk:** adegan **Tennis Indoor Senayan** + **508 gedung `SCBD_Buildings`** (4 varian shader curtain-wall prosedural, bevel, parapet dari polygon atap asli, 34 antena puncak, 80 strip traffic trail) + **Garuda terbaru (`261.066` vertex / `206` tulang)** + **flight path `1–503` frame** (`Shot Awan`, `Shot Kota`, `Shot Stadion`, `FPV 35mm`) + fix awan `PRINCIPLED_VOLUME` (`Density * 0.35`).
- **Catatan ekspor USD Blender 5.3:** jangan ekspor `Garuda` ke `.usd` di Blender 5.3.0 (`usd_writer_armature.cc:171` crash pada `261k` vertex); gunakan **`03_UE5_Export/Garuda_Hero_Anim.fbx`**.

---

## 3. Cara Lanjut Editing / Render

### A. Render Cepat & Kualitas Film di Google Colab GPU (Blender Cycles)
1. **Adegan Garuda / Monas / Jakarta Senja:** upload `01_Blender_Scene/Garuda-Jakarta-Detail.blend` langsung ke Colab GPU (**T4 / L4 / A100**) dengan **Blender 4.3.2** (100% plug-and-play!).
2. **Adegan Tennis Indoor Senayan (Blue Hour):** upload `01_Blender_Scene/Garuda-blue-hour-v3-merged.blend` dengan **Blender 5.3**, aktifkan `CUDA`/`OPTIX`, render `1920×1080`, `128–256` samples + OIDN + `AgX`.

### B. Lanjut di Unreal Engine 5 (PC Ber-GPU RTX / Cloud Windows GPU)
*(PC lokal ini hanya tersisa `C:\` ~22.7 GB & GPU AMD Radeon terintegrasi 512 MB VRAM, sehingga UE5 tidak diinstal lokal.)*
1. Pindahkan `03_UE5_Export/` dan `02_Scripts/ue5_setup_blue_hour.py` ke mesin RTX / Cloud GPU (Paperspace / RunPod / Shadow).
2. Di UE 5.4 / 5.5+, aktifkan **Python Editor Script Plugin** + **Enable Remote Execution**, sesuaikan `EXPORT_DIR` di `ue5_setup_blue_hour.py`, lalu jalankan script di Editor atau via Antigravity MCP **`unreal-mcp`**.

### C. Membangun Ulang `Garuda-Jakarta-Detail.blend` dari Script (Opsional)
1. Salin `02_Scripts/garuda_source_updates/dependensi/jakarta.py` ke `v5/scripts/jakarta.py` (di repo utama `kic2026-trailer` file tersebut sudah tersedia).
2. Ikuti perintah di `02_Scripts/garuda_source_updates/GARUDA.md` (`potret_senja.py`, `rakit_senja.py`, `cek_senja.py`).
