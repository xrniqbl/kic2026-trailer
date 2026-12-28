"""Paket uji kepala Garuda: sumber baru + skrip render close-up, dijalankan di Colab."""
import json
import os
import zipfile

R = "C:/Users/Iqbal/Documents/kic2026-trailer"
Z = R + "/v5/hasil/v5l/kepala.zip"
with zipfile.ZipFile(Z, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(R + "/v5/uji/lukis_kepala.py", "lukis_kepala.py")
    z.write(R + "/v5/cycles_v5k/garuda.py", "garuda.py")
json.dump({
    "nama": "kepala",
    "kirim": {"v5/hasil/v5l/kepala.zip": "/content/kepala.zip"},
    "perintah": ("set -e\nmkdir -p /content/kepala\ncd /content/kepala\n"
                 "python3 -c \"import zipfile; zipfile.ZipFile('/content/kepala.zip').extractall('.')\"\n"
                 "B=/content/blender45/blender\n"
                 "$B -b /content/v5l/Garuda-v5l.blend --python-exit-code 1 --python lukis_kepala.py -- /content/kepala 48"),
    "ambil": ["/content/kepala/*.png"],
    "batas": 1800,
}, open(R + "/v5/uji/tugas/kepala.json", "w", encoding="utf8"), indent=1)
print("SIAP", round(os.path.getsize(Z) / 1024), "KB")
