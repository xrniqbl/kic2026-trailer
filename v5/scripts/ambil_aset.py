"""Unduh langit, batu, dan tanaman hasil foto dari Poly Haven (CC0) serta peta bulan NASA. Tiap aset masuk foldernya sendiri dan ukurannya dicek.

Pakai dari folder proyek: python -I v5/scripts/ambil_aset.py
"""
import hashlib
import json
import os
import urllib.request

UA = {"User-Agent": "HOKBandungTrailer/1.0 (hokbandung.id)"}
D = "v5/dl/nyata"
HDRI = {"qwantani_moonrise_puresky": "4k", "qwantani_night_puresky": "4k", "kloppenheim_07_puresky": "4k", "shanghai_bund": "2k"}
MODEL = {"mountainside": "2k", "namaqualand_cliff_02": "2k", "rock_face_01": "2k", "rock_face_02": "2k", "namaqualand_boulders_01": "1k", "rock_moss_set_02": "1k",
         "shrub_04": "1k", "weed_plant_02": "1k", "dry_branches_medium_01": "1k", "namaqualand_stones_01": "1k"}
TEKSTUR = {"asphalt_02": "2k", "mossy_cobblestone": "2k", "concrete_pavers_03": "2k"}
BULAN = "https://svs.gsfc.nasa.gov/vis/a000000/a004700/a004720/lroc_color_2k.jpg"


def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read()


def simpan(f, info):
    if os.path.exists(f) and os.path.getsize(f) == info["size"]:
        return 0
    d = get(info["url"])
    if hashlib.md5(d).hexdigest() != info["md5"]:
        raise SystemExit("RUSAK " + f)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, "wb").write(d)
    return len(d)


def aman(akar, rel):
    """Jalur dari API tidak boleh keluar dari folder asetnya."""
    p = os.path.normpath(os.path.join(akar, rel))
    if not p.startswith(os.path.normpath(akar) + os.sep):
        raise SystemExit("JALUR ANEH " + rel)
    return p


total = 0
for n, r in HDRI.items():
    x = json.loads(get(f"https://api.polyhaven.com/files/{n}"))["hdri"][r]["hdr"]
    k = simpan(aman(f"{D}/{n}", f"{n}.hdr"), x)
    total += k
    print("LANGIT", n, r, round(x["size"] / 1e6, 1), "MB", flush=True)
for n, r in MODEL.items():
    q = json.loads(get(f"https://api.polyhaven.com/files/{n}"))["blend"]
    x = q[r if r in q else sorted(q)[0]]["blend"]
    total += simpan(aman(f"{D}/{n}", f"{n}.blend"), x)
    for rel, y in x.get("include", {}).items():
        total += simpan(aman(f"{D}/{n}", rel), y)
    print("MODEL", n, len(x.get("include", {})), "tekstur", flush=True)
for n, r in TEKSTUR.items():
    q = json.loads(get(f"https://api.polyhaven.com/files/{n}"))
    for out, key in (("diff", "Diffuse"), ("nor", "nor_gl"), ("rough", "Rough")):
        if key in q:
            total += simpan(aman(f"{D}/{n}", f"{out}.jpg"), q[key][r]["jpg"])
        else:
            print("  tidak ada", n, key, list(q))
    print("TEKSTUR", n, flush=True)
f = f"{D}/bulan/bulan.jpg"
if not os.path.exists(f):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, "wb").write(get(BULAN))
print("SELESAI", round(total / 1e6), "MB")
