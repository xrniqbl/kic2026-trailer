import subprocess
print(subprocess.run("nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader; echo CPU $(nproc); free -g | sed -n 2p", shell=True, capture_output=True, text=True).stdout)
