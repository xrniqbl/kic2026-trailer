#!/usr/bin/env bash
# Coba sewa GPU dari yang terkuat di sesi terpisah (kicuji). Yang berhasil hanya dibaca datanya, lalu langsung dimatikan. Sesi kic6 tidak disentuh.
export PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin HOME=/home/iqbal
S=kicuji
trap 'timeout 90 colab stop -s $S < /dev/null > /dev/null 2>&1; echo "== sesi hidup:"; timeout 60 colab sessions < /dev/null 2>&1' EXIT
printf 'import subprocess\nprint(subprocess.run("nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader; nproc; free -g | sed -n 2p", shell=True, capture_output=True, text=True).stdout)\n' > /tmp/kicuji.py
for g in H100 A100 G4 L4; do
  echo "== $g $(date +%H:%M:%S)"
  if timeout 260 colab new -s $S --gpu $g < /dev/null > /tmp/kicuji.txt 2>&1 && ! grep -qi "HTTP [45]" /tmp/kicuji.txt; then
    echo "DAPAT $g"; timeout 120 colab exec -s $S -f /tmp/kicuji.py < /dev/null 2>&1 | tail -5
    timeout 90 colab stop -s $S < /dev/null 2>&1 | tail -1
  else
    echo "TIDAK DAPAT $g: $(tr '\n' ' ' < /tmp/kicuji.txt | cut -c1-420)"
  fi
  sleep 5
done
