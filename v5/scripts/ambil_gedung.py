"""Unduh denah semua bangunan Jakarta pusat-selatan dari OpenStreetMap (ODbL), petak demi petak, lalu simpan ringkas.

Pakai dari folder proyek: python v5/scripts/ambil_gedung.py  -> v5/dl/jakarta/denah.npz
Petak yang sudah ada dilewati, jadi aman diulang.
"""
import json
import os
import time
import urllib.parse
import urllib.request

import numpy as np

D = "v5/dl/jakarta/"
S, W, N, E = -6.238, 106.782, -6.166, 106.842
BARIS, KOLOM = 6, 5
SERVER = ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter")
os.makedirs(D + "petak", exist_ok=True)


def ambil(i, j):
    f = f"{D}petak/{i}_{j}.npz"
    if os.path.exists(f):
        return True
    k = (S + (N - S) * i / BARIS, W + (E - W) * j / KOLOM, S + (N - S) * (i + 1) / BARIS, W + (E - W) * (j + 1) / KOLOM)
    q = "[out:json][timeout:150];way[\"building\"](%.5f,%.5f,%.5f,%.5f);out ids geom;" % k
    for coba in range(6):
        try:
            r = urllib.request.Request(SERVER[coba % 2], urllib.parse.urlencode({"data": q}).encode(), {"User-Agent": "kic2026-trailer/1.0 (peta untuk animasi)"})
            L = json.loads(urllib.request.urlopen(r, timeout=170).read())["elements"]
            break
        except Exception as e:
            print("ulang", i, j, str(e)[:80], flush=True)
            time.sleep(15 + 10 * coba)
    else:
        return False
    ident, awal, P = [], [0], []
    for e in L:
        g = [(p["lat"], p["lon"]) for p in e.get("geometry", []) if p]
        if len(g) > 3:
            P += g[:-1]                                  # titik terakhir sama dengan titik pertama
            ident.append(e["id"])
            awal.append(len(P))
    np.savez_compressed(f, id=np.array(ident, "i8"), awal=np.array(awal, "i4"), p=np.array(P, "f8").reshape(-1, 2))
    print("PETAK", i, j, len(ident), "bangunan", flush=True)
    time.sleep(3)
    return True


ok = [ambil(i, j) for i in range(BARIS) for j in range(KOLOM)]
if not all(ok):
    raise SystemExit(f"KURANG {ok.count(False)} petak, jalankan lagi")
lihat, ident, awal, P = set(), [], [0], []
for i in range(BARIS):
    for j in range(KOLOM):
        z = np.load(f"{D}petak/{i}_{j}.npz")
        zi, za, zp = z["id"], z["awal"], z["p"]          # dibaca sekali; berkasnya terkompres
        for k, n in enumerate(zi):
            if int(n) not in lihat:                      # bangunan di perbatasan muncul di dua petak
                lihat.add(int(n))
                P.append(zp[za[k]:za[k + 1]])
                ident.append(int(n))
                awal.append(awal[-1] + len(P[-1]))
np.savez_compressed(D + "denah.npz", id=np.array(ident, "i8"), awal=np.array(awal, "i4"), p=np.concatenate(P))
print("DENAH", len(ident), "bangunan", awal[-1], "titik")
