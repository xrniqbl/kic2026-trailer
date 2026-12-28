"""Di mesin Colab: unduh tekstur 4K dan pohon (CC0, Poly Haven) langsung ke folder tekstur, supaya tidak dikirim dari laptop."""
import json
import os
import sys
import urllib.request

T = sys.argv[1]
A = {"User-Agent": "kic2026-trailer/1.0"}


def ambil(u, f):
    if os.path.exists(f) and os.path.getsize(f) > 1000:
        return
    os.makedirs(os.path.dirname(f), exist_ok=True)
    for _ in range(4):
        try:
            d = urllib.request.urlopen(urllib.request.Request(u, headers=A), timeout=120).read()
            open(f, "wb").write(d)
            return
        except OSError as e:
            print("ulang", f, str(e)[:60], flush=True)
    raise SystemExit("GAGAL UNDUH " + u)


def daftar(n):
    return json.loads(urllib.request.urlopen(urllib.request.Request("https://api.polyhaven.com/files/" + n, headers=A), timeout=60).read())


for n in ("marble_01", "brushed_concrete", "square_brick_paving", "asphalt_02"):
    j = daftar(n)
    for k, s in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
        ambil(j[k]["4k"]["jpg"]["url"], f"{T}/{n}_{s}_4k.jpg")
b = daftar("island_tree_02")["blend"]["1k"]["blend"]
ambil(b["url"], T + "/island_tree_02.blend")
for p, q in b.get("include", {}).items():
    if ".." not in p:
        ambil(q["url"], f"{T}/{p}")
print("ASET SIAP", sum(len(f) for _, _, f in os.walk(T)))
