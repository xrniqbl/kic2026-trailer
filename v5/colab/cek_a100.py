import os, subprocess
print(subprocess.run("nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv,noheader; nproc; free -g | sed -n 2p; ls /content", shell=True, capture_output=True, text=True).stdout, "CEK SELESAI")
