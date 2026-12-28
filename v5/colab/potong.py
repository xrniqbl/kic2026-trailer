"""Kemas v5/uji/kirim menjadi zip lalu potongan 4 MB dengan sidik SHA-256. Pakai dari folder proyek."""
import hashlib, json, os, shutil, zipfile
K, out, P = "v5/uji/kirim", "v5/colab/kirim.zip", "v5/colab/potongan"
if os.path.exists(out): os.remove(out)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for r, _, fs in os.walk(K):
        if "__pycache__" in r: continue
        for f in fs:
            p = os.path.join(r, f); z.write(p, os.path.relpath(p, K).replace("\\", "/"))
d = open(out, "rb").read(); shutil.rmtree(P, ignore_errors=True); os.makedirs(P)
n, names = 4 * 1024 * 1024, []
for i in range(0, len(d), n):
    names.append(f"p{i // n:03d}"); open(f"{P}/{names[-1]}", "wb").write(d[i:i + n])
json.dump(dict(sha256=hashlib.sha256(d).hexdigest(), potongan=names), open(P + "/daftar.json", "w"))
print("paket", round(len(d) / 1e6), "MB,", len(names), "potongan")
