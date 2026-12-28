import subprocess
print(subprocess.run("cat /content/bantu.log; pgrep -xc blender; ls /content/final/arena | wc -l; for d in /content/final/*; do echo $(basename $d) $(ls $d | wc -l); done; grep -hE 'Error|GAGAL' /content/bantu_*.log /content/final_arena.log | tail -3; tail -2 /content/kerja.log", shell=True, capture_output=True, text=True).stdout)
