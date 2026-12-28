"""Kemas berkas arena dan ending menjadi potongan 4 MB. Pakai dari folder proyek."""
import glob, hashlib, json, os, shutil, zipfile
P, out = "v5/colab/tambahan", "v5/colab/tambahan.zip"
F = ["v5/scripts/arena.py", "v5/scripts/akhir.py", "v5/jalan.blend", "v5/aset/aula.jpg", "v5/aset/kartu.jpg"]
F += [f.replace("\\", "/") for f in glob.glob("v3/dl/polyhaven/island_tree_02/**/*", recursive=True) if os.path.isfile(f)]
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f in F: z.write(f, f)
d = open(out, "rb").read(); shutil.rmtree(P, ignore_errors=True); os.makedirs(P)
n, names = 4 * 1024 * 1024, []
for i in range(0, len(d), n):
    names.append(f"t{i // n:03d}"); open(f"{P}/{names[-1]}", "wb").write(d[i:i + n])
json.dump(dict(sha256=hashlib.sha256(d).hexdigest(), potongan=names), open(P + "/tambahan.json", "w"))
print(round(len(d) / 1e6), "MB", len(names), "potongan")
