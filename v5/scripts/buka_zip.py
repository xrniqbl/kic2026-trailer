"""Buka zip ke folder baru yang kosong, tolak jalur yang keluar folder. Pakai: python -I buka_zip.py <zip> <folder>"""
import os, sys, zipfile
z, out = zipfile.ZipFile(sys.argv[1]), os.path.abspath(sys.argv[2])
print("uji", z.testzip())
for i in z.infolist():
    p = os.path.abspath(os.path.join(out, i.filename))
    print(i.file_size, i.filename)
    if p != out and not p.startswith(out + os.sep):
        raise SystemExit("JALUR DITOLAK " + i.filename)
if os.path.isdir(out) and os.listdir(out):
    raise SystemExit("FOLDER TIDAK KOSONG")
os.makedirs(out, exist_ok=True)
z.extractall(out)
print("terbuka")
