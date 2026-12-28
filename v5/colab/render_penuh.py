"""Di mesin Colab: satukan potongan paket, buktikan GPU dipakai, lalu render adegan. Mode lewat variabel MODE = uji | penuh."""
import glob
import hashlib
import json
import os
import subprocess
import threading
import time
import zipfile

W, MODE = "/content/kirim", os.environ.get("MODE", "uji")
SCENES = [("tangkap", W + "/tokoh.blend", 168, 90), ("intro", W + "/tokoh.blend", 84, 40), ("panggung", "", 180, 20)]

if not os.path.exists(W + "/tokoh.blend"):
    info = json.load(open("/content/potongan/daftar.json"))
    h = hashlib.sha256()
    with open("/content/kirim.zip", "wb") as z:
        for n in info["potongan"]:
            d = open("/content/potongan/" + n, "rb").read()
            h.update(d)
            z.write(d)
    if h.hexdigest() != info["sha256"]:
        raise SystemExit("PAKET RUSAK")
    zipfile.ZipFile("/content/kirim.zip").extractall(W)
    print("PAKET UTUH", flush=True)

gpu = {"kini": 0, "puncak": 0}


def watch():
    while True:
        o = subprocess.run("nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits", shell=True, capture_output=True, text=True).stdout.strip()
        gpu["kini"] = int(o or 0)
        gpu["puncak"] = max(gpu["puncak"], gpu["kini"])
        time.sleep(1)


threading.Thread(target=watch, daemon=True).start()
print(subprocess.run("nvidia-smi --query-gpu=name --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip(), "| mode", MODE, flush=True)
bad = 0
for name, blend, n, test in SCENES:
    if os.environ.get("ADEGAN") and name not in os.environ["ADEGAN"].split(","):
        continue
    out = f"/content/{MODE}/{name}"
    rng = f"40 {test} {test + 41}" if MODE == "uji" else f"1 0 {n}"
    want = 2 if MODE == "uji" else n
    gpu["puncak"], t = 0, time.time()
    log = open(f"/content/{MODE}_{name}.log", "w")
    p = subprocess.Popen(f"/content/blender/blender -b {blend} --python {W}/v5/scripts/{name}.py -- {W} {out} 1920 {os.environ.get('SAMPEL', '96')} {rng}",
                         shell=True, stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "MESIN": "cycles", "WAJIB_GPU": "1"})
    k = 0
    while p.poll() is None:
        time.sleep(1)
        k += 1
        if k % 20 == 0:
            print(name, len(glob.glob(out + "/*.jpg")), "/", want, "| GPU", gpu["kini"], "%", round(time.time() - t), "dtk", flush=True)
    got = len(glob.glob(out + "/*.jpg"))
    keep = [l.strip()[:200] for l in open(f"/content/{MODE}_{name}.log", errors="ignore") if any(w in l for w in ("CYCLES", "DONE", "Error", "Traceback", "TERDETEKSI")) and "Deprecat" not in l]
    print("==", name, got, "/", want, "gambar |", round(time.time() - t), "dtk | puncak GPU", gpu["puncak"], "%", keep[-4:], flush=True)
    bad += got != want
    subprocess.run(f"cd /content/{MODE} && rm -f ../{MODE}_{name}.zip && zip -q -0 -r ../{MODE}_{name}.zip {name}", shell=True)
print("HASIL", MODE, "LENGKAP" if not bad else "KURANG", flush=True)
