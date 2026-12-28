import subprocess
open("/content/uji_rakit.sh", "w").write("""cd /content/kirim
pip install -q moderngl 2>&1 | tail -2
which ffmpeg; ffmpeg -hide_banner -encoders 2>/dev/null | grep -c libx264
EGL=1 HASIL=/content/final timeout 300 python3 v5/scripts/film5.py still 54.0575,55.0576
ls -la v5/uji/stills
echo UJI SELESAI
""")
subprocess.Popen(["bash", "/content/uji_rakit.sh"], stdout=open("/content/uji_rakit.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
print("UJI DIMULAI")
