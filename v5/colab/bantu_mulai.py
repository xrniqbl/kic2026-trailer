import subprocess, time
print(subprocess.run("python3 /content/potongan/bantu_arena.py; sleep 25; cat /content/bantu.log; pgrep -xc blender; free -g | sed -n 2p", shell=True, capture_output=True, text=True).stdout)
