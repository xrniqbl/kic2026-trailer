"""Dijalankan di mesin Colab: render contoh lorong dengan Cycles, lalu kemas hasilnya."""
import os, subprocess, time
e = os.environ
os.makedirs("/content/hasil", exist_ok=True)
c = ["/content/blender/blender", "-b", "/content/kerja/tokoh.blend", "--python", "/content/kerja/v5/scripts/lorong.py", "--",
     "/content/kerja", "/content/hasil", e.get("LEBAR", "1920"), e.get("SAMPEL", "128"), e.get("LANGKAH", "1"), e.get("AWAL", "0"), e.get("AKHIR", "120")]
t = time.time()
p = subprocess.Popen(c, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**e, "MESIN": "cycles"})
for l in p.stdout:
    if any(k in l for k in ("CYCLES", "Saved", "DONE", "Error", "Traceback", "line ")):
        print(round(time.time() - t), l.strip()[-140:], flush=True)
subprocess.run("cd /content && tar -cf hasil.tar hasil", shell=True, check=True)
print("RENDER SELESAI", len(os.listdir("/content/hasil")), "frame")
