"""Unduh tekstur PBR 4K (CC0, Poly Haven) untuk Monas, Tennis Indoor, dan jalan. Pakai dari folder proyek."""
import json, os, urllib.request
A = {"User-Agent": "kic2026-trailer/1.0"}
ambil = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=A), timeout=120).read()
for n in ("marble_01", "brushed_concrete", "square_brick_paving", "asphalt_02"):
    j = json.loads(ambil("https://api.polyhaven.com/files/" + n))
    for k, s in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
        f = f"v5/dl/v5l/{n}_{s}_4k.jpg"
        if not os.path.exists(f):
            open(f, "wb").write(ambil(j[k]["4k"]["jpg"]["url"]))
        print(f, round(os.path.getsize(f) / 1e6, 1), "MB", flush=True)
