"""Unduh data peta Jakarta (OpenStreetMap, lisensi ODbL) untuk scene Garuda: gedung, jalan, air, taman. Pakai dari folder proyek."""
import json
import os
import time
import urllib.parse
import urllib.request

D = "v5/dl/jakarta/"
KOTAK = "-6.238,106.782,-6.166,106.842"          # Senayan sampai Monas
DEKAT = "-6.226,106.792,-6.206,106.812"          # sekitar GBK, semua gedung
TANYA = {
    "tinggi": f'(way["building"]["height"]({KOTAK});way["building"]["building:levels"]({KOTAK});relation["building"]["building:levels"]({KOTAK}););out tags geom;',
    "senayan": f'(way["building"]({DEKAT});relation["building"]({DEKAT});way["leisure"~"stadium|pitch|track|sports_centre"]({DEKAT}););out tags geom;',
    "jalan": f'way["highway"~"^(motorway|trunk|primary|secondary|tertiary)"]({KOTAK});out tags geom;',
    "alam": f'(way["leisure"~"park|garden|golf_course"]({KOTAK});way["natural"="water"]({KOTAK});way["waterway"~"river|canal"]({KOTAK}););out tags geom;',
    "nama": f'nwr["name"~"Tennis Indoor|Tenis Indoor|Gelora Bung Karno|Monumen Nasional|Monas"]({KOTAK});out tags center;',
}
for n, q in TANYA.items():
    if os.path.exists(D + n + ".json"):
        continue
    for server in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter") * 2:
        try:
            r = urllib.request.Request(server, urllib.parse.urlencode({"data": "[out:json][timeout:150];" + q}).encode(), {"User-Agent": "kic2026-trailer/1.0 (peta untuk animasi)"})
            j = json.loads(urllib.request.urlopen(r, timeout=170).read())
            json.dump(j, open(D + n + ".json", "w", encoding="utf8"))
            print("ADA", n, len(j["elements"]), flush=True)
            break
        except Exception as e:
            print("ulang", n, server.split("/")[2], str(e)[:90], flush=True)
            time.sleep(12)
j = json.load(open(D + "nama.json", encoding="utf8"))
for e in j["elements"][:30]:
    c = e.get("center", e)
    print(e["type"], e["tags"].get("name"), round(c.get("lat", 0), 5), round(c.get("lon", 0), 5), e["tags"].get("building"), e["tags"].get("height"))
