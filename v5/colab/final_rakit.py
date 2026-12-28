"""Di mesin Colab, berjalan terpisah dari sambungan: gabungkan semua gambar, teks, dan motion graphic di GPU, lalu pasang lagu.

Pakai: python3 final_rakit.py   -> /content/film.mp4 (kualitas penuh), /content/film_share.mp4, dan /content/rakit_selesai.txt
"""
import os
import subprocess
import time

W = "/content/kirim"
SUARA = ["-af", "volume=-8.0dB,alimiter=limit=0.80:level=false", "-c:a", "aac", "-b:a", "256k", "-t", "139.95", "-movflags", "+faststart"]
t0 = time.time()


def jalankan(cmd, **kw):
    print(time.strftime("%H:%M:%S"), " ".join(cmd)[:140], flush=True)
    r = subprocess.run(cmd, **kw)
    if r.returncode:
        open("/content/rakit_selesai.txt", "w").write("GAGAL")
        raise SystemExit("GAGAL " + cmd[0])


for f in ("/content/rakit_selesai.txt", "/content/silent.mp4", "/content/film.mp4", "/content/film_share.mp4"):
    if os.path.exists(f):
        os.remove(f)
jalankan(["pip", "install", "-q", "moderngl"])
jalankan(["python3", "v5/scripts/film5.py", "render", "/content/silent.mp4"], cwd=W, env={**os.environ, "EGL": "1", "HASIL": "/content/final"})
for keluar, crf, maks in (("/content/film.mp4", "16", "45M"), ("/content/film_share.mp4", "21", "12M")):
    jalankan(["ffmpeg", "-v", "error", "-y", "-i", "/content/silent.mp4", "-i", W + "/audio/film_final.wav", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", crf,
              "-maxrate", maks, "-bufsize", str(2 * int(maks[:-1])) + "M", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", *SUARA, keluar])
open("/content/rakit_selesai.txt", "w").write("BERHASIL")
print("RAKIT SELESAI", round((time.time() - t0) / 60), "menit", flush=True)
