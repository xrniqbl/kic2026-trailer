"""Kumpulkan hanya file yang dipakai film versi 5 ke satu folder edit. File asli disalin, tidak dipindah.

Pakai dari folder proyek: python v5/scripts/kumpulkan.py <folder_tujuan>
"""
import ast
import glob
import os
import shutil
import sys
import zipfile

T = os.path.join(sys.argv[1], "proyek")
F = set()
for z in ("v5/colab/kirim.zip", "v5/colab/hero.zip"):          # isi paket yang dirender sekarang
    F |= {n for n in zipfile.ZipFile(z).namelist() if not n.endswith((".py", "/")) and n != "tokoh.blend"}
M = {}
for d in ("v5/scripts", "v3/scripts", "blender"):
    for f in glob.glob(d + "/*.py"):
        M.setdefault(os.path.basename(f)[:-3], f.replace("\\", "/"))
antre = ["intro", "kotak", "kenangan", "tangkap", "dinding", "arena", "lorong", "piala", "panggung", "akhir", "film5", "simpan_scene",      # adegan dan penggabung
         "gerak", "musashi", "orang", "jalan", "gambar_panji", "kartu", "baju", "baju_4b", "altar", "musik", "ambil_aset", "ambil_gunung"]          # pembuat hero, orang, panji
S = set()
while antre:
    n = antre.pop()
    if n in S or n not in M:
        continue
    S.add(n)
    for x in ast.walk(ast.parse(open(M[n], encoding="utf8").read())):
        antre += [a.name.split(".")[0] for a in x.names] if isinstance(x, ast.Import) else [x.module.split(".")[0]] if isinstance(x, ast.ImportFrom) and x.module else []
F |= {M[n] for n in S}
for p in ("v3/dl/polyhaven/pine_tree_01/*", "v3/dl/polyhaven/pine_tree_01/textures/*", "v5/model/musashi_isi/*", "v5/aset/tim/*", "v5/aset/baju/*", "v5/riset/logo/*.webp", "v5/riset/logo/resmi/*", "v5/dl/mocap_jalan/*.bvh", "v3/dl/mocap/*.bvh", "v3/dl/mocap2/77_02.bvh", "renders/trophy/0104.png", "audio/song_long.wav", "audio/intro_sendiri.wav", "v5/hasil/langkah.json"):
    F |= {f.replace("\\", "/") for f in glob.glob(p) if os.path.isfile(f)}
hilang = [f for f in F if not os.path.isfile(f)]
b = 0
for f in sorted(F - set(hilang)):
    t = os.path.join(T, f)
    os.makedirs(os.path.dirname(t), exist_ok=True)
    shutil.copy2(f, t)
    b += os.path.getsize(f)
print("KUMPUL", len(F) - len(hilang), "file", round(b / 1e6), "MB | skrip", len(S), "| tidak ditemukan", hilang)
