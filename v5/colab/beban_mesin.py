import subprocess
print(subprocess.run("free -m | head -2; nproc; uptime; ps -eo rss,pcpu,etimes,args --sort=-rss | head -4 | cut -c1-150; nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader -l 1 & sleep 12; kill $!; ls /content/unduh; grep -E 'Saved|render  ' /content/final_arena.log | tail -4 | cut -c1-200", shell=True, capture_output=True, text=True).stdout)
