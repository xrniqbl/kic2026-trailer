"""Perbarui petunjuk folder edit untuk versi 5c lalu buat ulang zipnya. Zip lama baru diganti setelah zip baru lolos uji."""
import os
import shutil
import zipfile

T = "C:/Users/Iqbal/Documents/KIC2026-v5-edit"
p = T + "/BACA-DULU.txt"
s = open(p, encoding="utf8").read()
if "VERSI 5C" not in s:
    for a, b in (("  Tennis Indoor Senayan     05_arena.blend             0:53 - 1:05     1 - 288\n",
                  "  Dinding foto kenangan     04b_dinding_foto.blend     0:53 - 0:59     10 - 153\n  Tennis Indoor Senayan     05_arena.blend             0:59 - 1:11     1 - 288\n"),
                 ("1:05 - 1:09     1 - 108", "1:11 - 1:15     1 - 108"), ("1:09 - 1:14     1 - 108", "1:15 - 1:20     1 - 108"), ("1:14 - 1:18     1 - 108", "1:20 - 1:24     1 - 108"),
                 ("1:18 - 1:26     1 - 180", "1:24 - 1:32     1 - 180"), ("1:26 - 1:44     1 - 436", "1:32 - 1:50     1 - 436"), ("film_v5b.wav", "film_v5c.wav"), ("VERSI 5B -", "VERSI 5C -")):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    open(p, "w", encoding="utf8", newline="\r\n").write(s)
if os.path.exists(T + "/proyek/audio/film_v5b.wav"):          # salinan audio versi lama; aslinya tetap ada di folder proyek utama
    os.remove(T + "/proyek/audio/film_v5b.wav")
for d in ("blender/__pycache__", "v3/scripts/__pycache__", "v5/scripts/__pycache__", "render"):
    shutil.rmtree(f"{T}/proyek/{d}", ignore_errors=True)
t, n = T + "_baru.zip", 0
with zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as q:
    for r, _, F in os.walk(T):
        for f in F:
            x = os.path.join(r, f)
            q.write(x, os.path.relpath(x, os.path.dirname(T)), zipfile.ZIP_STORED if f.lower().endswith((".jpg", ".png", ".webp", ".blend")) else None)
            n += 1
assert zipfile.ZipFile(t).testzip() is None
os.replace(t, T + ".zip")
print("ZIP", n, "file", round(os.path.getsize(T + ".zip") / 1e6), "MB")
