"""Perintah pendek di mesin Colab: AKSI=mulai menjalankan final_kerja.py terpisah dari sambungan; AKSI=status mencetak kemajuan."""
import glob
import json
import os
import subprocess

aksi, fase = os.environ["AKSI"], os.environ.get("FASE", "1")
if aksi == "mulai":
    if subprocess.run("pgrep -f '[f]inal_kerja.py'", shell=True, capture_output=True).stdout.strip():
        print("SUDAH BERJALAN")
    else:
        for f in (f"/content/selesai_{fase}.txt",):
            if os.path.exists(f):
                os.remove(f)
        if fase != "1":                              # paket unduhan fase lama tidak boleh menimpa gambar perbaikan
            for z in glob.glob("/content/unduh/*.zip"):
                if os.path.basename(z).startswith("b1_"):
                    os.remove(z)
        n = 0
        for x in open("/content/buang.txt").read().split() if os.path.exists("/content/buang.txt") else []:
            f = "/content/final/" + x
            if ".." not in x and os.path.exists(f):
                os.remove(f)
                n += 1
        if os.path.exists("/content/buang.txt"):
            os.remove("/content/buang.txt")
        if os.path.exists("/content/perbaikan.zip"):
            import zipfile
            zipfile.ZipFile("/content/perbaikan.zip").extractall("/content/kirim")
            os.remove("/content/perbaikan.zip")
        print("gambar lama dibuang", n)
        env = {**os.environ, "SAMPEL": os.environ.get("SAMPEL", "32"), "BAGIAN": os.environ.get("BAGIAN", "").replace("+", " ")}
        subprocess.Popen(["python3", "/content/potongan/final_kerja.py", fase], stdout=open("/content/kerja.log", "a"), stderr=subprocess.STDOUT, start_new_session=True, env=env)
        print("DIMULAI fase", fase)
else:
    J = {os.path.basename(d): len(glob.glob(d + "/*.jpg")) for d in sorted(glob.glob("/content/final/*"))}
    hidup = bool(subprocess.run("pgrep -f '[f]inal_kerja.py'", shell=True, capture_output=True).stdout.strip())
    gpu = subprocess.run("nvidia-smi --query-gpu=name,utilization.gpu,memory.used --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip()
    Z = {os.path.basename(z): os.path.getsize(z) for z in sorted(glob.glob("/content/unduh/*.zip"))}
    catatan = open("/content/kerja.log").read().splitlines()[-6:] if os.path.exists("/content/kerja.log") else []
    print("STATUS " + json.dumps(dict(jumlah=J, total=sum(J.values()), hidup=hidup, gpu=gpu, zip=Z, selesai=os.path.exists(f"/content/selesai_{fase}.txt"), catatan=catatan)))
