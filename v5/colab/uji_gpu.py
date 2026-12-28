"""Di mesin Colab: buka paket, render satu frame tiap adegan ukuran penuh, catat waktu dan pemakaian GPU."""
import glob, os, subprocess, threading, time, zipfile
W = "/content/kirim"
if not os.path.exists(W + "/tokoh.blend"):
    zipfile.ZipFile("/content/kirim.zip").extractall(W)
peak, stop = [0], False
def watch():
    while not stop:
        o = subprocess.run("nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits", shell=True, capture_output=True, text=True).stdout.strip()
        peak[0] = max(peak[0], int(o or 0)); time.sleep(1)
threading.Thread(target=watch, daemon=True).start()
print(subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader", shell=True, capture_output=True, text=True).stdout, flush=True)
for name, blend, f in (("tangkap", W + "/tokoh.blend", 90), ("intro", W + "/tokoh.blend", 40), ("panggung", "", 20)):
    peak[0] = 0
    t = time.time()
    c = f"/content/blender/blender -b {blend} --python {W}/v5/scripts/{name}.py -- {W} /content/uji/{name} 1920 96 40 {f} {f + 41}"
    o = subprocess.run(c, shell=True, capture_output=True, text=True, env={**os.environ, "MESIN": "cycles", "WAJIB_GPU": "1"})
    keep = [l for l in (o.stdout + o.stderr).splitlines() if any(k in l for k in ("CYCLES", "DONE", "Error", "Traceback", "TERDETEKSI", "PENONTON")) and "Deprecat" not in l]
    print("==", name, round(time.time() - t), "dtk total | puncak GPU", peak[0], "% |", len(glob.glob(f"/content/uji/{name}/*.jpg")), "gambar\n  ", "\n   ".join(keep[-8:]), flush=True)
stop = True
subprocess.run("cd /content && zip -q -r uji.zip uji", shell=True)
print("UJI GPU SELESAI", flush=True)
