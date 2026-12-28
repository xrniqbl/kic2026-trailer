import subprocess
print(subprocess.run("pkill -f '[f]inal_kerja.py'; sleep 1; pkill -f '/content/blender/[b]lender'; sleep 3; pgrep -af 'final_kerja|blender/blender' | cut -c1-120; ls /content/final/arena | wc -l; free -m | sed -n 2p", shell=True, capture_output=True, text=True).stdout, "DIHENTIKAN")
