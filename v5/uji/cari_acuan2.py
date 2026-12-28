"""Cari foto acuan bangunan di Wikimedia Commons (untuk dilihat sebagai acuan bentuk, tidak dipakai di film)."""
import json, os, re, urllib.parse, urllib.request
A = {"User-Agent": "kic2026-trailer/1.0 (acuan bentuk bangunan)"}
def api(**k):
    import time
    for _ in range(6):
        j = api1(**k)
        if 'error' not in j:
            return j
        time.sleep(6)
    print('pencarian sibuk')
    return {}
def api1(**k):
    u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(format="json", action="query", **k))
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=A), timeout=40).read())
for nama, cari, n in (("tl", "Tennis Indoor Stadium Jakarta exterior", 8), ("tg", "Gelora Bung Karno Sports Complex aerial", 8), ("monas", "Monas National Monument Jakarta", 8), ("scbd", "Sudirman Central Business District skyline", 6)):
    j = api(generator="search", gsrsearch=cari, gsrnamespace=6, gsrlimit=n, prop="imageinfo", iiprop="url|extmetadata", iiurlwidth=900)
    for i, p in enumerate(sorted(j.get("query", {}).get("pages", {}).values(), key=lambda p: p["index"])):
        q = p["imageinfo"][0]
        if not re.search(r"\.(jpe?g|png)$", p["title"], re.I):
            continue
        f = f"v5/ref/bangunan/{nama}_{i}.jpg"
        try:
            open(f, "wb").write(urllib.request.urlopen(urllib.request.Request(q["thumburl"], headers=A), timeout=40).read())
            print(f, "|", p["title"][5:90], "|", q["extmetadata"].get("LicenseShortName", {}).get("value"))
        except Exception as e:
            print("gagal", p["title"], str(e)[:60])
