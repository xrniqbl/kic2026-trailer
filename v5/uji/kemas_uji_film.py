"""Tugas uji film: gambar tunggal tiap adegan (EEVEE) dan rangkaian Garuda (Cycles). Pakai: python kemas_uji_film.py <nama> <adegan:frame,frame ...> [garuda:j,j,...]"""
import json
import sys

R = "C:/Users/Iqbal/Documents/kic2026-trailer/"
nama, A, G = sys.argv[1], {}, ""
for x in sys.argv[2:]:
    n, f = x.split(":")
    if n == "garuda":
        G = f
    else:
        A[n] = [int(q) for q in f.split(",")]
SK = {"kenangan0": ("kenangan", "", "0"), "kenangan1": ("kenangan", "", "1"), "kenangan2": ("kenangan", "", "2"), "hadiah": ("piala", "", "hadiah"), "piala": ("piala", "", "piala"), "kotak": ("kotak", "/content/kirim/v5/altar.blend", "")}
S = ["mkdir -p /content/UJI /content/kirim".replace("UJI", nama), f"cd /content/{nama}",
     "[ -f /content/skrip_baru.zip ] && python3 -c \"import zipfile; zipfile.ZipFile('/content/skrip_baru.zip').extractall('/content/kirim')\"",
     "export FILM60=1 FASE=1 SUDAH=/dev/null SAMPEL_GARUDA=${SAMPEL_GARUDA:-96}", "B=/content/blender/blender", "gambar() { [ -f \"$1\" ] && cp \"$1\" \"$2\"; }"]
no, daftar, B = 1000, [], []
if G:
    B.append(f"PILIH_GARUDA={G} $B -b /content/garuda.blend --python /content/kirim/v5/scripts/garuda_film.py -- /content/kirim /content/{nama}/garuda 1920 96 1 0 576 > garuda.log 2>&1")
    for j in G.split(","):
        daftar.append((f"garuda/{int(j):05d}.jpg", f"9{int(j) // 10:03d}", "garuda", int(j)))
for n, F in A.items():
    s, b, e = SK.get(n, (n, "", ""))
    L = []
    for f in F:
        assert f % 2 == 0, "frame genap saja"
        L.append(f"$B --gpu-backend vulkan -b {b} --python /content/kirim/v5/scripts/{s}.py -- /content/kirim /content/{nama}/{n} 1920 32 1 {e} {f} {f + 1} >> {n}.log 2>&1")
        daftar.append((f"{n}/{f * 5 // 2:05d}.jpg", f"{no}", n, f))
        no += 1
    B.append("; ".join(L))
for i, x in enumerate(B):                                    # paling banyak empat proses Blender sekaligus
    S += [f"cat > kerja{i:02d}.sh <<'AKHIR'", "B=/content/blender/blender", *x.split("; "), "AKHIR"]
S.append("ls kerja*.sh | xargs -P 4 -I{} bash {}")
S += [f"python3 -c \"from PIL import Image; Image.open('{a}').save('{b}.png')\" || echo TIDAK JADI {n} {f}" for a, b, n, f in daftar]
S += ["grep -h 'GAMBAR' garuda.log | tail -20", "grep -lE 'Error|Traceback' *.log | while read x; do echo \"== $x\"; grep -A3 -E 'Error|Traceback' $x | tail -8; done", "nvidia-smi --query-gpu=name,memory.used --format=csv,noheader", "true"]
json.dump({"nama": nama, "kirim": {"v5/colab/skrip_baru.zip": "/content/skrip_baru.zip", **({"KIC2026_FINAL_HANDOFF/13_Film_Final/Garuda-Film-60fps.blend": "/content/garuda.blend"} if G else {})},
           "perintah": "\n".join(S), "ambil": [f"/content/{nama}/*.png"], "batas": 5400}, open(R + f"v5/uji/tugas/{nama}.json", "w", encoding="utf8"), indent=1)
json.dump({b: [n, f] for a, b, n, f in daftar}, open(R + f"v5/uji/tugas/{nama}_isi.json", "w", encoding="utf8"))
import os, zipfile
with zipfile.ZipFile(R + "v5/colab/skrip_baru.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for d in ("v5/scripts", "v3/scripts", "blender"):
        for f in sorted(os.listdir(R + d)):
            if f.endswith(".py"):
                z.write(f"{R}{d}/{f}", f"{d}/{f}")
print("SIAP", nama, len(daftar), "gambar")
